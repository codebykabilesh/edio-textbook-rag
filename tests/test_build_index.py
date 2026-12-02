"""Unit tests for build_index helpers."""

import unittest

from build_index import build_metadata, prepare_document_text


class TestBuildIndex(unittest.TestCase):
    def test_prepare_document_text_no_duplicate_title(self) -> None:
        chunk = {
            "chapter": "Chapter 1: Fundamentals",
            "section": "1.2 Significant Digits and Resolution",
            "text": "Chapter 1: Fundamentals — 1.2 Significant Digits and Resolution\n\nBody text.",
        }
        doc_text = prepare_document_text(chunk)
        self.assertEqual(doc_text.count("1.2 Significant Digits and Resolution"), 1)
        self.assertEqual(doc_text, chunk["text"])

    def test_prepare_document_text_prepends_when_missing(self) -> None:
        chunk = {
            "chapter": "Chapter 1: Fundamentals",
            "section": "1.2 Significant Digits and Resolution",
            "text": "Body text without prefix.",
        }
        doc_text = prepare_document_text(chunk)
        self.assertTrue(doc_text.startswith("1.2 Significant Digits and Resolution\n\n"))

    def test_build_metadata(self) -> None:
        chunk = {
            "id": "book_p10_1",
            "book": "Book.pdf",
            "chapter": "Chapter 1",
            "section": "1.1 Intro",
            "page": 10,
            "content_type": "content",
        }
        meta = build_metadata(chunk)
        self.assertEqual(
            meta,
            {
                "book": "Book.pdf",
                "chapter": "Chapter 1",
                "section": "1.1 Intro",
                "page": 10,
                "content_type": "content",
            },
        )


if __name__ == "__main__":
    unittest.main()
