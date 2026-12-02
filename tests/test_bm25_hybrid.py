"""Unit tests for electronics BM25 tokenizer and hybrid RRF fusion."""

import unittest
from unittest.mock import patch

from bm25_index import tokenize_electronics
from eval import hybrid_retrieve, rerank_retrieve


class TestBm25AndHybrid(unittest.TestCase):
    def test_tokenize_electronics_preserves_units_symbols_and_terms(self) -> None:
        tokens = tokenize_electronics("4.7 kΩ, 10 μF, h_FE, Q-point, β = 100")
        self.assertIn("4.7", tokens)
        self.assertIn("kohm", tokens)
        self.assertIn("10", tokens)
        self.assertIn("uf", tokens)
        self.assertIn("h_fe", tokens)
        self.assertIn("q-point", tokens)
        self.assertIn("beta", tokens)

    @patch("eval.bm25_retrieve")
    @patch("eval.vector_retrieve")
    def test_hybrid_retrieve_rrf_dedupes_and_merges(self, mock_vec, mock_bm25) -> None:
        mock_vec.return_value = [
            {"id": "c1", "book": "B1", "page": 1, "section": "S1", "text": "t1", "score": 0.9},
            {"id": "c2", "book": "B1", "page": 2, "section": "S2", "text": "t2", "score": 0.8},
        ]
        mock_bm25.return_value = [
            {"id": "c2", "book": "B1", "page": 2, "section": "S2", "text": "t2", "score": 5.0},
            {"id": "c3", "book": "B2", "page": 3, "section": "S3", "text": "t3", "score": 4.0},
        ]
        hits = hybrid_retrieve("test", k=3, candidates=15, rrf_k=60)
        self.assertEqual([h["id"] for h in hits], ["c2", "c1", "c3"])
        self.assertAlmostEqual(hits[0]["score"], 1 / 62 + 1 / 61, places=5)

    @patch("eval._get_reranker")
    @patch("eval.hybrid_retrieve")
    def test_rerank_retrieve_returns_k_sorted_from_hybrid_pool(
        self, mock_hybrid, mock_get_reranker
    ) -> None:
        pool = [
            {
                "id": f"c{i}",
                "book": "Book.pdf",
                "page": i,
                "section": f"Sec {i}",
                "text": f"Text {i}",
                "score": 0.01,
            }
            for i in range(1, 16)
        ]
        mock_hybrid.return_value = pool

        class FakeCrossEncoder:
            def predict(self, pairs):
                return [float(i) for i in range(len(pairs))]

        mock_get_reranker.return_value = FakeCrossEncoder()

        hits = rerank_retrieve("test question", k=5, candidates=15)
        self.assertEqual(len(hits), 5)
        scores = [h["score"] for h in hits]
        self.assertEqual(scores, sorted(scores, reverse=True))
        pool_ids = {p["id"] for p in pool}
        self.assertTrue(all(h["id"] in pool_ids for h in hits))
        self.assertEqual([h["id"] for h in hits], ["c15", "c14", "c13", "c12", "c11"])


if __name__ == "__main__":
    unittest.main()
