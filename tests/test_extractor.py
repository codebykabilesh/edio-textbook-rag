"""Unit tests for PDF text extraction using sample workspace PDFs."""

from pathlib import Path
import unittest

from extractor import extract_page_text, get_pdf_info, render_page_png

SAMPLE_PDF = Path(__file__).resolve().parent.parent / "Electronics_Reference_Pack.pdf"


class TestExtractor(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pdf_bytes = SAMPLE_PDF.read_bytes()

    def test_get_pdf_info(self) -> None:
        info = get_pdf_info(self.pdf_bytes)
        self.assertGreater(info["page_count"], 0)

    def test_extract_first_page(self) -> None:
        text = extract_page_text(self.pdf_bytes, 1)
        self.assertIsInstance(text, str)
        self.assertGreater(len(text.strip()), 0)

    def test_render_page_png(self) -> None:
        png = render_page_png(self.pdf_bytes, 1)
        self.assertTrue(png.startswith(b"\x89PNG"))

    def test_invalid_page_number_raises(self) -> None:
        info = get_pdf_info(self.pdf_bytes)
        with self.assertRaises(ValueError):
            extract_page_text(self.pdf_bytes, 0)
        with self.assertRaises(ValueError):
            extract_page_text(self.pdf_bytes, int(info["page_count"]) + 1)

    def test_empty_bytes_raises(self) -> None:
        with self.assertRaises(ValueError):
            get_pdf_info(b"")


if __name__ == "__main__":
    unittest.main()
