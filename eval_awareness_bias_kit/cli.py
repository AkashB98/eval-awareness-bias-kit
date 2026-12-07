"""CLI: python -m eval_awareness_bias_kit run|demo"""
from __future__ import annotations

import argparse
import json
import sys

from .core import run_all


def main(argv=None):
    parser = argparse.ArgumentParser(prog="eval-awareness-bias-kit", description="Simulate eval-awareness score inflation measurement.")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("run", help="Run the full simulation and print the report as JSON")
    sub.add_parser("demo", help="Print a short human-readable demo summary")
    args = parser.parse_args(argv)
    report = run_all()
    if args.cmd == "demo":
        print("Eval-awareness bias kit — demo (simulation, not model cognition)")
        for name, data in report["policies"].items():
            inf = data["inflation"]
            print(f"  {name}: blind={inf['blind_score']:.3f} marked={inf['marked_score']:.3f} "
                  f"inflation={inf['score_inflation']:.3f} leftover_after_stripping={inf['leftover_inflation_after_stripping']:.3f}")
        cost = report["blind_design_cost"]
        print(f"  Blind-design cost: share_unusable={cost['share_cases_unusable']:.3f} realism_cost={cost['realism_cost']:.3f}")
        return 0
    # default / run
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
