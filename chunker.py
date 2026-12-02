"""Build page-bounded, TOC-mapped text chunks from textbook PDFs into chunks.jsonl."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re

import pymupdf

DEFAULT_BOOKS = [
    "Fiore_DC_Electrical_Circuit_Analysis.pdf",
    "Fiore_Semiconductor_Devices.pdf",
]


@dataclass(frozen=True)
class TocSection:
    """A leaf section parsed from a book's Table of Contents."""

    chapter: str
    title: str
    start_page: int


def _dedupe_repeated_text(text: str) -> str:
    """Collapse shadow-printed duplicate strings like 'Foo Foo' or '17 17 Frequency Frequency'."""
    text = re.sub(r"\s+", " ", text).strip()
    n = len(text)
    if n >= 4 and n % 2 == 1 and text[n // 2] == " ":
        left, right = text[: n // 2], text[n // 2 + 1 :]
        if left == right:
            return left
    return text


def _dedupe_heading_paragraph(text: str) -> str:
    """Collapse shadow-printed doubled headings without altering normal prose."""
    text = _dedupe_repeated_text(text)
    # Only apply phrase-level deduplication to short, non-sentence heading-like lines.
    if len(text) <= 140 and not text.endswith((".", "?", "!")):
        prev = None
        while prev != text:
            prev = text
            text = re.sub(r"\b(\S+(?:\s+\S+){0,6})\s+\1\b", r"\1", text)
            text = _dedupe_repeated_text(text)
    return text


def _clean_toc_row(parts: list[str]) -> tuple[str, int] | None:
    """Extract (title, page_number) from a TOC row's ordered text spans."""
    # Some PDFs render chapter headings twice (bold/shadow) on the same row.
    deduped_parts: list[str] = []
    for part in parts:
        p = part.strip()
        if p and (not deduped_parts or deduped_parts[-1] != p):
            deduped_parts.append(p)

    row_text = " ".join(deduped_parts).strip()
    if not row_text:
        return None

    m = re.match(r"^(.+?)\s+(?:[\.\s]+)?(\d+)$", row_text)
    if not m:
        return None

    title_raw = re.sub(r"[\s\.]+$", "", m.group(1)).strip()
    page_num = int(m.group(2))

    # Handle 'Chapter 1: Foo Chapter 1: Foo 14' -> strip trailing page number if repeated.
    title_clean = _dedupe_repeated_text(title_raw)
    m_dup_pg = re.match(rf"^(.+?)\s+{page_num}$", title_clean)
    if m_dup_pg:
        title_clean = _dedupe_repeated_text(m_dup_pg.group(1))

    if not title_clean:
        return None
    return title_clean, page_num


def _is_chapter_heading(title: str) -> bool:
    return bool(re.match(r"^(Chapter\s+\d+\s*:|Appendices\b)", title, re.IGNORECASE))


def extract_toc_sections(doc: pymupdf.Document) -> list[TocSection]:
    """Parse the printed Table of Contents pages into ordered leaf sections."""
    toc_start_page: int | None = None
    for idx in range(min(20, doc.page_count)):
        if "table of contents" in doc[idx].get_text("text").lower():
            toc_start_page = idx + 1
            break

    if toc_start_page is None:
        raise ValueError("Could not locate 'Table of Contents' page in PDF.")

    raw_entries: list[tuple[str, int]] = []
    first_content_page: int | None = None

    for pno in range(toc_start_page, doc.page_count + 1):
        if first_content_page is not None and pno >= first_content_page:
            break

        page = doc[pno - 1]
        rows: dict[int, list[tuple[float, str]]] = {}
        for block in page.get_text("dict").get("blocks", []):
            for line in block.get("lines", []):
                y_key = round(line["bbox"][1] / 3) * 3
                line_text = "".join(span["text"] for span in line.get("spans", [])).strip()
                if line_text:
                    rows.setdefault(y_key, []).append((line["bbox"][0], line_text))

        for y_key in sorted(rows):
            ordered = [txt for _, txt in sorted(rows[y_key], key=lambda item: item[0])]
            joined = " ".join(ordered).strip()
            if joined == str(pno) or joined.lower() == "table of contents":
                continue

            parsed = _clean_toc_row(ordered)
            if parsed is None:
                continue

            title, start_page = parsed
            if not (1 <= start_page <= doc.page_count):
                continue

            if first_content_page is None and start_page > pno:
                first_content_page = start_page

            raw_entries.append((title, start_page))

    # Build leaf sections while tracking current chapter context.
    sections: list[TocSection] = []
    current_chapter = ""
    for idx, (title, start_page) in enumerate(raw_entries):
        if _is_chapter_heading(title):
            current_chapter = title
            # Keep chapter entry only if the next entry does not start on the same page.
            has_same_page_child = (
                idx + 1 < len(raw_entries)
                and raw_entries[idx + 1][1] == start_page
                and not _is_chapter_heading(raw_entries[idx + 1][0])
            )
            if has_same_page_child:
                continue

        if sections and sections[-1].title == title and sections[-1].start_page == start_page:
            continue

        sections.append(
            TocSection(
                chapter=current_chapter or title,
                title=title,
                start_page=start_page,
            )
        )

    return sections


def _get_page_paragraphs(page: pymupdf.Page, page_number: int) -> list[str]:
    """Extract clean paragraphs in reading order from a single PDF page."""
    blocks = page.get_text("blocks")
    text_blocks = [b for b in blocks if b[6] == 0]
    text_blocks.sort(key=lambda b: (round(b[1], 1), round(b[0], 1)))

    paragraphs: list[str] = []
    for b in text_blocks:
        raw = b[4].strip()
        if not raw:
            continue
        # Deduplicate consecutive identical lines within a block (shadow-printed headings).
        raw_lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        deduped_lines: list[str] = []
        for ln in raw_lines:
            if not deduped_lines or deduped_lines[-1] != ln:
                deduped_lines.append(ln)
        # Join soft line wraps within a block into single spaces.
        normalized = " ".join(deduped_lines)
        normalized = re.sub(r"[ \t]{2,}", " ", normalized).strip()
        normalized = _dedupe_heading_paragraph(normalized)
        if not normalized or normalized == str(page_number):
            continue
        paragraphs.append(normalized)
    return paragraphs


def _is_meaningless_tiny_body(body: str) -> bool:
    """Return True if a short (< 100 char) body is filler/banner noise rather than a real sentence."""
    stripped = body.strip()
    if not stripped:
        return True
    # End-of-chapter blank Notes pages.
    if re.fullmatch(r"(?:Notes|\W)+", stripped, re.IGNORECASE):
        return True
    # Attribution/comic captions without instructional content.
    if stripped.lower().startswith("comic courtesy of "):
        return True
    # Keep short meaningful definitions/sentences (e.g. >= 5 words ending in sentence punctuation).
    words = stripped.split()
    has_sentence_end = stripped.endswith((".", "?", "!"))
    if has_sentence_end and len(words) >= 5:
        return False
    # Otherwise, short fragments (< 100 chars) without sentence structure are banners/labels.
    return len(stripped) < 100


def _heading_matches_paragraph(section_title: str, paragraph: str) -> bool:
    """Check whether a paragraph starts with the given section's heading."""
    p_norm = re.sub(r"\s+", " ", paragraph).strip()
    t_norm = re.sub(r"\s+", " ", section_title).strip()

    # Match numbered sections like '1.2' or '10.3' at the start of the paragraph.
    m_num = re.match(r"^(\d+\.\d+)\b", t_norm)
    if m_num:
        sec_num = re.escape(m_num.group(1))
        return bool(re.match(rf"^{sec_num}\b", p_norm))

    # Match appendix headings like 'A: Standard Component Sizes'.
    m_app = re.match(r"^([A-Z]):\s+(.+)$", t_norm)
    if m_app:
        letter = re.escape(m_app.group(1))
        rest = re.escape(m_app.group(2)[:20])
        return bool(
            re.match(rf"^(?:Appendix\s+)?{letter}\b", p_norm, re.IGNORECASE)
            or re.search(rest, p_norm, re.IGNORECASE)
        )

    # Match named sections ('Summary', 'Exercises', 'Review Questions', 'Problem Set').
    return p_norm.lower().startswith(t_norm.lower())


def _split_long_paragraph(paragraph: str, max_body_chars: int) -> list[str]:
    """Fallback split at sentence boundaries if a single paragraph exceeds max_body_chars."""
    if len(paragraph) <= max_body_chars:
        return [paragraph]

    sentences = re.split(r"(?<=[.!?])\s+", paragraph)
    pieces: list[str] = []
    current = ""
    for sent in sentences:
        if not sent:
            continue
        candidate = f"{current} {sent}".strip() if current else sent
        if len(candidate) <= max_body_chars:
            current = candidate
        else:
            if current:
                pieces.append(current)
            if len(sent) <= max_body_chars:
                current = sent
            else:
                # Hard wrap only as a last resort for unbroken tokens.
                for i in range(0, len(sent), max_body_chars):
                    pieces.append(sent[i : i + max_body_chars])
                current = ""
    if current:
        pieces.append(current)
    return pieces


def _chunk_paragraphs_on_page(
    paragraphs: list[str],
    max_body_chars: int,
    min_body_chars: int = 150,
) -> list[str]:
    """Group paragraphs into chunks <= max_body_chars and merge tiny pieces on the same page."""
    if not paragraphs:
        return []

    expanded: list[str] = []
    for para in paragraphs:
        expanded.extend(_split_long_paragraph(para, max_body_chars))

    pieces: list[str] = []
    current = ""
    for para in expanded:
        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) <= max_body_chars:
            current = candidate
        else:
            if current:
                pieces.append(current)
            current = para
    if current:
        pieces.append(current)

    # Merge tiny pieces (< min_body_chars) with a neighbour on the same page.
    i = 0
    while i < len(pieces) and len(pieces) > 1:
        if len(pieces[i]) < min_body_chars:
            if i + 1 < len(pieces) and len(pieces[i]) + 2 + len(pieces[i + 1]) <= max_body_chars:
                pieces[i + 1] = f"{pieces[i]}\n\n{pieces[i + 1]}"
                pieces.pop(i)
                continue
            if i > 0 and len(pieces[i - 1]) + 2 + len(pieces[i]) <= max_body_chars:
                pieces[i - 1] = f"{pieces[i - 1]}\n\n{pieces[i]}"
                pieces.pop(i)
                continue
        i += 1

    return pieces


def _format_prefix(section: TocSection) -> str:
    if section.chapter and section.chapter != section.title:
        return f"{section.chapter} — {section.title}"
    return section.title


def classify_content_type(section_title: str, body: str) -> str:
    """Classify a chunk into content, solved_example, exercise, answers, summary, or objectives."""
    sec_lower = section_title.strip().lower()
    if sec_lower in ("exercises", "review questions", "problem set"):
        return "exercise"
    if sec_lower.startswith("answers to ") or "answers to selected" in sec_lower:
        return "answers"
    if sec_lower == "summary":
        return "summary"
    if "chapter objectives" in sec_lower:
        return "objectives"
    if re.search(r"(?:^|\n\n)Example\s+\d+\.\d+\b", body):
        return "solved_example"
    return "content"


def chunk_book(
    pdf_path: Path,
    max_chars: int = 1500,
    min_body_chars: int = 150,
) -> list[dict[str, object]]:
    """Extract page-bounded, section-prefixed chunks from a textbook PDF."""
    chunks: list[dict[str, object]] = []
    book_name = pdf_path.name
    book_slug = pdf_path.stem.lower()

    with pymupdf.open(pdf_path) as doc:
        sections = extract_toc_sections(doc)
        if not sections:
            return chunks

        # Group sections by their start_page for fast page-by-page lookup.
        starts_on_page: dict[int, list[TocSection]] = {}
        for sec in sections:
            starts_on_page.setdefault(sec.start_page, []).append(sec)

        active_section: TocSection | None = None
        first_page = sections[0].start_page

        for page_num in range(first_page, doc.page_count + 1):
            page = doc[page_num - 1]
            paragraphs = _get_page_paragraphs(page, page_num)
            if not paragraphs:
                if page_num in starts_on_page:
                    active_section = starts_on_page[page_num][-1]
                continue

            new_sections = starts_on_page.get(page_num, [])
            page_segments: list[tuple[TocSection, list[str]]] = []

            if not new_sections:
                if active_section is not None:
                    page_segments.append((active_section, paragraphs))
            else:
                # Split paragraphs on this page across any section headings that appear.
                remaining = paragraphs
                for idx, sec in enumerate(new_sections):
                    match_idx: int | None = None
                    for p_i, para in enumerate(remaining):
                        if _heading_matches_paragraph(sec.title, para):
                            match_idx = p_i
                            break

                    if match_idx is not None:
                        if idx == 0 and match_idx > 0 and active_section is not None:
                            page_segments.append((active_section, remaining[:match_idx]))
                        remaining = remaining[match_idx:]
                    elif idx == 0 and active_section is not None and len(new_sections) == 1:
                        # Heading text didn't match verbatim; assign page to the new section.
                        pass

                    # Find where the next section on the same page begins.
                    next_match_idx: int | None = None
                    if idx + 1 < len(new_sections):
                        next_sec = new_sections[idx + 1]
                        for p_i in range(1, len(remaining)):
                            if _heading_matches_paragraph(next_sec.title, remaining[p_i]):
                                next_match_idx = p_i
                                break

                    if next_match_idx is not None:
                        page_segments.append((sec, remaining[:next_match_idx]))
                        remaining = remaining[next_match_idx:]
                    else:
                        page_segments.append((sec, remaining))
                        remaining = []

                active_section = new_sections[-1]

            chunk_idx_on_page = 0
            for sec, seg_paragraphs in page_segments:
                if not seg_paragraphs:
                    continue
                prefix = _format_prefix(sec)
                max_body_chars = max(200, max_chars - len(prefix) - 2)
                bodies = _chunk_paragraphs_on_page(
                    seg_paragraphs,
                    max_body_chars=max_body_chars,
                    min_body_chars=min_body_chars,
                )
                for body in bodies:
                    if len(body) < 100 and _is_meaningless_tiny_body(body):
                        continue
                    chunk_idx_on_page += 1
                    full_text = f"{prefix}\n\n{body}"
                    if len(full_text) < 100 and _is_meaningless_tiny_body(body):
                        chunk_idx_on_page -= 1
                        continue
                    chunks.append(
                        {
                            "id": f"{book_slug}_p{page_num}_{chunk_idx_on_page}",
                            "book": book_name,
                            "chapter": sec.chapter,
                            "section": sec.title,
                            "page": page_num,
                            "content_type": classify_content_type(sec.title, body),
                            "text": full_text,
                        }
                    )

    return chunks


def generate_chunks_jsonl(
    book_paths: list[Path],
    output_path: Path,
    max_chars: int = 1500,
    min_body_chars: int = 150,
) -> list[dict[str, object]]:
    """Generate a combined chunks.jsonl file from the given PDF books."""
    all_chunks: list[dict[str, object]] = []
    for path in book_paths:
        all_chunks.extend(
            chunk_book(path, max_chars=max_chars, min_body_chars=min_body_chars)
        )

    with output_path.open("w", encoding="utf-8") as f:
        for chunk in all_chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    return all_chunks


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate page-bounded, TOC-mapped chunks.jsonl from textbook PDFs."
    )
    parser.add_argument(
        "--books",
        nargs="+",
        default=DEFAULT_BOOKS,
        help="PDF filenames or paths to process.",
    )
    parser.add_argument(
        "--output",
        default="chunks.jsonl",
        help="Output JSONL path (default: chunks.jsonl).",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=1500,
        help="Maximum characters per chunk including section prefix (default: 1500).",
    )
    args = parser.parse_args()

    book_paths = [Path(b) for b in args.books]
    output_path = Path(args.output)
    chunks = generate_chunks_jsonl(book_paths, output_path, max_chars=args.max_chars)
    print(f"Wrote {len(chunks)} chunks to {output_path}")


if __name__ == "__main__":
    main()
