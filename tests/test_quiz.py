"""Offline unit tests for grounded quiz generator."""

import json
import unittest

from quiz import _parse_quiz_json, generate_quiz

FAKE_PASSAGES = [
    {
        "id": "dc_p78_1",
        "book": "Fiore_DC_Electrical_Circuit_Analysis.pdf",
        "page": 78,
        "section": "3.5 Ohm's Law",
        "text": "Ohm's law states V = I * R.",
        "score": 0.9,
    }
]


class TestQuiz(unittest.TestCase):
    def test_generate_quiz_maps_citations_and_rejects_bad_source_id(self) -> None:
        def fake_llm(_messages):
            return json.dumps(
                [
                    {
                        "question": "What does Ohm's law state?",
                        "options": ["A) V = I * R", "B) V = I / R", "C) P = R * I", "D) Q = C * V"],
                        "correct": "A",
                        "explanation": "Voltage equals current times resistance.",
                        "source_id": 1,
                    },
                    {
                        "question": "Invalid source test?",
                        "options": ["A) 1", "B) 2", "C) 3", "D) 4"],
                        "correct": "B",
                        "explanation": "Test.",
                        "source_id": 99,
                    },
                ]
            )

        res = generate_quiz(
            "Ohm's law",
            num_questions=2,
            retriever_fn=lambda _q, _k: FAKE_PASSAGES,
            llm_fn=fake_llm,
        )
        self.assertEqual(len(res["questions"]), 2)
        self.assertEqual(
            res["questions"][0]["citation"],
            "(Fiore_DC_Electrical_Circuit_Analysis.pdf, p. 78)",
        )
        self.assertEqual(res["questions"][1]["citation"], "Source not verified")

    def test_parse_quiz_json_handles_trailing_commas_and_prose(self) -> None:
        messy = (
            'Here is your quiz:\n```json\n'
            '[{"question": "What is \\tau?", "options": ["A) RC", "B) R/C"], '
            '"correct": "A", "explanation": "Time constant.", "source_id": 1,},]\n```'
        )
        parsed = _parse_quiz_json(messy)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["correct"], "A")


if __name__ == "__main__":
    unittest.main()
