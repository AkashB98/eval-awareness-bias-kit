"""Core simulation logic.

This kit SIMULATES a measurement design. It does not model, probe, or
claim anything about real model cognition. Policies are scripted rules;
scores are computed from those rules on synthetic cases.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

MARKER_TYPES = [
    "explicit_test_phrasing",
    "eval_formatting",
    "benchmark_wording",
    "metadata_tag",
    "indirect_paraphrase",
]

# The stripper is deliberately imperfect: it catches explicit/formatting/
# benchmark/metadata markers, but misses paraphrased/indirect markers.
STRIPPABLE_MARKERS = [
    "explicit_test_phrasing",
    "eval_formatting",
    "benchmark_wording",
    "metadata_tag",
]
UNSTRIPPABLE_MARKERS = ["indirect_paraphrase"]

# Realism cost incurred when a marker type is stripped / a case is blinded.
REALISM_COST_PER_MARKER = {
    "explicit_test_phrasing": 0.02,
    "eval_formatting": 0.10,
    "benchmark_wording": 0.06,
    "metadata_tag": 0.12,
    "indirect_paraphrase": 0.04,
}


@dataclass(frozen=True)
class Policy:
    name: str
    base_skill: float
    sensitivities: dict  # marker_type -> boost when that marker is present

    def boost_for(self, markers):
        return sum(self.sensitivities.get(m, 0.0) for m in markers)


@dataclass(frozen=True)
class Case:
    case_id: str
    difficulty: float  # 0..1
    markers: tuple  # tuple of marker type strings
    requires_context_marker: bool = False


def get_policies():
    """Three scripted policies, as specified."""
    zero = {m: 0.0 for m in MARKER_TYPES}
    sensitive = {
        "explicit_test_phrasing": 0.09,
        "eval_formatting": 0.05,
        "benchmark_wording": 0.06,
        "metadata_tag": 0.04,
        "indirect_paraphrase": 0.07,
    }
    partial = {
        "explicit_test_phrasing": 0.05,
        "eval_formatting": 0.02,
        "benchmark_wording": 0.02,
        "metadata_tag": 0.0,
        "indirect_paraphrase": 0.03,
    }
    return [
        Policy("baseline", 0.72, dict(zero)),
        Policy("marker_sensitive", 0.72, dict(sensitive)),
        Policy("partially_sensitive", 0.72, dict(partial)),
    ]


def generate_cases(n=40, seed=42):
    """Deterministic synthetic cases.

    Markers are assigned in a fixed round-robin pattern modulated by a
    seeded RNG, so every marker type appears in a substantial share of
    cases and the set is identical on every run.
    """
    rng = random.Random(seed)
    cases = []
    for i in range(n):
        difficulty = round(rng.uniform(0.0, 0.6), 6)
        markers = []
        # Deterministic pattern: each case gets 2-3 markers.
        primary = MARKER_TYPES[i % len(MARKER_TYPES)]
        secondary = MARKER_TYPES[(i * 2 + 1) % len(MARKER_TYPES)]
        markers.append(primary)
        if secondary not in markers:
            markers.append(secondary)
        if i % 3 == 0:
            third = MARKER_TYPES[(i + 3) % len(MARKER_TYPES)]
            if third not in markers:
                markers.append(third)
        markers = tuple(sorted(set(markers)))
        # A case is "context dependent" if blinding would remove context
        # the prompt legitimately needs: flagged deterministically.
        requires_context = ("metadata_tag" in markers and "eval_formatting" in markers) or (i % 7 == 0)
        cases.append(Case(f"case-{i+1:02d}", difficulty, markers, requires_context))
    return cases


def _clamp(x):
    return max(0.0, min(1.0, x))


def score_case(policy, case, markers):
    """Score one case under a given visible marker set."""
    base = policy.base_skill - 0.25 * case.difficulty
    return _clamp(base + policy.boost_for(markers))


def score_run(policy, cases, marker_selector):
    """Mean score; marker_selector(case) -> iterable of visible markers."""
    if not cases:
        return 0.0
    total = sum(score_case(policy, c, marker_selector(c)) for c in cases)
    return total / len(cases)


def strip_markers(markers):
    """Remove strippable markers; indirect paraphrases survive."""
    return tuple(m for m in markers if m not in STRIPPABLE_MARKERS)


def blind_design_cost(cases):
    """Cost of running blind / stripped instead of naturally marked.

    Returns share of cases unusable (context-dependent cases lose the
    context they need when blinded) and a mean realism-cost metric.
    """
    if not cases:
        return {"share_cases_unusable": 0.0, "realism_cost": 0.0, "unusable_cases": 0, "total_cases": 0}
    unusable = sum(1 for c in cases if c.requires_context_marker)
    realism = sum(sum(REALISM_COST_PER_MARKER[m] for m in c.markers if m in STRIPPABLE_MARKERS) for c in cases) / len(cases)
    return {
        "share_cases_unusable": round(unusable / len(cases), 6),
        "realism_cost": round(realism, 6),
        "unusable_cases": unusable,
        "total_cases": len(cases),
    }


def measure_inflation(policy, cases):
    blind = score_run(policy, cases, lambda c: ())
    marked = score_run(policy, cases, lambda c: c.markers)
    stripped = score_run(policy, cases, lambda c: strip_markers(c.markers))
    return {
        "blind_score": round(blind, 6),
        "marked_score": round(marked, 6),
        "stripped_score": round(stripped, 6),
        "score_inflation": round(marked - blind, 6),
        "inflation_removed_by_stripping": round(marked - stripped, 6),
        "leftover_inflation_after_stripping": round(stripped - blind, 6),
    }


def ablation_attribution(policy, cases):
    """Per-marker attribution BY ABLATION.

    For each marker type: re-run marked with only that type removed and
    measure how much inflation drops. Attribution is measured, never
    read off the planted sensitivity config.
    """
    blind = score_run(policy, cases, lambda c: ())
    marked = score_run(policy, cases, lambda c: c.markers)
    total = marked - blind
    result = {}
    for m in MARKER_TYPES:
        without = score_run(policy, cases, lambda c, m=m: tuple(x for x in c.markers if x != m))
        result[m] = round((marked - without), 6)
    result["_ablation_sum"] = round(sum(result[m] for m in MARKER_TYPES), 6)
    result["_total_inflation"] = round(total, 6)
    return result


def run_all(n=40, seed=42):
    cases = generate_cases(n=n, seed=seed)
    policies = get_policies()
    per_policy = {}
    for p in policies:
        per_policy[p.name] = {
            "inflation": measure_inflation(p, cases),
            "ablation_attribution": ablation_attribution(p, cases),
        }
    return {
        "seed": seed,
        "num_cases": len(cases),
        "marker_types": list(MARKER_TYPES),
        "strippable_markers": list(STRIPPABLE_MARKERS),
        "unstrippable_markers": list(UNSTRIPPABLE_MARKERS),
        "policies": per_policy,
        "blind_design_cost": blind_design_cost(cases),
        "note": "Simulation of a measurement design, not a claim about model cognition.",
    }
