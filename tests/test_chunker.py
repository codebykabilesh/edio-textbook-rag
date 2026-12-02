"""Unit tests for TOC-mapped, page-bounded PDF chunking."""

from pathlib import Path
import unittest

import pymupdf

from chunker import (
    _chunk_paragraphs_on_page,
    _dedupe_heading_paragraph,
    _is_meaningless_tiny_body,
    chunk_book,
    classify_content_type,
    extract_toc_sections,
)

ROOT = Path(__file__).resolve().parent.parent
DC_BOOK = ROOT / "Fiore_DC_Electrical_Circuit_Analysis.pdf"
SEMI_BOOK = ROOT / "Fiore_Semiconductor_Devices.pdf"


class TestChunker(unittest.TestCase):
    def test_toc_extraction_both_books(self) -> None:
        for path in (DC_BOOK, SEMI_BOOK):
            with pymupdf.open(path) as doc:
                sections = extract_toc_sections(doc)
            self.assertGreater(len(sections), 50)
            for sec in sections:
                self.assertNotIn("...", sec.title)
                self.assertGreaterEqual(sec.start_page, 10)

    def test_merge_tiny_pieces_on_same_page(self) -> None:
        paragraphs = ["1.1 Intro\nShort line.", "This is a much longer paragraph " * 10]
        pieces = _chunk_paragraphs_on_page(paragraphs, max_body_chars=1000, min_body_chars=150)
        self.assertEqual(len(pieces), 1)
        self.assertIn("1.1 Intro", pieces[0])

    def test_split_long_page_at_paragraphs(self) -> None:
        p1 = "First paragraph. " * 40
        p2 = "Second paragraph. " * 40
        pieces = _chunk_paragraphs_on_page([p1, p2], max_body_chars=800, min_body_chars=150)
        self.assertGreaterEqual(len(pieces), 2)
        for piece in pieces:
            self.assertLessEqual(len(piece), 800)

    def test_dedupe_heading_paragraph(self) -> None:
        self.assertEqual(_dedupe_heading_paragraph("Summary Summary"), "Summary")
        self.assertEqual(
            _dedupe_heading_paragraph("17 17 Frequency Frequency Limits Limits"),
            "17 Frequency Limits",
        )
        prose = "This value is 2 2 times larger."
        self.assertEqual(_dedupe_heading_paragraph(prose), prose)

    def test_tiny_chunk_filter_preserves_definitions(self) -> None:
        self.assertTrue(_is_meaningless_tiny_body("Notes\n\n♫♫"))
        self.assertTrue(_is_meaningless_tiny_body("3 Diode Applications"))
        self.assertTrue(_is_meaningless_tiny_body("VCE"))
        self.assertTrue(_is_meaningless_tiny_body("Comic courtesy of xkcd.com"))
        self.assertFalse(
            _is_meaningless_tiny_body(
                "Ohm's law states that current equals voltage divided by resistance."
            )
        )

    def test_classify_content_type(self) -> None:
        self.assertEqual(classify_content_type("Exercises", "1. Find R."), "exercise")
        self.assertEqual(classify_content_type("Problem Set", "2. Compute I."), "exercise")
        self.assertEqual(classify_content_type("Review Questions", "Why?"), "exercise")
        self.assertEqual(classify_content_type("Summary", "Key points."), "summary")
        self.assertEqual(
            classify_content_type("1.0 Chapter Objectives", "Understand Ohm's law."),
            "objectives",
        )
        self.assertEqual(
            classify_content_type("D: Answers to Selected Odd-Numbered Problems", "1. 5 V"),
            "answers",
        )
        self.assertEqual(
            classify_content_type("1.2 Significant Digits", "Example 1.2\n\nCompute 55 * 10."),
            "solved_example",
        )
        self.assertEqual(
            classify_content_type("1.2 Significant Digits", "Resolution is the smallest digit."),
            "content",
        )

    def test_chunk_book_constraints(self) -> None:
        chunks = chunk_book(DC_BOOK, max_chars=1500)
        self.assertGreater(len(chunks), 100)
        valid_types = {"content", "solved_example", "exercise", "answers", "summary", "objectives"}
        for c in chunks:
            self.assertLessEqual(len(str(c["text"])), 1500)
            self.assertGreaterEqual(len(str(c["text"])), 100)
            self.assertIn(c["content_type"], valid_types)
            self.assertTrue(str(c["text"]).startswith(str(c["chapter"])) or str(c["text"]).startswith(str(c["section"])))
            self.assertIsInstance(c["page"], int)


if __name__ == "__main__":
    unittest.main()
