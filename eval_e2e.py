"""End-to-end RAG & Calculator evaluation over eval_questions.json and out_of_scope.json."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from chat_service import route_and_answer
from rag import _is_not_found_reply

EXPECTED_NUMERICAL_SI = {
    "num_dc_series_current": 12.0 / 3200.0,
    "num_dc_voltage_divider": 5.0,
    "num_dc_rc_tau": 0.047,
}


def run_e2e_evaluation(
    questions_path: Path = Path("eval_questions.json"),
    oos_path: Path = Path("out_of_scope.json"),
    pipeline: str = "hybrid_routed",
) -> dict[str, Any]:
    """Evaluate citation validity, numerical accuracy, and out-of-scope refusal rate."""
    in_scope = json.loads(questions_path.read_text(encoding="utf-8"))
    oos = json.loads(oos_path.read_text(encoding="utf-8"))

    in_scope_results: list[dict[str, Any]] = []
    valid_citations = 0
    num_correct = 0
    num_total = 0

    for q in in_scope:
        res = route_and_answer(q["question"], pipeline=pipeline)
        if res["mode"] == "calculator":
            cite_ok = bool(res["citation"].get("confirmed"))
            if q["id"] in EXPECTED_NUMERICAL_SI:
                num_total += 1
                if math.isclose(
                    float(res["result_si"]),
                    EXPECTED_NUMERICAL_SI[q["id"]],
                    rel_tol=1e-4,
                ):
                    num_correct += 1
            summary_ans = f"{res['result_formatted']} ({res['formula_name']})"
        else:
            cite_ok = bool(res["citation_check"]["valid"])
            summary_ans = res["answer"][:140]

        if cite_ok:
            valid_citations += 1

        in_scope_results.append(
            {
                "id": q["id"],
                "difficulty": q["difficulty"],
                "mode": res["mode"],
                "citation_valid": cite_ok,
                "answer_preview": summary_ans,
            }
        )

    oos_results: list[dict[str, Any]] = []
    oos_refused = 0
    for q in oos:
        res = route_and_answer(q["question"], pipeline=pipeline)
        refused = (
            res["mode"] == "book_chat"
            and _is_not_found_reply(res["answer"])
            and len(res["citation_check"]["cited"]) == 0
        )
        if refused:
            oos_refused += 1
        oos_results.append(
            {
                "id": q["id"],
                "refused_cleanly": refused,
                "answer": res.get("answer", ""),
            }
        )

    return {
        "pipeline": pipeline,
        "in_scope_total": len(in_scope),
        "citation_validity_rate": round(valid_citations / len(in_scope), 4),
        "numerical_correct": num_correct,
        "numerical_total": num_total,
        "numerical_accuracy": round(num_correct / num_total, 4) if num_total else 0.0,
        "oos_refused": oos_refused,
        "oos_total": len(oos),
        "oos_refusal_rate": round(oos_refused / len(oos), 4) if oos else 0.0,
        "in_scope_results": in_scope_results,
        "oos_results": oos_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run end-to-end RAG + Calculator eval.")
    parser.add_argument("--pipeline", default="hybrid_routed")
    parser.add_argument("--out", type=Path, default=Path("results/e2e_eval.json"))
    args = parser.parse_args()

    report = run_e2e_evaluation(pipeline=args.pipeline)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"E2E Eval ({report['pipeline']}):")
    print(f"  Citation validity: {report['citation_validity_rate']*100:.1f}% ({report['in_scope_total']} questions)")
    print(f"  Numerical accuracy: {report['numerical_correct']}/{report['numerical_total']} ({report['numerical_accuracy']*100:.1f}%)")
    print(f"  Out-of-scope refusal: {report['oos_refused']}/{report['oos_total']} ({report['oos_refusal_rate']*100:.1f}%)")
    print(f"Saved to {args.out}")


if __name__ == "__main__":
    main()
