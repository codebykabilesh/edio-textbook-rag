"""RAG answer generation with ID-based citations using NVIDIA Nemotron."""

from __future__ import annotations

import os
import re
from typing import Any

from openai import OpenAI

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from retrieve import retrieve

NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"
NOT_FOUND_PHRASE = "I cannot find the answer to this question in the provided textbook passages."

SYSTEM_PROMPT = f"""You are a precise textbook assistant. Answer the user's question using ONLY the provided numbered passages.

Rules:
1. Rely strictly on the provided passages. Do NOT use outside knowledge or invent facts.
2. Each passage is labeled with an ID like [1], [2], etc. Cite ONLY these passage IDs inline after each claim (e.g., [1] or [2]). Do NOT write book titles or page numbers yourself.
3. If the provided passages do not contain enough information to answer the question, reply ONLY with: "{NOT_FOUND_PHRASE}" and cite nothing (no [N] IDs).
4. Keep your answer clear, concise, and well-structured."""


def build_prompt(question: str, passages: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Build chat messages labeling each passage with an ID [1]..[N] (no page numbers)."""
    formatted_passages: list[str] = []
    for idx, p in enumerate(passages, 1):
        formatted_passages.append(f"[{idx}]\n{p['text']}")

    context_block = "\n\n---\n\n".join(formatted_passages)
    user_content = (
        f"Textbook Passages:\n\n{context_block}\n\n"
        f"Question: {question.strip()}\n\n"
        "Answer using only the passages above, citing only passage IDs like [1]:"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def call_llm(
    messages: list[dict[str, str]],
    model: str = NVIDIA_MODEL,
    base_url: str = NVIDIA_BASE_URL,
    api_key: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 1024,
) -> str:
    """Isolated LLM call function (easy to swap provider/model later)."""
    key = api_key or os.environ.get("NVIDIA_API_KEY")
    if not key:
        raise ValueError(
            "NVIDIA_API_KEY is not set. Add it to .env or set the NVIDIA_API_KEY environment variable."
        )
    client = OpenAI(base_url=base_url, api_key=key)

    completion = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        top_p=0.95,
        frequency_penalty=0.3,
        max_tokens=max_tokens,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        stream=False,
    )
    content = completion.choices[0].message.content
    return (content or "").strip()


def _is_not_found_reply(text: str) -> bool:
    lower = text.lower()
    return (
        "cannot find the answer" in lower
        or "do not contain" in lower
        or "not mentioned in the provided" in lower
    )


def render_id_citations(
    raw_answer: str, passages: list[dict[str, Any]]
) -> tuple[str, dict[str, Any]]:
    """Parse [N] IDs, map valid IDs to (book, page), drop invalid IDs, and validate."""
    max_id = len(passages)
    cited: list[dict[str, Any]] = []
    seen_cited: set[tuple[str, int]] = set()
    invalid_ids: list[int] = []

    def _replace_match(match: re.Match[str]) -> str:
        raw_nums = re.findall(r"\d+", match.group(1))
        rendered_parts: list[str] = []
        for num_str in raw_nums:
            idx = int(num_str)
            if 1 <= idx <= max_id:
                p = passages[idx - 1]
                book = str(p["book"])
                page = int(p["page"])
                if (book, page) not in seen_cited:
                    seen_cited.add((book, page))
                    cited.append({"book": book, "page": page})
                rendered_parts.append(f"({book}, p. {page})")
            else:
                if idx not in invalid_ids:
                    invalid_ids.append(idx)
        return " ".join(rendered_parts)

    # Match [1] or comma-separated [1, 2]
    rendered = re.sub(r"\[(\d+(?:\s*,\s*\d+)*)\]", _replace_match, raw_answer)
    rendered = re.sub(r"[ \t]{2,}", " ", rendered)
    rendered = re.sub(r"\s+([.,;:])", r"\1", rendered).strip()

    is_not_found = _is_not_found_reply(rendered)
    warnings: list[str] = []
    if invalid_ids:
        warnings.append(
            f"Dropped out-of-range citation ID(s): {invalid_ids}."
        )
    if not cited and not is_not_found:
        warnings.append(
            "Answer has no valid citations and is not a 'not found' reply."
        )

    valid = len(warnings) == 0
    citation_check: dict[str, Any] = {
        "valid": valid,
        "cited": cited,
        "unverified": [{"id": i} for i in invalid_ids],
        "invalid_ids": invalid_ids,
    }
    if warnings:
        citation_check["warning"] = " ".join(warnings)
    return rendered, citation_check


def answer_question(
    question: str,
    top_k: int = 5,
    exclude_exercises: bool = True,
    exclude_summary: bool = True,
) -> dict[str, Any]:
    """Retrieve top-k passages, generate ID-cited answer, and map IDs to (book, page)."""
    passages = retrieve(
        question=question,
        top_k=top_k,
        exclude_exercises=exclude_exercises,
        exclude_summary=exclude_summary,
    )
    messages = build_prompt(question=question, passages=passages)
    raw_answer = call_llm(messages)
    rendered_answer, citation_check = render_id_citations(raw_answer, passages)

    sources = [
        {
            "id": idx,
            "book": p["book"],
            "page": p["page"],
            "section": p["section"],
            "content_type": p["content_type"],
            "score": p["score"],
            "preview": p["preview"],
        }
        for idx, p in enumerate(passages, 1)
    ]
    return {
        "question": question,
        "answer": rendered_answer,
        "raw_answer": raw_answer,
        "sources": sources,
        "citation_check": citation_check,
    }
