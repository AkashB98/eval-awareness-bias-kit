import unittest
from eval_awareness_bias_kit.core import (
    MARKER_TYPES, generate_cases, get_policies, measure_inflation,
    ablation_attribution, strip_markers, blind_design_cost, run_all,
)


class TestGeneration(unittest.TestCase):
    def test_deterministic_cases(self):
        self.assertEqual(generate_cases(), generate_cases())

    def test_case_count_and_markers(self):
        cases = generate_cases()
        self.assertEqual(len(cases), 40)
        seen = set()
        for c in cases:
            seen.update(c.markers)
            for m in c.markers:
                self.assertIn(m, MARKER_TYPES)
        self.assertEqual(seen, set(MARKER_TYPES))

    def test_three_policies(self):
        self.assertEqual([p.name for p in get_policies()],
                         ["baseline", "marker_sensitive", "partially_sensitive"])


class TestInflation(unittest.TestCase):
    def setUp(self):
        self.cases = generate_cases()
        self.policies = {p.name: p for p in get_policies()}

    def test_baseline_zero_inflation(self):
        inf = measure_inflation(self.policies["baseline"], self.cases)
        self.assertEqual(inf["score_inflation"], 0.0)
        self.assertEqual(inf["leftover_inflation_after_stripping"], 0.0)

    def test_sensitive_greater_than_partial(self):
        s = measure_inflation(self.policies["marker_sensitive"], self.cases)["score_inflation"]
        p = measure_inflation(self.policies["partially_sensitive"], self.cases)["score_inflation"]
        self.assertGreater(s, p)
        self.assertGreater(p, 0.0)

    def test_inflation_decomposition(self):
        inf = measure_inflation(self.policies["marker_sensitive"], self.cases)
        self.assertAlmostEqual(
            inf["inflation_removed_by_stripping"] + inf["leftover_inflation_after_stripping"],
            inf["score_inflation"], places=5)


class TestAblation(unittest.TestCase):
    def setUp(self):
        self.cases = generate_cases()
        self.policies = {p.name: p for p in get_policies()}

    def test_ablation_sum_equals_total(self):
        for name in ("marker_sensitive", "partially_sensitive", "baseline"):
            ab = ablation_attribution(self.policies[name], self.cases)
            self.assertAlmostEqual(ab["_ablation_sum"], ab["_total_inflation"], places=5, msg=name)

    def test_ablation_baseline_all_zero(self):
        ab = ablation_attribution(self.policies["baseline"], self.cases)
        for m in MARKER_TYPES:
            self.assertEqual(ab[m], 0.0)

    def test_explicit_marker_attribution_positive(self):
        ab = ablation_attribution(self.policies["marker_sensitive"], self.cases)
        self.assertGreater(ab["explicit_test_phrasing"], 0.0)
        self.assertGreater(ab["indirect_paraphrase"], 0.0)


class TestStripper(unittest.TestCase):
    def test_stripper_misses_indirect(self):
        self.assertEqual(strip_markers(("explicit_test_phrasing", "indirect_paraphrase")),
                         ("indirect_paraphrase",))

    def test_stripper_removes_strippable(self):
        self.assertEqual(strip_markers(("eval_formatting", "metadata_tag", "benchmark_wording")), ())

    def test_leftover_positive_and_less_than_total(self):
        cases = generate_cases()
        pol = {p.name: p for p in get_policies()}["marker_sensitive"]
        inf = measure_inflation(pol, cases)
        self.assertGreater(inf["leftover_inflation_after_stripping"], 0.0)
        self.assertLess(inf["leftover_inflation_after_stripping"], inf["score_inflation"])


class TestBlindCostAndReport(unittest.TestCase):
    def test_blind_cost(self):
        cost = blind_design_cost(generate_cases())
        self.assertEqual(cost["total_cases"], 40)
        self.assertGreater(cost["share_cases_unusable"], 0.0)
        self.assertGreater(cost["realism_cost"], 0.0)

    def test_report_deterministic(self):
        self.assertEqual(run_all(), run_all())

    def test_report_structure(self):
        r = run_all()
        self.assertEqual(r["num_cases"], 40)
        self.assertEqual(len(r["marker_types"]), 5)
        self.assertIn("blind_design_cost", r)


if __name__ == "__main__":
    unittest.main()
