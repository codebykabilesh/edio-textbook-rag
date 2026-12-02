"""FastAPI backend for cited textbook Q&A."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from rag import answer_question

app = FastAPI(
    title="EDIO Textbook RAG API",
    description="Retrieve textbook passages and generate cited answers with NVIDIA Nemotron.",
    version="1.0.0",
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, description="User question to answer.")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of passages to retrieve.")
    exclude_exercises: bool = Field(
        default=True,
        description="Exclude unsolved exercise/review-question/problem-set chunks.",
    )
    exclude_summary: bool = Field(
        default=True,
        description="Exclude chapter Summary and Objectives chunks.",
    )


class SourceItem(BaseModel):
    id: int
    book: str
    page: int
    section: str
    content_type: str
    score: float
    preview: str


class CitationItem(BaseModel):
    book: str
    page: int


class CitationCheck(BaseModel):
    valid: bool
    cited: list[CitationItem]
    unverified: list[dict[str, Any]]
    invalid_ids: list[int] = []
    warning: str | None = None


class AskResponse(BaseModel):
    question: str
    answer: str
    raw_answer: str
    sources: list[SourceItem]
    citation_check: CitationCheck


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest) -> dict[str, Any]:
    try:
        return answer_question(
            question=payload.question,
            top_k=payload.top_k,
            exclude_exercises=payload.exclude_exercises,
            exclude_summary=payload.exclude_summary,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
