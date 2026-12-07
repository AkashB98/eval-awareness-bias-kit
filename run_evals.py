#!/usr/bin/env python3
"""Run evals and write byte-stable eval_report.json (sorted keys, no timestamps)."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from eval_awareness_bias_kit.core import run_all


def main():
    report = run_all()
    out = pathlib.Path(__file__).parent / "eval_report.json"
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    for name, data in report["policies"].items():
        inf = data["inflation"]
        print(f"{name}: inflation={inf['score_inflation']} leftover={inf['leftover_inflation_after_stripping']} removed={inf['inflation_removed_by_stripping']}")
    cost = report["blind_design_cost"]
    print(f"blind_design_cost: share_unusable={cost['share_cases_unusable']} realism_cost={cost['realism_cost']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
