"""Pluggable retrieval evaluation harness (no LLM calls)."""

from __future__ import annotations

import argparse
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re
import time
from typing import Callable

from bm25_index import bm25_search
from retrieve import retrieve as _vector_retrieve_impl

RetrieverFn = Callable[[str, int], list[dict]]

SEMI_HINT_TERMS = (
    "diode", "zener", "pn junction", "bjt", "transistor", "jfet", "mosfet",
    "beta", "h_fe", "hfe", "q-point", "emitter", "collector", "silicon",
    "depletion", "amplifier", "rectifier", "bias",
)
DC_HINT_TERMS = (
    "ohm", "kirchhoff", "kvl", "kcl", "thevenin", "norton", "series",
    "parallel", "voltage divider", "time constant", "rc ", "rl ",
    "capacitor", "inductor", "resistor", "power transfer", "power supply",
)


def vector_retrieve(question: str, k: int) -> list[dict]:
    """Retrieve top-k chunks using the persistent Chroma vector index and BGE query prefix."""
    hits = _vector_retrieve_impl(question=question, top_k=k)
    return [
        {
            "id": h["id"],
            "book": h["book"],
            "page": h["page"],
            "section": h["section"],
            "content_type": h.get("content_type", "content"),
            "text": h["text"],
            "score": h["score"],
        }
        for h in hits
    ]


def bm25_retrieve(question: str, k: int) -> list[dict]:
    """Retrieve top-k chunks using the persisted BM25Okapi index."""
    hits = bm25_search(question=question, k=k)
    return [
        {
            "id": h["id"],
            "book": h["book"],
            "page": h["page"],
            "section": h["section"],
            "content_type": h.get("content_type", "content"),
            "text": h["text"],
            "score": h["score"],
        }
        for h in hits
    ]


def hybrid_retrieve(
    question: str,
    k: int = 5,
    candidates: int = 15,
    rrf_k: int = 60,
) -> list[dict]:
    """Combine vector and BM25 candidates using Reciprocal Rank Fusion (RRF)."""
    vec_hits = vector_retrieve(question, candidates)
    bm25_hits = bm25_retrieve(question, candidates)

    rrf_scores: dict[str, float] = {}
    chunks_by_id: dict[str, dict] = {}
    first_seen: dict[str, int] = {}
    order = 0

    for rank_list in (vec_hits, bm25_hits):
        for rank, item in enumerate(rank_list, 1):
            cid = item["id"]
            if cid not in chunks_by_id:
                chunks_by_id[cid] = item
                first_seen[cid] = order
                order += 1
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)

    ranked_ids = sorted(
        chunks_by_id,
        key=lambda cid: (-rrf_scores[cid], first_seen[cid]),
    )[:k]

    return [
        {
            "id": cid,
            "book": chunks_by_id[cid]["book"],
            "page": chunks_by_id[cid]["page"],
            "section": chunks_by_id[cid]["section"],
            "content_type": chunks_by_id[cid].get("content_type", "content"),
            "text": chunks_by_id[cid]["text"],
            "score": round(rrf_scores[cid], 6),
        }
        for cid in ranked_ids
    ]


def routed_hybrid_retrieve(
    question: str,
    k: int = 5,
    candidates: int = 20,
    rrf_k: int = 60,
) -> list[dict]:
    """Hybrid RRF with lightweight book-domain and content_type boosting."""
    pool = hybrid_retrieve(question, k=candidates, candidates=candidates, rrf_k=rrf_k)
    q_low = question.lower()

    has_semi = any(term in q_low for term in SEMI_HINT_TERMS)
    has_dc = any(term in q_low for term in DC_HINT_TERMS)
    preferred_book: str | None = None
    if has_semi and not has_dc:
        preferred_book = "Fiore_Semiconductor_Devices.pdf"
    elif has_dc and not has_semi:
        preferred_book = "Fiore_DC_Electrical_Circuit_Analysis.pdf"
    elif has_semi:
        preferred_book = "Fiore_Semiconductor_Devices.pdf"

    wants_numerical = bool(
        re.search(r"\b(calculate|compute|solve|ohm|uf|ma|v)\b", q_low)
    )
    preferred_type = "solved_example" if wants_numerical else "content"

    rescored = []
    for item in pool:
        bonus = 0.0
        if preferred_book and item["book"] == preferred_book:
            bonus += 0.004
        if item.get("content_type") == preferred_type:
            bonus += 0.002
        rescored.append({**item, "score": round(item["score"] + bonus, 6)})

    rescored.sort(key=lambda x: -x["score"])
    return rescored[:k]


RERANKER_MODEL = "BAAI/bge-reranker-base"
_RERANK_STATS: dict[str, Any] = {"load_seconds": None, "query_seconds": []}


@lru_cache(maxsize=1)
def _get_reranker(model_name: str = RERANKER_MODEL):
    from sentence_transformers import CrossEncoder

    t0 = time.perf_counter()
    model = CrossEncoder(model_name, max_length=512, device="cpu")
    _RERANK_STATS["load_seconds"] = time.perf_counter() - t0
    return model


def rerank_retrieve(
    question: str,
    k: int = 5,
    candidates: int = 15,
) -> list[dict]:
    """Take top candidates from hybrid_retrieve (RRF k=60) and rerank with CrossEncoder."""
    pool = hybrid_retrieve(question, k=candidates, candidates=candidates, rrf_k=60)
    if not pool:
        return []

    reranker = _get_reranker()
    t0 = time.perf_counter()
    pairs = [(question, item["text"]) for item in pool]
    scores = reranker.predict(pairs)
    _RERANK_STATS["query_seconds"].append(time.perf_counter() - t0)

    scored = []
    for item, score in zip(pool, scores):
        scored.append(
            {
                "id": item["id"],
                "book": item["book"],
                "page": item["page"],
                "section": item["section"],
                "text": item["text"],
                "score": round(float(score), 6),
            }
        )
    scored.sort(key=lambda x: -x["score"])
    return scored[:k]


RETRIEVERS: dict[str, RetrieverFn] = {
    "vector": vector_retrieve,
    "bm25": bm25_retrieve,
    "hybrid": hybrid_retrieve,
    "hybrid_rerank": rerank_retrieve,
    "hybrid_routed": routed_hybrid_retrieve,
}


def _rate_summary(items: list[dict]) -> dict:
    total = len(items)
    hits = sum(1 for x in items if x["hit"])
    mrr = sum((1.0 / x["first_hit_rank"]) if x["first_hit_rank"] else 0.0 for x in items) / total if total else 0.0
    return {
        "hits": hits,
        "total": total,
        "hit_rate": round(hits / total, 4) if total else 0.0,
        "mrr": round(mrr, 4),
    }


def run_evaluation(
    questions_path: Path,
    retriever_fn: RetrieverFn,
    retriever_name: str,
    k: int = 5,
) -> dict:
    """Run retrieval evaluation on frozen eval_questions.json and compute metrics."""
    questions = json.loads(questions_path.read_text(encoding="utf-8"))
    per_question: list[dict] = []

    for q in questions:
        results = retriever_fn(q["question"], k)[:k]
        expected_book = q["book"]
        expected_pages = set(q["expected_pages"])

        first_hit_rank: int | None = None
        for rank, r in enumerate(results, 1):
            if r["book"] == expected_book and r["page"] in expected_pages:
                first_hit_rank = rank
                break

        per_question.append(
            {
                "id": q["id"],
                "difficulty": q["difficulty"],
                "book": expected_book,
                "question": q["question"],
                "expected_pages": q["expected_pages"],
                "hit": first_hit_rank is not None,
                "first_hit_rank": first_hit_rank,
                "top_k": [[r["book"], r["page"]] for r in results],
                "retrieved": [
                    {
                        "rank": rank,
                        "book": r["book"],
                        "page": r["page"],
                        "section": r["section"],
                        "score": r["score"],
                        "preview_100": " ".join(r["text"].split())[:100],
                    }
                    for rank, r in enumerate(results, 1)
                ],
            }
        )

    by_tier: dict[str, list[dict]] = defaultdict(list)
    by_book: dict[str, list[dict]] = defaultdict(list)
    for item in per_question:
        by_tier[item["difficulty"]].append(item)
        by_book[item["book"]].append(item)

    return {
        "retriever": retriever_name,
        "k": k,
        "overall": _rate_summary(per_question),
        "by_difficulty": {tier: _rate_summary(items) for tier, items in by_tier.items()},
        "by_book": {book: _rate_summary(items) for book, items in by_book.items()},
        "results": per_question,
    }


def format_markdown_report(report: dict) -> str:
    """Render summary tables and per-question results as Markdown."""
    k = report["k"]
    ov = report["overall"]
    lines = [
        f"# Retrieval Evaluation ({report['retriever']}, k={k})",
        "",
        "## Overall",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Top-{k} Hit Rate | {ov['hits']}/{ov['total']} ({ov['hit_rate']*100:.1f}%) |",
        f"| Mean Reciprocal Rank (MRR@{k}) | {ov['mrr']:.4f} |",
        "",
        "## Hit Rate by Difficulty Tier",
        "",
        "| Tier | Hits | Total | Hit Rate | MRR |",
        "|---|---:|---:|---:|---:|",
    ]
    for tier, stats in report["by_difficulty"].items():
        lines.append(
            f"| {tier} | {stats['hits']} | {stats['total']} | {stats['hit_rate']*100:.1f}% | {stats['mrr']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## Hit Rate by Book",
            "",
            "| Book | Hits | Total | Hit Rate | MRR |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for book, stats in report["by_book"].items():
        lines.append(
            f"| {book} | {stats['hits']} | {stats['total']} | {stats['hit_rate']*100:.1f}% | {stats['mrr']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## Per-Question Results",
            "",
            f"| ID | Tier | Book | Expected Pages | Hit | Rank | Top-{k} (Book, Page) |",
            "|---|---|---|---|---|---:|---|",
        ]
    )
    for r in report["results"]:
        top_str = ", ".join(
            f"({b.replace('Fiore_', '').replace('.pdf', '')}, p.{p})"
            for b, p in r["top_k"]
        )
        rank_str = str(r["first_hit_rank"]) if r["first_hit_rank"] else "-"
        lines.append(
            f"| {r['id']} | {r['difficulty']} | {r['book']} | {r['expected_pages']} | "
            f"{'HIT' if r['hit'] else 'MISS'} | {rank_str} | {top_str} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate retrieval without LLM calls.")
    parser.add_argument("--retriever", choices=sorted(RETRIEVERS), default="vector")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--questions", type=Path, default=Path("eval_questions.json"))
    parser.add_argument("--out-dir", type=Path, default=Path("results"))
    args = parser.parse_args()

    retriever_fn = RETRIEVERS[args.retriever]
    report = run_evaluation(
        questions_path=args.questions,
        retriever_fn=retriever_fn,
        retriever_name=args.retriever,
        k=args.k,
    )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    stem = "baseline_vector" if args.retriever == "vector" else args.retriever
    json_path = args.out_dir / f"{stem}.json"
    md_path = args.out_dir / f"{stem}.md"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_text = format_markdown_report(report)
    md_path.write_text(md_text, encoding="utf-8")

    print(md_text)

    misses = [r for r in report["results"] if not r["hit"]]
    print(f"=== MISSES ({len(misses)}) ===")
    for m in misses:
        print(f"\nMISS [{m['id']}] ({m['difficulty']}) | Expected: {m['book']} {m['expected_pages']}")
        print(f"Question: {m['question']}")
        for hit in m["retrieved"]:
            print(
                f"  {hit['rank']}. {hit['book']} | p.{hit['page']} | "
                f"{hit['section']} | {hit['preview_100']}"
            )
    print(f"\nSaved: {json_path} and {md_path}")
    if args.retriever == "hybrid_rerank" and _RERANK_STATS["query_seconds"]:
        q_times = _RERANK_STATS["query_seconds"]
        avg_q = sum(q_times) / len(q_times)
        load_s = _RERANK_STATS["load_seconds"] or 0.0
        print(
            f"Reranker timings (CPU): model_load={load_s:.2f}s | "
            f"avg_rerank_per_query={avg_q:.3f}s ({len(q_times)} queries)"
        )


if __name__ == "__main__":
    main()
