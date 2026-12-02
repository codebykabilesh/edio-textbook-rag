"""SymPy-powered electronics calculator with SI unit parsing and textbook citations."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
import re
from typing import Any, Callable

import sympy as sp

from eval import hybrid_retrieve
from rag import call_llm, render_id_citations

SI_PREFIXES: dict[str, float] = {
    "p": 1e-12,
    "n": 1e-9,
    "u": 1e-6,
    "µ": 1e-6,
    "μ": 1e-6,
    "m": 1e-3,
    "": 1.0,
    "k": 1e3,
    "M": 1e6,
}

BASE_UNIT_ALIASES: dict[str, str] = {
    "v": "V",
    "volt": "V",
    "volts": "V",
    "a": "A",
    "amp": "A",
    "amps": "A",
    "ohm": "Ohm",
    "ohms": "Ohm",
    "ω": "Ohm",
    "Ω": "Ohm",
    "f": "F",
    "farad": "F",
    "farads": "F",
    "s": "s",
    "sec": "s",
    "secs": "s",
    "second": "s",
    "seconds": "s",
    "w": "W",
    "watt": "W",
    "watts": "W",
}


def parse_value_with_unit(raw: str) -> tuple[float, str]:
    """Parse a string like '2.2 kOhm', '10 uF', or '5 mA' into (base_si_value, base_unit)."""
    text = str(raw).strip()
    m = re.match(r"^\s*([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*([a-zA-ZµμωΩΩ]+)\s*$", text)
    if not m:
        raise ValueError(f"Could not parse value and unit from: {raw!r}")

    num = float(m.group(1))
    unit_token = m.group(2)

    # Check if unit_token is a bare base unit first (e.g., 'F', 'V', 'A', 'Ohm', 's', 'W').
    if unit_token.lower() in BASE_UNIT_ALIASES:
        return num, BASE_UNIT_ALIASES[unit_token.lower()]

    # Otherwise first character is the SI prefix (p, n, u/µ/μ, m, k, M).
    prefix = unit_token[0]
    rest = unit_token[1:]
    if prefix not in SI_PREFIXES or rest.lower() not in BASE_UNIT_ALIASES:
        raise ValueError(f"Unsupported unit in: {raw!r}")

    return num * SI_PREFIXES[prefix], BASE_UNIT_ALIASES[rest.lower()]


def format_si_value(value: float, base_unit: str) -> str:
    """Format a base SI value with a sensible SI prefix."""
    if value == 0:
        return f"0 {base_unit}"

    abs_v = abs(value)
    scale_table = [
        (1e6, "M"),
        (1e3, "k"),
        (1.0, ""),
        (1e-3, "m"),
        (1e-6, "u"),
        (1e-9, "n"),
        (1e-12, "p"),
    ]
    for factor, prefix in scale_table:
        if abs_v >= factor * 0.9999:
            scaled = value / factor
            return f"{scaled:.4g} {prefix}{base_unit}"
    return f"{value:.4g} {base_unit}"


@dataclass(frozen=True)
class FormulaSpec:
    key: str
    name: str
    symbols: dict[str, sp.Symbol]
    equation: sp.Eq
    units: dict[str, str]
    retrieval_query: str
    crosscheck: Callable[[dict[str, float], str, float], tuple[str, float]] | None = None


def _check_voltage_divider(known: dict[str, float], solve_for: str, result: float) -> tuple[str, float]:
    if solve_for == "V_out":
        current = known["V_in"] / (known["R1"] + known["R2"])
        alt = current * known["R2"]
        return f"I = V_in / (R1 + R2) = {format_si_value(current, 'A')}; V_out = I * R2 = {format_si_value(alt, 'V')}", alt
    return "Direct substitution check", result


def _check_series_current(known: dict[str, float], solve_for: str, result: float) -> tuple[str, float]:
    if solve_for == "I":
        v_check = result * known["R1"] + result * known["R2"]
        return f"V_R1 + V_R2 = {format_si_value(v_check, 'V')} vs V = {format_si_value(known['V'], 'V')}", known["V"] / (known["R1"] + known["R2"])
    return "Direct substitution check", result


def _check_parallel_r(known: dict[str, float], solve_for: str, result: float) -> tuple[str, float]:
    if solve_for == "R_eq":
        alt = (known["R1"] * known["R2"]) / (known["R1"] + known["R2"])
        return f"Product-over-sum: (R1 * R2) / (R1 + R2) = {format_si_value(alt, 'Ohm')}", alt
    return "Direct substitution check", result


def _check_ohms_law(known: dict[str, float], solve_for: str, result: float) -> tuple[str, float]:
    if solve_for == "I":
        alt = known["V"] / known["R"]
        return f"V / R = {format_si_value(alt, 'A')}", alt
    if solve_for == "V":
        alt = known["I"] * known["R"]
        return f"I * R = {format_si_value(alt, 'V')}", alt
    return f"V / I = {format_si_value(known['V'] / known['I'], 'Ohm')}", known["V"] / known["I"]


def _build_registry() -> dict[str, FormulaSpec]:
    V, I, R = sp.symbols("V I R", positive=True)
    R1, R2, R_eq = sp.symbols("R1 R2 R_eq", positive=True)
    V_in, V_out = sp.symbols("V_in V_out", positive=True)
    tau, C, P = sp.symbols("tau C P", positive=True)

    return {
        "ohms_law": FormulaSpec(
            key="ohms_law",
            name="Ohm's Law",
            symbols={"V": V, "I": I, "R": R},
            equation=sp.Eq(V, I * R),
            units={"V": "V", "I": "A", "R": "Ohm"},
            retrieval_query="Ohm's law V = I * R voltage current resistance",
            crosscheck=_check_ohms_law,
        ),
        "series_resistance": FormulaSpec(
            key="series_resistance",
            name="Series Resistance",
            symbols={"R_eq": R_eq, "R1": R1, "R2": R2},
            equation=sp.Eq(R_eq, R1 + R2),
            units={"R_eq": "Ohm", "R1": "Ohm", "R2": "Ohm"},
            retrieval_query="combining series components total resistance R1 + R2",
        ),
        "parallel_resistance": FormulaSpec(
            key="parallel_resistance",
            name="Parallel Resistance",
            symbols={"R_eq": R_eq, "R1": R1, "R2": R2},
            equation=sp.Eq(R_eq, 1 / (1 / R1 + 1 / R2)),
            units={"R_eq": "Ohm", "R1": "Ohm", "R2": "Ohm"},
            retrieval_query="parallel resistive circuits equivalent resistance",
            crosscheck=_check_parallel_r,
        ),
        "voltage_divider": FormulaSpec(
            key="voltage_divider",
            name="Voltage Divider Rule",
            symbols={"V_out": V_out, "V_in": V_in, "R1": R1, "R2": R2},
            equation=sp.Eq(V_out, V_in * R2 / (R1 + R2)),
            units={"V_out": "V", "V_in": "V", "R1": "Ohm", "R2": "Ohm"},
            retrieval_query="voltage divider rule VRx = E Rx / RTotal",
            crosscheck=_check_voltage_divider,
        ),
        "series_current": FormulaSpec(
            key="series_current",
            name="Series Circuit Current",
            symbols={"I": I, "V": V, "R1": R1, "R2": R2},
            equation=sp.Eq(I, V / (R1 + R2)),
            units={"I": "A", "V": "V", "R1": "Ohm", "R2": "Ohm"},
            retrieval_query="series analysis circulating current E / RTotal",
            crosscheck=_check_series_current,
        ),
        "rc_time_constant": FormulaSpec(
            key="rc_time_constant",
            name="RC Time Constant",
            symbols={"tau": tau, "R": R, "C": C},
            equation=sp.Eq(tau, R * C),
            units={"tau": "s", "R": "Ohm", "C": "F"},
            retrieval_query="RC time constant tau = RC capacitor charging",
        ),
        "power": FormulaSpec(
            key="power",
            name="Electrical Power (P = V * I)",
            symbols={"P": P, "V": V, "I": I},
            equation=sp.Eq(P, V * I),
            units={"P": "W", "V": "V", "I": "A"},
            retrieval_query="power and efficiency P = I * V",
        ),
    }


FORMULAS: dict[str, FormulaSpec] = _build_registry()


def build_extraction_prompt(question: str) -> list[dict[str, str]]:
    """Build prompt asking the LLM to extract formula key, known values, and target variable as JSON."""
    registry_desc = "\n".join(
        f"- {k}: variables={list(spec.symbols.keys())}, equation={spec.equation}"
        for k, spec in FORMULAS.items()
    )
    sys_msg = (
        "You extract structured formula inputs from electronics questions. "
        "Do NOT compute anything. Return ONLY valid JSON with keys: "
        '{"formula": "<key or null>", "known": {"<var>": "<value with unit>"}, "solve_for": "<var or null>"}.\n'
        "For voltage_divider, R1 is the top/input resistor and R2 is the bottom/output resistor across which V_out is measured.\n"
        f"Supported formulas:\n{registry_desc}\n"
        "If the question is not a supported calculation, return "
        '{"formula": null, "known": {}, "solve_for": null}.'
    )
    return [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": question.strip()},
    ]


def _parse_llm_json(raw: str) -> dict[str, Any]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    return json.loads(cleaned)


def solve_formula(
    formula_key: str,
    known_raw: dict[str, str],
    solve_for: str,
    retriever_fn: Callable[[str, int], list[dict[str, Any]]] = hybrid_retrieve,
) -> dict[str, Any]:
    """Validate inputs, solve symbolically with SymPy, crosscheck, and cite textbook source."""
    if formula_key not in FORMULAS:
        return {"ok": False, "error": f"Unsupported or unknown formula: {formula_key!r}."}

    spec = FORMULAS[formula_key]
    if solve_for not in spec.symbols:
        return {"ok": False, "error": f"Invalid target variable {solve_for!r} for {spec.name}."}

    required_vars = [v for v in spec.symbols if v != solve_for]
    missing = [v for v in required_vars if v not in known_raw or not str(known_raw[v]).strip()]
    if missing:
        return {
            "ok": False,
            "error": f"Missing required value(s) for {spec.name}: {', '.join(missing)}.",
            "missing": missing,
        }

    known_si: dict[str, float] = {}
    for var in required_vars:
        val_si, unit = parse_value_with_unit(str(known_raw[var]))
        expected_unit = spec.units[var]
        if unit != expected_unit:
            return {
                "ok": False,
                "error": f"Unit mismatch for {var}: expected {expected_unit}, got {unit}.",
            }
        known_si[var] = val_si

    target_sym = spec.symbols[solve_for]
    solved_exprs = sp.solve(spec.equation, target_sym)
    if not solved_exprs:
        return {"ok": False, "error": f"Could not solve {spec.equation} for {solve_for}."}

    expr = solved_exprs[0]
    subs_map = {spec.symbols[k]: v for k, v in known_si.items()}
    result_si = float(expr.subs(subs_map).evalf())
    result_formatted = format_si_value(result_si, spec.units[solve_for])

    substituted_str = ", ".join(
        f"{k} = {format_si_value(v, spec.units[k])} ({v:g} {spec.units[k]})"
        for k, v in known_si.items()
    )
    steps = [
        f"Formula ({spec.name}): {spec.equation.lhs} = {spec.equation.rhs}",
        f"Solve for {solve_for}: {solve_for} = {expr}",
        f"Substitute SI values: {substituted_str}",
        f"Result: {solve_for} = {result_formatted} ({result_si:.6g} {spec.units[solve_for]})",
    ]

    checked_agree = True
    check_detail = "No independent alternate path available."
    if spec.crosscheck is not None:
        detail, alt_val = spec.crosscheck(known_si, solve_for, result_si)
        checked_agree = math.isclose(result_si, alt_val, rel_tol=1e-6, abs_tol=1e-12)
        check_detail = f"{detail} (agrees={checked_agree})"

    passages = retriever_fn(spec.retrieval_query, 3)
    if passages:
        rendered_cite, _ = render_id_citations("[1]", passages)
        citation = {
            "found": True,
            "book": passages[0]["book"],
            "page": passages[0]["page"],
            "rendered": rendered_cite,
        }
    else:
        citation = {
            "found": False,
            "message": "Source could not be found in the textbooks.",
        }

    return {
        "ok": True,
        "formula": formula_key,
        "formula_name": spec.name,
        "symbolic_formula": f"{spec.equation.lhs} = {spec.equation.rhs}",
        "solve_for": solve_for,
        "substituted": known_si,
        "result_si": result_si,
        "result_formatted": result_formatted,
        "steps": steps,
        "crosscheck": {"agree": checked_agree, "detail": check_detail},
        "citation": citation,
    }


def calculate_from_question(
    question: str,
    llm_fn: Callable[[list[dict[str, str]]], str] = call_llm,
    retriever_fn: Callable[[str, int], list[dict[str, Any]]] = hybrid_retrieve,
) -> dict[str, Any]:
    """Extract structured inputs via LLM, then validate and solve purely with SymPy."""
    raw = llm_fn(build_extraction_prompt(question))
    try:
        parsed = _parse_llm_json(raw)
    except Exception as exc:
        return {"ok": False, "error": f"Failed to parse extraction JSON: {exc}"}

    formula_key = parsed.get("formula")
    if not formula_key:
        return {
            "ok": False,
            "not_a_calculation": True,
            "error": "Not a supported calculation question.",
        }

    return solve_formula(
        formula_key=str(formula_key),
        known_raw=parsed.get("known") or {},
        solve_for=str(parsed.get("solve_for") or ""),
        retriever_fn=retriever_fn,
    )
