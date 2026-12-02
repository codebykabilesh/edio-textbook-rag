"""Retrieve top-k relevant textbook chunks from the persistent Chroma index."""

from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path
from typing import Any

import chromadb

from build_index import DEFAULT_COLLECTION, DEFAULT_DB_DIR, MODEL_NAME

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=2)
def _get_model(model_name: str = MODEL_NAME):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name, local_files_only=True)


def _get_collection(db_dir: Path = DEFAULT_DB_DIR, collection_name: str = DEFAULT_COLLECTION):
    client = chromadb.PersistentClient(path=str(db_dir))
    return client.get_collection(name=collection_name)


def format_query(question: str) -> str:
    """Prepend the BGE-small retrieval prefix to a user question."""
    q = question.strip()
    if q.startswith(BGE_QUERY_PREFIX):
        return q
    return f"{BGE_QUERY_PREFIX}{q}"


def retrieve(
    question: str,
    top_k: int = 5,
    db_dir: Path = DEFAULT_DB_DIR,
    collection_name: str = DEFAULT_COLLECTION,
    model_name: str = MODEL_NAME,
    exclude_exercises: bool = True,
    exclude_summary: bool = True,
    preview_chars: int = 240,
) -> list[dict[str, Any]]:
    """Return top_k chunks for a question, each with book, page, metadata, and text preview."""
    if not question or not question.strip():
        raise ValueError("Question must not be empty.")

    model = _get_model(model_name)
    collection = _get_collection(db_dir=db_dir, collection_name=collection_name)

    query_text = format_query(question)
    query_embedding = model.encode(
        [query_text],
        normalize_embeddings=True,
        show_progress_bar=False,
    )[0].tolist()

    excluded: list[str] = []
    if exclude_exercises:
        excluded.append("exercise")
    if exclude_summary:
        excluded.extend(["summary", "objectives"])
    where = {"content_type": {"$nin": excluded}} if excluded else None
    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    ids = result["ids"][0]
    docs = result["documents"][0]
    metas = result["metadatas"][0]
    distances = result["distances"][0]

    hits: list[dict[str, Any]] = []
    for chunk_id, doc, meta, dist in zip(ids, docs, metas, distances):
        clean_doc = " ".join(doc.split())
        preview = (
            clean_doc[:preview_chars].rstrip() + "..."
            if len(clean_doc) > preview_chars
            else clean_doc
        )
        hits.append(
            {
                "id": chunk_id,
                "book": meta["book"],
                "page": int(meta["page"]),
                "section": meta.get("section", ""),
                "content_type": meta.get("content_type", ""),
                "score": round(1.0 - float(dist), 4),
                "preview": preview,
                "text": doc,
            }
        )
    return hits


def main() -> None:
    parser = argparse.ArgumentParser(description="Query the textbook Chroma index.")
    parser.add_argument("question", help="Question to search for.")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--include-exercises", action="store_true")
    parser.add_argument("--include-summary", action="store_true")
    args = parser.parse_args()

    hits = retrieve(
        args.question,
        top_k=args.top_k,
        exclude_exercises=not args.include_exercises,
        exclude_summary=not args.include_summary,
    )
    for idx, hit in enumerate(hits, 1):
        print(
            f"{idx}. [{hit['score']:.4f}] {hit['book']} | p.{hit['page']} | "
            f"{hit['section']} ({hit['content_type']})\n   {hit['preview']}\n"
        )


if __name__ == "__main__":
    main()
