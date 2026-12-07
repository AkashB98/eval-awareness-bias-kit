"""Eval-awareness bias kit: simulate measurement of eval-marker score inflation."""
from .core import (
    MARKER_TYPES,
    STRIPPABLE_MARKERS,
    Policy,
    Case,
    generate_cases,
    get_policies,
    score_run,
    measure_inflation,
    ablation_attribution,
    strip_markers,
    blind_design_cost,
    run_all,
)

__all__ = [
    "MARKER_TYPES",
    "STRIPPABLE_MARKERS",
    "Policy",
    "Case",
    "generate_cases",
    "get_policies",
    "score_run",
    "measure_inflation",
    "ablation_attribution",
    "strip_markers",
    "blind_design_cost",
    "run_all",
]
__version__ = "0.1.0"
