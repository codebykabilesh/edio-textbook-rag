"""Offline unit tests for SymPy electronics calculator, SI units, and validation."""

import json
import unittest

from calculator import (
    calculate_from_question,
    format_si_value,
    parse_value_with_unit,
    solve_formula,
)

FAKE_PASSAGES = [
    {
        "id": "dc_p83_1",
        "book": "Fiore_DC_Electrical_Circuit_Analysis.pdf",
        "page": 83,
        "section": "3.7 Series Analysis",
        "text": "VRx = E * Rx / RTotal",
        "score": 0.9,
    }
]


def _fake_retriever(_query: str, _k: int):
    return FAKE_PASSAGES


class TestCalculator(unittest.TestCase):
    def test_unit_parsing_si_prefixes(self) -> None:
        self.assertAlmostEqual(parse_value_with_unit("2.2 kOhm")[0], 2200.0)
        self.assertEqual(parse_value_with_unit("2.2 kOhm")[1], "Ohm")
        self.assertAlmostEqual(parse_value_with_unit("10 uF")[0], 1e-5)
        self.assertAlmostEqual(parse_value_with_unit("10 µF")[0], 1e-5)
        self.assertAlmostEqual(parse_value_with_unit("5 mA")[0], 0.005)
        self.assertAlmostEqual(parse_value_with_unit("100 pF")[0], 1e-10)
        self.assertAlmostEqual(parse_value_with_unit("4.7 nF")[0], 4.7e-9)
        self.assertAlmostEqual(parse_value_with_unit("1.5 MOhm")[0], 1.5e6)
        self.assertEqual(format_si_value(0.00375, "A"), "3.75 mA")
        self.assertEqual(format_si_value(0.047, "s"), "47 ms")

    def test_all_seven_formulas(self) -> None:
        r1 = solve_formula("ohms_law", {"V": "12 V", "R": "4 kOhm"}, "I", _fake_retriever)
        self.assertTrue(r1["ok"])
        self.assertAlmostEqual(r1["result_si"], 0.003)
        self.assertTrue(r1["crosscheck"]["agree"])

        r2 = solve_formula("series_resistance", {"R1": "1 kOhm", "R2": "2.2 kOhm"}, "R_eq", _fake_retriever)
        self.assertTrue(r2["ok"])
        self.assertAlmostEqual(r2["result_si"], 3200.0)

        r3 = solve_formula("parallel_resistance", {"R1": "6 kOhm", "R2": "3 kOhm"}, "R_eq", _fake_retriever)
        self.assertTrue(r3["ok"])
        self.assertAlmostEqual(r3["result_si"], 2000.0)
        self.assertTrue(r3["crosscheck"]["agree"])

        r4 = solve_formula("voltage_divider", {"V_in": "15 V", "R1": "10 kOhm", "R2": "5 kOhm"}, "V_out", _fake_retriever)
        self.assertTrue(r4["ok"])
        self.assertAlmostEqual(r4["result_si"], 5.0)
        self.assertTrue(r4["crosscheck"]["agree"])

        r5 = solve_formula("series_current", {"V": "12 V", "R1": "1 kOhm", "R2": "2.2 kOhm"}, "I", _fake_retriever)
        self.assertTrue(r5["ok"])
        self.assertAlmostEqual(r5["result_si"], 12.0 / 3200.0)
        self.assertTrue(r5["crosscheck"]["agree"])

        r6 = solve_formula("rc_time_constant", {"R": "4.7 kOhm", "C": "10 uF"}, "tau", _fake_retriever)
        self.assertTrue(r6["ok"])
        self.assertAlmostEqual(r6["result_si"], 0.047)

        r7 = solve_formula("power", {"V": "12 V", "I": "500 mA"}, "P", _fake_retriever)
        self.assertTrue(r7["ok"])
        self.assertAlmostEqual(r7["result_si"], 6.0)

    def test_missing_value_does_not_guess(self) -> None:
        res = solve_formula("voltage_divider", {"V_in": "15 V", "R1": "10 kOhm"}, "V_out", _fake_retriever)
        self.assertFalse(res["ok"])
        self.assertIn("R2", res["missing"])

    def test_non_numerical_question_returns_not_a_calculation(self) -> None:
        def fake_llm(_messages):
            return json.dumps({"formula": None, "known": {}, "solve_for": None})

        res = calculate_from_question("What is the capital of France?", llm_fn=fake_llm, retriever_fn=_fake_retriever)
        self.assertFalse(res["ok"])
        self.assertTrue(res.get("not_a_calculation"))


if __name__ == "__main__":
    unittest.main()
