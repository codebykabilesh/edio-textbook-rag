"""Persistent BM25Okapi index and electronics-aware tokenizer over chunks.jsonl."""

from __future__ import annotations

from functools import lru_cache
import hashlib
from pathlib import Path
import pickle
import re
from typing import Any

from rank_bm25 import BM25Okapi

from build_index import DEFAULT_CHUNKS_PATH, load_chunks, prepare_document_text

DEFAULT_BM25_PATH = Path("bm25_index.pkl")


def tokenize_electronics(text: str) -> list[str]:
    """Tokenize electronics textbook text for BM25.

    Choices:
    1. Normalize Greek/unit symbols ('Ω' -> 'ohm', 'μ'/'µ' -> 'u', 'β' -> 'beta')
       so queries written in ASCII ('4.7 kohm', '10 uF', 'beta') match textbook
       typography ('4.7 kΩ', '10 μF', 'β').
    2. Lowercase everything for case-insensitive matching while preserving numbers
       and decimals ('4.7', '0.7', '2.2').
    3. Keep underscored/hyphenated technical terms intact ('h_fe', 'q-point',
       'series-parallel') via [a-z0-9]+(?:[._-][a-z0-9]+)*, splitting on all
       other whitespace and punctuation.
    """
    normalized = text.lower()
    normalized = normalized.replace("ω", "ohm").replace("Ω", "ohm")
    normalized = normalized.replace("μ", "u").replace("µ", "u")
    normalized = normalized.replace("β", " beta ")
    return re.findall(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", normalized)


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


@lru_cache(maxsize=2)
def load_or_build_bm25(
    chunks_path: Path = DEFAULT_CHUNKS_PATH,
    index_path: Path = DEFAULT_BM25_PATH,
) -> dict[str, Any]:
    """Load persisted BM25 index from disk, rebuilding only if chunks.jsonl changed."""
    chunks_hash = _file_sha256(chunks_path)

    if index_path.exists():
        with index_path.open("rb") as f:
            cached = pickle.load(f)
        if cached.get("chunks_hash") == chunks_hash:
            return cached

    chunks = load_chunks(chunks_path)
    records: list[dict[str, Any]] = []
    corpus_tokens: list[list[str]] = []

    for c in chunks:
        doc_text = prepare_document_text(c)
        records.append(
            {
                "id": str(c["id"]),
                "book": str(c["book"]),
                "page": int(c["page"]),
                "section": str(c["section"]),
                "content_type": str(c.get("content_type", "content")),
                "text": doc_text,
            }
        )
        corpus_tokens.append(tokenize_electronics(doc_text))

    bm25 = BM25Okapi(corpus_tokens)
    payload = {
        "chunks_hash": chunks_hash,
        "records": records,
        "bm25": bm25,
    }
    with index_path.open("wb") as f:
        pickle.dump(payload, f)
    return payload


def bm25_search(
    question: str,
    k: int = 5,
    exclude_exercises: bool = True,
    exclude_summary: bool = True,
    chunks_path: Path = DEFAULT_CHUNKS_PATH,
    index_path: Path = DEFAULT_BM25_PATH,
) -> list[dict[str, Any]]:
    """Return top-k BM25 hits matching the same format and filters as vector_retrieve."""
    if not question or not question.strip():
        raise ValueError("Question must not be empty.")

    data = load_or_build_bm25(chunks_path=chunks_path, index_path=index_path)
    bm25: BM25Okapi = data["bm25"]
    records: list[dict[str, Any]] = data["records"]

    excluded: set[str] = set()
    if exclude_exercises:
        excluded.add("exercise")
    if exclude_summary:
        excluded.update({"summary", "objectives"})

    query_tokens = tokenize_electronics(question)
    scores = bm25.get_scores(query_tokens)

    ranked_indices = sorted(
        (i for i, rec in enumerate(records) if rec["content_type"] not in excluded),
        key=lambda i: (-float(scores[i]), i),
    )[:k]

    hits: list[dict[str, Any]] = []
    for i in ranked_indices:
        rec = records[i]
        hits.append(
            {
                "id": rec["id"],
                "book": rec["book"],
                "page": rec["page"],
                "section": rec["section"],
                "content_type": rec["content_type"],
                "text": rec["text"],
                "score": round(float(scores[i]), 4),
            }
        )
    return hits
