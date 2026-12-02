"""Unit tests for eval.py metrics and miss reporting."""

import json
from pathlib import Path
import tempfile
import unittest

from eval import format_markdown_report, run_evaluation


class TestEval(unittest.TestCase):
    def test_run_evaluation_book_and_page_matching(self) -> None:
        questions = [
            {
                "id": "q1",
                "difficulty": "easy",
                "book": "BookA.pdf",
                "question": "Q1?",
                "expected_pages": [10],
                "page_evidence": "On p.10",
                "type": "concept",
            },
            {
                "id": "q2",
                "difficulty": "hard",
                "book": "BookB.pdf",
                "question": "Q2?",
                "expected_pages": [20],
                "page_evidence": "On p.20",
                "type": "concept",
            },
        ]

        def fake_retriever(question: str, k: int) -> list[dict]:
            if question == "Q1?":
                return [
                    {"book": "BookB.pdf", "page": 10, "section": "WrongBook", "text": "Wrong", "score": 0.9},
                    {"book": "BookA.pdf", "page": 10, "section": "RightBook", "text": "Right", "score": 0.8},
                ]
            return [
                {"book": "BookA.pdf", "page": 20, "section": "WrongBook", "text": "Wrong", "score": 0.7},
            ]

        with tempfile.TemporaryDirectory() as tmp:
            q_path = Path(tmp) / "eval_questions.json"
            q_path.write_text(json.dumps(questions), encoding="utf-8")
            report = run_evaluation(q_path, fake_retriever, "fake", k=5)

        self.assertEqual(report["overall"]["hits"], 1)
        self.assertEqual(report["overall"]["total"], 2)
        self.assertEqual(report["overall"]["hit_rate"], 0.5)
        self.assertEqual(report["overall"]["mrr"], 0.25)
        self.assertEqual(report["results"][0]["first_hit_rank"], 2)
        self.assertFalse(report["results"][1]["hit"])
        md = format_markdown_report(report)
        self.assertIn("Top-5 Hit Rate", md)


if __name__ == "__main__":
    unittest.main()
