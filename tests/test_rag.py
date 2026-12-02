"""Unit tests for ID-based RAG citations and FastAPI /ask handler."""

import os
import unittest
from unittest.mock import patch

from api import AskRequest, ask, health
from rag import build_prompt, call_llm, render_id_citations

SAMPLE_PASSAGES = [
    {
        "book": "Fiore_DC_Electrical_Circuit_Analysis.pdf",
        "page": 78,
        "section": "3.5 Ohm's Law",
        "content_type": "content",
        "score": 0.85,
        "preview": "Ohm's law...",
        "text": "V = I * R is Ohm's law.",
    },
    {
        "book": "Fiore_Semiconductor_Devices.pdf",
        "page": 259,
        "section": "9.3 Extensions and Refinements",
        "content_type": "content",
        "score": 0.82,
        "preview": "Bypass capacitor...",
        "text": "Bypass capacitors provide an AC ground.",
    },
]


class TestRag(unittest.TestCase):
    def test_build_prompt_uses_ids_without_page_numbers(self) -> None:
        messages = build_prompt("What is Ohm's law?", SAMPLE_PASSAGES)
        self.assertEqual(len(messages), 2)
        user_msg = messages[1]["content"]
        self.assertIn("[1]", user_msg)
        self.assertIn("[2]", user_msg)
        self.assertNotIn("Page: 78", user_msg)
        self.assertNotIn("Page: 259", user_msg)

    def test_render_id_citations_maps_valid_ids(self) -> None:
        rendered, check = render_id_citations(
            "Ohm's law is V = I * R [1].", SAMPLE_PASSAGES
        )
        self.assertEqual(
            rendered,
            "Ohm's law is V = I * R (Fiore_DC_Electrical_Circuit_Analysis.pdf, p. 78).",
        )
        self.assertTrue(check["valid"])
        self.assertEqual(check["invalid_ids"], [])
        self.assertEqual(
            check["cited"],
            [{"book": "Fiore_DC_Electrical_Circuit_Analysis.pdf", "page": 78}],
        )

    def test_render_id_citations_drops_and_flags_out_of_range_ids(self) -> None:
        rendered, check = render_id_citations(
            "Valid claim [2] and bad claim [6].", SAMPLE_PASSAGES
        )
        self.assertNotIn("[6]", rendered)
        self.assertIn("(Fiore_Semiconductor_Devices.pdf, p. 259)", rendered)
        self.assertFalse(check["valid"])
        self.assertEqual(check["invalid_ids"], [6])
        self.assertIn("warning", check)

    def test_render_id_citations_warns_when_no_citation_and_not_not_found(self) -> None:
        _rendered, check = render_id_citations(
            "Voltage equals current times resistance.", SAMPLE_PASSAGES
        )
        self.assertFalse(check["valid"])
        self.assertIn("no valid citations", check["warning"].lower())

    def test_render_id_citations_allows_not_found_without_citations(self) -> None:
        _rendered, check = render_id_citations(
            "I cannot find the answer to this question in the provided textbook passages.",
            SAMPLE_PASSAGES,
        )
        self.assertTrue(check["valid"])
        self.assertEqual(check["cited"], [])

    @patch("rag.call_llm", return_value="Ohm's law states V = I * R [1].")
    @patch("rag.retrieve", return_value=SAMPLE_PASSAGES)
    def test_fastapi_ask_endpoint(self, _mock_retrieve, _mock_llm) -> None:
        self.assertEqual(health(), {"status": "ok"})
        data = ask(AskRequest(question="What is Ohm's law?"))
        self.assertIn("(Fiore_DC_Electrical_Circuit_Analysis.pdf, p. 78)", data["answer"])
        self.assertTrue(data["citation_check"]["valid"])
        self.assertEqual(len(data["sources"]), 2)

    def test_call_llm_requires_api_key(self) -> None:
        with patch.dict(os.environ, {"NVIDIA_API_KEY": ""}, clear=False):
            with self.assertRaises(ValueError):
                call_llm([{"role": "user", "content": "hi"}], api_key="")


if __name__ == "__main__":
    unittest.main()
