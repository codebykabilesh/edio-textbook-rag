"""PDF text extraction utilities powered by PyMuPDF."""

from __future__ import annotations

import pymupdf


def get_pdf_info(pdf_bytes: bytes) -> dict[str, object]:
    """Return page count and basic metadata for a PDF byte stream."""
    if not pdf_bytes:
        raise ValueError("PDF file is empty.")

    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        return {
            "page_count": doc.page_count,
            "metadata": doc.metadata or {},
        }


def extract_page_text(pdf_bytes: bytes, page_number: int) -> str:
    """Extract all text from a 1-indexed page of a PDF byte stream."""
    if not pdf_bytes:
        raise ValueError("PDF file is empty.")

    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        if page_number < 1 or page_number > doc.page_count:
            raise ValueError(
                f"Page number {page_number} is out of range (1–{doc.page_count})."
            )
        page = doc[page_number - 1]
        return page.get_text("text")


def render_page_png(pdf_bytes: bytes, page_number: int, zoom: float = 1.5) -> bytes:
    """Render a 1-indexed PDF page to PNG bytes for optional preview."""
    if not pdf_bytes:
        raise ValueError("PDF file is empty.")

    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        if page_number < 1 or page_number > doc.page_count:
            raise ValueError(
                f"Page number {page_number} is out of range (1–{doc.page_count})."
            )
        page = doc[page_number - 1]
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        return pixmap.tobytes("png")
