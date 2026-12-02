"""Grounded multiple-choice quiz generator over the indexed textbooks."""

from __future__ import annotations

import json
import re
from typing import Any, Callable

from eval import routed_hybrid_retrieve
from rag import call_llm


def _build_quiz_prompt(
    topic: str,
    passages: list[dict[str, Any]],
    num_questions: int,
) -> list[dict[str, str]]:
    context = "\n\n---\n\n".join(
        f"[{idx}]\n{p['text']}" for idx, p in enumerate(passages, 1)
    )
    sys_msg = (
        "You are an electronics instructor. Generate multiple-choice questions "
        "using ONLY the provided numbered textbook passages.\n"
        "Return ONLY a valid JSON array of objects with keys:\n"
        '[{"question": "...", "options": ["A) ...", "B) ...", "C) ...", "D) ..."], '
        '"correct": "A", "explanation": "...", "source_id": 1}]\n'
        "Rules:\n"
        "1. Every question and explanation must be grounded in the passages.\n"
        "2. 'correct' must be one of 'A', 'B', 'C', or 'D'.\n"
        "3. 'source_id' must be an integer ID from [1]..[N] of the passage used.\n"
        "4. Output strict valid JSON only: double-quoted keys, no trailing commas, no markdown or extra text."
    )
    user_msg = (
        f"Passages:\n\n{context}\n\n"
        f"Generate {num_questions} multiple-choice question(s) on the topic: {topic.strip()}"
    )
    return [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": user_msg},
    ]


def _parse_quiz_json(raw: str) -> list[dict[str, Any]]:
    text = raw.strip()
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    # Remove trailing commas before } or ] and escape stray LaTeX backslashes.
    text = re.sub(r",\s*([}\]])", r"\1", text)
    text = re.sub(r'\\(?!["\\/bfnrtu])', r"\\\\", text)
    data = json.loads(text, strict=False)
    if not isinstance(data, list):
        raise ValueError("Expected a JSON list of quiz questions.")
    return data


def generate_quiz(
    topic: str,
    num_questions: int = 3,
    retriever_fn: Callable[[str, int], list[dict[str, Any]]] = routed_hybrid_retrieve,
    llm_fn: Callable[[list[dict[str, str]]], str] = call_llm,
) -> dict[str, Any]:
    """Retrieve passages for a topic and generate grounded MCQs with mapped citations."""
    if not topic or not topic.strip():
        raise ValueError("Topic must not be empty.")

    passages = retriever_fn(topic.strip(), 5)
    if not passages:
        raise ValueError("No relevant textbook passages found for this topic.")

    raw = llm_fn(_build_quiz_prompt(topic, passages, num_questions))
    items = _parse_quiz_json(raw)

    questions: list[dict[str, Any]] = []
    for item in items[:num_questions]:
        src_id = item.get("source_id")
        citation = "Source not verified"
        if isinstance(src_id, int) and 1 <= src_id <= len(passages):
            p = passages[src_id - 1]
            citation = f"({p['book']}, p. {p['page']})"

        correct = str(item.get("correct", "A")).strip().upper()[:1]
        if correct not in ("A", "B", "C", "D"):
            correct = "A"

        questions.append(
            {
                "question": str(item.get("question", "")).strip(),
                "options": [str(o) for o in item.get("options", [])],
                "correct": correct,
                "explanation": str(item.get("explanation", "")).strip(),
                "citation": citation,
            }
        )

    return {
        "topic": topic.strip(),
        "questions": questions,
        "sources": [
            {"id": idx, "book": p["book"], "page": p["page"], "section": p["section"]}
            for idx, p in enumerate(passages, 1)
        ],
    }
