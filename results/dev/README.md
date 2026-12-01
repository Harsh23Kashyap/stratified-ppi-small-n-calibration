# Discriminating-power check (stage 7)

The plan below was written on 1 Dec 2026, before the check ran. The outcome is appended at the end.

## Plan

The check runs on the development system RTR-10 only, under the sampling design that IDEAS.md proposes for the extension. It asks two things before the seal. Does this design reproduce the paper's ordering of interval widths (classical wider than PPI++, PPI++ wider than proportional StratPPI, proportional wider than heuristic StratPPI) at this scale? And does it measure the width calibration ratio precisely enough to tell the 0.05 threshold in IDEAS.md apart from zero?

- Population: RTR-10's 1,000 human-labeled rows. Target: their mean human label, which is known.
- Strata: K = 10 deciles of the population's `nli_score`, with w_k the population shares.
- Each trial draws n labeled rows and 3,000 - n unlabeled scores with replacement from the population. StratPPI draws inside each stratum, with the unlabeled scores split by w_k (largest remainder).
- n in 50, 100, 200 and 500; 2,000 trials for each arm and n; alpha = 0.05. StratPPI is used in the published form that the baseline verdict selects. A K sweep over 2, 5, 10 and 20 strata runs for proportional StratPPI at n = 100.
- Measures for each arm and n: mean width, RMSE against the target, bias, coverage, the calibration ratio (mean width divided by 2 x 1.96 x RMSE) with a bootstrap standard error over trials (500 resamples), and the coverage of a diagnostic interval built from the estimate's spread across trials (true-variance coverage).

Conditions on the design, fixed now:

1. The width ordering above holds at n = 50 and at n = 100, as it does at every n in the paper's Figure 2. If it fails at either, the design does not reproduce the paper's ordering at this scale and must change before the seal.
2. The standard error of the calibration-ratio gap, PPI++ minus proportional StratPPI, at n = 50 is at most 0.0167, so that a gap of 0.05 on one system would lie at least 3 standard errors from zero.

Reported without a pass condition: the calibration ratios, coverages and the K sweep, and the rule in IDEAS.md that moves the primary endpoint to the K sweep if proportional StratPPI's ratio at n = 50 is above 0.95.

The published form is picked by `scripts/select_form.py` from the baseline's `comparison.json`, following the decisions in BASELINE_FIDELITY.md: P if P is within tolerance; otherwise the variant within tolerance whose largest deviation is smallest; otherwise P, with the miss recorded in the Verdict. The pool variant changes only the paper's design, so under this design it uses P's estimator.

The baseline and this check run as one job in the heavy-job queue, one after the other, so the queue is entered once. From the package root:

```
environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/baseline/receipts/run-001.json.gz --input data/dev/rtr10.csv --input results/baseline/published-figure2-attributedqa.json --output results/baseline/run-001 -- environment/.venv/bin/python scripts/run_baseline.py --slice data/dev/rtr10.csv --out results/baseline/run-001
FORM=$(environment/.venv/bin/python scripts/select_form.py results/baseline/run-001/comparison.json)
environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/dev/receipts/run-001.json.gz --input data/dev/rtr10.csv --input results/baseline/run-001/comparison.json --output results/dev/run-001 -- environment/.venv/bin/python scripts/run_dev_check.py --slice data/dev/rtr10.csv --out results/dev/run-001 $FORM
```

## Outcome

Evidence label: actual local execution, on the development system only. Run `results/dev/run-001`, receipt `results/dev/receipts/run-001.json.gz` (return code 0, 22.9 s), log `results/baseline/logs/stage6-7.log`; `summary.json` sha256 `1048d5443b6fe0741b957240c765b90948da34d4097c86b6174c07ffe8840692`. `scripts/select_form.py` chose V-noclip as the published form (P outside tolerance, V-noclip the only passing variant), so StratPPI ran with divisor n_k, at least 1 label per stratum and unclipped lambda_k. The target, RTR-10's mean human label over its 1,000 labeled rows, is 0.655.

Condition 1 holds. Mean widths fall in the paper's order at n = 50, 100, 200 and 500. At n = 50 the reductions against the classical width are 23.4 (PPI++), 39.5 (proportional) and 45.8 (heuristic) percent, against 23.4, 39.5 and 46.2 in the paper's Figure 2 under its own sampling design.

Condition 2 is not met as written. The bootstrap standard error of the calibration-ratio gap at n = 50 is 0.0185, above the 0.0167 limit, so with 2,000 trials a gap of 0.05 on one system would lie 2.7 standard errors from zero. For stage 8 this means at least 2,500 trials per system and n (3,000 would give about 0.015). The primary endpoint averages 18 systems, where this Monte Carlo noise alone contributes about 0.0185 / sqrt(18) = 0.004.

| Arm, n | Mean width | RMSE | Coverage (MC s.e.) | Calibration ratio (bootstrap s.e.) | True-variance coverage |
|---|---:|---:|---:|---:|---:|
| Classical, 50 | 0.2603 | 0.0683 | 0.940 (0.005) | 0.973 (0.016) | 0.944 |
| PPI++, 50 | 0.1994 | 0.0542 | 0.927 (0.006) | 0.939 (0.014) | 0.950 |
| StratPPI prop., 50 | 0.1574 | 0.0532 | 0.859 (0.008) | 0.755 (0.012) | 0.953 |
| StratPPI heur., 50 | 0.1411 | 0.0521 | 0.829 (0.008) | 0.691 (0.012) | 0.948 |
| Classical, 500 | 0.0832 | 0.0212 | 0.950 (0.005) | 1.000 (0.017) | 0.957 |
| PPI++, 500 | 0.0675 | 0.0172 | 0.950 (0.005) | 1.001 (0.015) | 0.950 |
| StratPPI prop., 500 | 0.0611 | 0.0153 | 0.950 (0.005) | 1.021 (0.017) | 0.947 |
| StratPPI heur., 500 | 0.0589 | 0.0155 | 0.944 (0.005) | 0.972 (0.016) | 0.945 |

Each row is 2,000 trials. The gap PPI++ minus proportional StratPPI in calibration ratio is 0.183 (s.e. 0.019) at n = 50, 0.114 (0.021) at n = 100, 0.029 (0.021) at n = 200 and -0.020 (0.023) at n = 500. Proportional StratPPI at n = 100 has calibration ratios 0.961, 0.948, 0.862 and 0.743 with K = 2, 5, 10 and 20 strata. Its ratio at n = 50 is 0.755, below 0.95, so the rule in IDEAS.md leaves the primary endpoint at n = 50 and K = 10.

What this says about the design, for RTR-10 alone and not about the cohort: the measure separates the two explanations on the paper's own panel. At n = 50, StratPPI's mean width is 21 percent below PPI++'s while its RMSE is 1.8 percent below, the calibration-ratio gap is about 10 standard errors from zero, and the true-variance interval covers 94.4 to 95.3 percent in all four arms, so the shortfall comes from the width and not from the centring. At n = 500 the gap is inside the 0.03 tie margin.

RTR-10 is the paper's own panel, so a coverage of 85.9 percent for a nominal 95 percent interval at n = 50 would be reported, if it held after the seal, as a difference in setup under methods and limits. These outcomes were seen before the seal and are listed in `results/exposure-ledger.md`.
