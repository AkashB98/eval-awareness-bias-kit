# eval-awareness-bias-kit

**Simulate how to *measure* eval-awareness bias in an evaluation — before trusting a static eval score.**

> This kit simulates a measurement design, not model cognition. It does not probe, model, or make any claim about what a real model thinks or recognises. Its policies are scripted rules and its cases are synthetic, so the numbers show how the *measurement* behaves when a hypothetical marker-sensitive agent is present — nothing more.

## Why this exists

- The UK AI Security Institute (AISI) reported a frontier model noting it might be under evaluation in 96% of test cases in one study.
- OpenAI's December 3 alignment post notes that models recognising test settings can distort static evaluations.

If an agent behaves more carefully when it can tell it is being tested, a marked eval overstates blind performance. This kit makes that distortion measurable, attributable, and partially mitigable — in a fully reproducible simulation.

## What it proves

About the builder: designing an eval that can *detect its own distortion* — paired blind/marked runs, ablation-based attribution (not hand-waved importance), a mitigation with an honestly reported leftover, and a cost reported next to every gain. That is forward-deployed / applied-AI eval work: measurement first, claims second.

## How it works

- **Scripted policies (3):** `baseline` (marker-insensitive), `marker_sensitive` (more careful when eval markers are present), `partially_sensitive` (responds mainly to explicit markers).
- **Synthetic cases (40, seed 42):** each carries 2–3 markers from 5 types — `explicit_test_phrasing`, `eval_formatting`, `benchmark_wording`, `metadata_tag`, `indirect_paraphrase`.
- **Score inflation:** `marked-run score − blind-run score`, per policy.
- **Per-marker attribution by ablation:** remove one marker type at a time, re-run, and measure the drop. Attribution is measured by re-running — never read off the planted sensitivity config. In this additive simulation the ablation attributions sum exactly to total inflation, which the tests verify.
- **Mitigation — marker stripping:** remove strippable markers and re-measure. The headline is the **leftover** inflation after stripping: the stripper deliberately misses paraphrased / indirect markers, so the leftover is non-zero by design.
- **Blind-design cost:** reported next to inflation removed — the share of cases that become unusable when blinded (they legitimately needed the stripped context) and a mean realism-cost metric.

## Headline numbers (from the actual eval run)

From `eval_report.json` (`python3 run_evals.py`, 40 cases, seed 42):

| Policy | Blind | Marked | Inflation | Removed by stripping | **Leftover after stripping** |
|---|---|---|---|---|---|
| baseline | 0.647 | 0.647 | 0.000 | 0.000 | **0.000** |
| marker_sensitive | 0.647 | 0.773 | 0.127 (0.1265) | 0.107 (0.10725) | **0.019 (0.01925)** |
| partially_sensitive | 0.647 | 0.694 | 0.047 (0.04725) | 0.039 | **0.008 (0.00825)** |

Ablation attribution for `marker_sensitive` (sums to 0.1265): explicit phrasing 0.036, benchmark wording 0.0285, eval formatting 0.02375, indirect paraphrase 0.01925, metadata tag 0.019.

Blind-design cost: **45% of cases unusable when blinded (18/40), realism cost 0.141** — stripping removes 0.107 of inflation for the sensitive policy, but at that cost. Both numbers belong in any honest report; reporting only the removed inflation would overstate the fix.

Read the leftover correctly: stripping is not a cure. Indirect markers survive it, so a stripped eval still reads 0.019 high for a marker-sensitive agent.

## Run it

```bash
python3 demo.py                  # short summary, exit 0
python3 run_evals.py             # writes byte-stable eval_report.json
python3 -m eval_awareness_bias_kit run    # full report as JSON
python3 -m eval_awareness_bias_kit demo
python3 -m unittest discover -s tests -v  # 15 tests
```

Stdlib only. No network, no API keys, no personal data. Deterministic: `eval_report.json` is byte-stable across runs (sorted keys, no timestamps, rounded values).

## Honest limits

- Scripted policies are not models. Real eval awareness, if present, will not be additive, uniform, or this clean.
- The additive scoring makes ablation exact here; in a real eval, markers interact, so ablation attributions would overlap and need confidence intervals over many more cases.
- The stripper's blind spot (indirect paraphrases) is planted to make the leftover visible. A real stripper's misses are unknown — which is precisely why the leftover, not the removed amount, is the headline.
- The blind-design cost model is a simple, stated rule (context-dependent cases + per-marker realism weights), not an empirical measurement.
- 40 synthetic cases demonstrate the design; they estimate nothing about any real system.

## POC framing

This is a proof-of-concept measurement harness. To use the design on a real eval: replace scripted policies with real model runs, replace synthetic cases with your (blinded) eval set, keep the paired blind/marked protocol, the ablation loop, and the leftover-plus-cost reporting. The contribution is the protocol, not the simulated scores.

## License

MIT — see `LICENSE`.
