"""Offline unit tests for chat_service router and formula source confirmation."""

import json
import unittest
from unittest.mock import patch

from chat_service import confirm_formula_source, is_numerical_question, route_and_answer

FAKE_PASSAGES = [
    {
        "id": "dc_p83_1",
        "book": "Fiore_DC_Electrical_Circuit_Analysis.pdf",
        "page": 83,
        "section": "3.7 Series Analysis",
        "text": "The voltage divider rule VRx = E * Rx / RTotal.",
        "score": 0.9,
    }
]


class TestChatService(unittest.TestCase):
    def test_is_numerical_question_router(self) -> None:
        self.assertTrue(is_numerical_question("Calculate RC time constant for 4.7 kOhm and 10 uF"))
        self.assertTrue(is_numerical_question("A 12 V source with 1 kOhm in series"))
        self.assertFalse(is_numerical_question("What is the capital of France?"))
        self.assertFalse(is_numerical_question("Why does supply voltage drop under heavy load?"))

    def test_confirm_formula_source(self) -> None:
        self.assertTrue(confirm_formula_source("voltage_divider", "Here is the voltage divider rule."))
        self.assertFalse(confirm_formula_source("voltage_divider", "Unrelated capacitor paragraph."))

    @patch("chat_service.hybrid_retrieve", return_value=FAKE_PASSAGES)
    def test_missing_value_falls_back_to_book_chat(self, _mock_ret) -> None:
        def fake_llm(messages):
            sys_txt = messages[0]["content"]
            if "extract structured formula inputs" in sys_txt.lower():
                return json.dumps(
                    {"formula": "voltage_divider", "known": {"V_in": "15 V", "R1": "10 kOhm"}, "solve_for": "V_out"}
                )
            return "A voltage divider splits voltage across series resistors [1]."

        res = route_and_answer(
            "Find output voltage of divider with R1 = 10 kOhm and 15 V input",
            pipeline="hybrid",
            llm_fn=fake_llm,
        )
        self.assertEqual(res["mode"], "book_chat")
        self.assertIn("R2", res["calculator_fallback_notice"])
        self.assertIn("(Fiore_DC_Electrical_Circuit_Analysis.pdf, p. 83)", res["answer"])


if __name__ == "__main__":
    unittest.main()
