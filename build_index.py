"""Build a persistent Chroma vector index from chunks.jsonl using BAAI/bge-small-en-v1.5."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import chromadb

MODEL_NAME = "BAAI/bge-small-en-v1.5"
DEFAULT_COLLECTION = "edio_textbooks"
DEFAULT_DB_DIR = Path("chroma_db")
DEFAULT_CHUNKS_PATH = Path("chunks.jsonl")


def load_chunks(chunks_path: Path) -> list[dict[str, Any]]:
    """Load chunk records from a JSONL file."""
    with chunks_path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def prepare_document_text(chunk: dict[str, Any]) -> str:
    """Return section-prefixed text for embedding without duplicating the section title."""
    text = str(chunk["text"]).strip()
    section = str(chunk.get("section", "")).strip()
    chapter = str(chunk.get("chapter", "")).strip()

    expected_prefixes = [p for p in (f"{chapter} — {section}" if chapter and chapter != section else "", section) if p]
    for prefix in expected_prefixes:
        if text == prefix or text.startswith(f"{prefix}\n\n") or text.startswith(f"{prefix}\n"):
            return text

    if section:
        return f"{section}\n\n{text}"
    return text


def build_metadata(chunk: dict[str, Any]) -> dict[str, Any]:
    """Extract Chroma-compatible metadata fields for a chunk."""
    return {
        "book": str(chunk["book"]),
        "chapter": str(chunk.get("chapter", "")),
        "section": str(chunk["section"]),
        "page": int(chunk["page"]),
        "content_type": str(chunk.get("content_type", "content")),
    }


def build_index(
    chunks_path: Path = DEFAULT_CHUNKS_PATH,
    db_dir: Path = DEFAULT_DB_DIR,
    collection_name: str = DEFAULT_COLLECTION,
    model_name: str = MODEL_NAME,
    batch_size: int = 64,
    rebuild: bool = False,
) -> dict[str, Any]:
    """Embed chunks with BGE-small (L2-normalized) and store in a persistent Chroma collection."""
    chunks = load_chunks(chunks_path)
    if not chunks:
        raise ValueError(f"No chunks found in {chunks_path}")

    client = chromadb.PersistentClient(path=str(db_dir))

    if rebuild:
        try:
            client.delete_collection(name=collection_name)
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name=collection_name,
        # BGE-small recommends normalized embeddings + cosine similarity.
        metadata={"hnsw:space": "cosine"},
    )

    existing_count = collection.count()
    if not rebuild and existing_count == len(chunks):
        return {
            "status": "skipped",
            "count": existing_count,
            "collection": collection_name,
            "db_dir": str(db_dir),
        }

    if existing_count > 0:
        client.delete_collection(name=collection_name)
        collection = client.create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)

    ids = [str(c["id"]) for c in chunks]
    documents = [prepare_document_text(c) for c in chunks]
    metadatas = [build_metadata(c) for c in chunks]

    # Embed documents WITHOUT query prefix (query prefix is only for retrieval questions).
    embeddings = model.encode(
        documents,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    for start in range(0, len(chunks), batch_size):
        end = start + batch_size
        collection.add(
            ids=ids[start:end],
            documents=documents[start:end],
            embeddings=embeddings[start:end].tolist(),
            metadatas=metadatas[start:end],
        )

    return {
        "status": "built",
        "count": collection.count(),
        "collection": collection_name,
        "db_dir": str(db_dir),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build persistent Chroma index from chunks.jsonl using BGE-small."
    )
    parser.add_argument("--chunks", type=Path, default=DEFAULT_CHUNKS_PATH)
    parser.add_argument("--db-dir", type=Path, default=DEFAULT_DB_DIR)
    parser.add_argument("--collection", default=DEFAULT_COLLECTION)
    parser.add_argument("--model", default=MODEL_NAME)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--rebuild", action="store_true", help="Force re-embedding even if count matches.")
    args = parser.parse_args()

    result = build_index(
        chunks_path=args.chunks,
        db_dir=args.db_dir,
        collection_name=args.collection,
        model_name=args.model,
        batch_size=args.batch_size,
        rebuild=args.rebuild,
    )
    print(f"Index {result['status']}: {result['count']} vectors in '{result['collection']}' ({result['db_dir']})")


if __name__ == "__main__":
    main()
