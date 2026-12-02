"""Router and unified Q&A / SymPy calculator orchestration for the Streamlit app."""

from __future__ import annotations

import re
from typing import Any, Callable

from calculator import FORMULAS, calculate_from_question
from eval import hybrid_retrieve, rerank_retrieve, routed_hybrid_retrieve, vector_retrieve
from rag import build_prompt, call_llm, render_id_citations

RERANK = False

FORMULA_KEYWORDS: dict[str, tuple[str, ...]] = {
    "ohms_law": ("ohm", "v = i", "i×r", "i*r", "v=ir"),
    "series_resistance": ("series", "resistance", "rtotal"),
    "parallel_resistance": ("parallel", "resistance", "equivalent"),
    "voltage_divider": ("voltage divider", "vrx", "rtotal", "ratio"),
    "series_current": ("series", "current", "rtotal"),
    "rc_time_constant": ("time constant", "rc", "τ", "tau"),
    "power": ("power", "p ="),
}


def is_numerical_question(question: str) -> bool:
    """Cheap heuristic: True if question has a number+unit or asks to calculate a value."""
    q = question.strip()
    has_unit_qty = bool(
        re.search(
            r"\b\d+(?:\.\d+)?\s*(?:p|n|u|µ|μ|m|k|M)?(?:v|volt|volts|a|amp|amps|ohm|ohms|ω|Ω|f|farad|s|sec|w|watt)\b",
            q,
            re.IGNORECASE,
        )
    )
    asks_calc = bool(
        re.search(
            r"\b(calculate|compute|solve for|find the value|what is the (?:current|voltage|resistance|power|time constant))\b",
            q,
            re.IGNORECASE,
        )
    )
    return has_unit_qty or asks_calc


def confirm_formula_source(formula_key: str, chunk_text: str) -> bool:
    """Confirm the cited chunk text actually contains the formula's key terms."""
    keywords = FORMULA_KEYWORDS.get(formula_key, ())
    if not keywords:
        return False
    lower = chunk_text.lower()
    return any(kw in lower for kw in keywords)


def _get_retriever(pipeline: str, rerank: bool) -> Callable[[str, int], list[dict[str, Any]]]:
    if pipeline == "vector":
        return vector_retrieve
    if rerank:
        return rerank_retrieve
    if pipeline == "hybrid_routed":
        return routed_hybrid_retrieve
    return hybrid_retrieve


def answer_with_book_chat(
    question: str,
    pipeline: str = "hybrid",
    rerank: bool = RERANK,
    top_k: int = 5,
    llm_fn: Callable[[list[dict[str, str]]], str] = call_llm,
) -> dict[str, Any]:
    """Retrieve top-k passages and generate a cited-ID answer."""
    retriever_fn = _get_retriever(pipeline, rerank)
    passages = retriever_fn(question, top_k)
    messages = build_prompt(question, passages)
    raw_answer = llm_fn(messages)
    rendered_answer, citation_check = render_id_citations(raw_answer, passages)

    sources = [
        {
            "id": idx,
            "book": p["book"],
            "page": p["page"],
            "section": p["section"],
            "preview": " ".join(p["text"].split())[:220],
            "score": p["score"],
        }
        for idx, p in enumerate(passages, 1)
    ]
    return {
        "mode": "book_chat",
        "answer": rendered_answer,
        "citation_check": citation_check,
        "sources": sources,
    }


def route_and_answer(
    question: str,
    pipeline: str = "hybrid",
    rerank: bool = RERANK,
    top_k: int = 5,
    llm_fn: Callable[[list[dict[str, str]]], str] = call_llm,
) -> dict[str, Any]:
    """Route numerical questions to SymPy calculator, falling back to book chat if needed."""
    retriever_fn = _get_retriever(pipeline, rerank)
    calc_notice: str | None = None

    if is_numerical_question(question):
        # Retrieve formula source using the chosen pipeline and confirm key terms.
        def _confirming_retriever(query: str, k: int) -> list[dict[str, Any]]:
            return retriever_fn(query, k)

        calc_res = calculate_from_question(
            question,
            llm_fn=llm_fn,
            retriever_fn=_confirming_retriever,
        )
        if calc_res.get("ok"):
            formula_key = str(calc_res["formula"])
            spec = FORMULAS[formula_key]
            top_passages = retriever_fn(spec.retrieval_query, top_k)
            if top_passages and confirm_formula_source(formula_key, top_passages[0]["text"]):
                calc_res["citation"] = {
                    "confirmed": True,
                    "book": top_passages[0]["book"],
                    "page": top_passages[0]["page"],
                    "rendered": f"({top_passages[0]['book']}, p. {top_passages[0]['page']})",
                }
            else:
                calc_res["citation"] = {
                    "confirmed": False,
                    "message": "formula source not confirmed",
                }
            calc_res["mode"] = "calculator"
            calc_res["sources"] = [
                {
                    "id": idx,
                    "book": p["book"],
                    "page": p["page"],
                    "section": p["section"],
                    "preview": " ".join(p["text"].split())[:220],
                    "score": p["score"],
                }
                for idx, p in enumerate(top_passages, 1)
            ]
            return calc_res

        calc_notice = str(calc_res.get("error", "Could not run calculator."))

    chat_res = answer_with_book_chat(
        question=question,
        pipeline=pipeline,
        rerank=rerank,
        top_k=top_k,
        llm_fn=llm_fn,
    )
    if calc_notice:
        chat_res["calculator_fallback_notice"] = calc_notice
    return chat_res
