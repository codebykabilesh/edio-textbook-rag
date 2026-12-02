"""Unit tests for retrieval helpers."""

import unittest

from retrieve import BGE_QUERY_PREFIX, format_query, retrieve


class TestRetrieve(unittest.TestCase):
    def test_format_query_adds_prefix_once(self) -> None:
        q = "What is Ohm's Law?"
        formatted = format_query(q)
        self.assertTrue(formatted.startswith(BGE_QUERY_PREFIX))
        self.assertEqual(format_query(formatted), formatted)

    def test_empty_question_raises(self) -> None:
        with self.assertRaises(ValueError):
            retrieve("   ")


if __name__ == "__main__":
    unittest.main()
