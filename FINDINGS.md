# Findings

Stage 12, 1 Dec 2026. The study object is "Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation" by Fisch, Maynez, Hofer, Dhingra, Globerson and Cohen (NeurIPS 2024; arXiv 2406.04291v2). Every extension result below comes from the run sealed by `results/freeze.json` (sha256 `8630da626dfdeb259213fb77bcca46347c96c3f7a61178c7400257de8cbc7dbe`).

Evidence labels. The extension results are actual local execution, checked by separately implemented local validation (`results/extension-validation.json`) and by a clean rerun (`results/rerun.json`). The validating agent worked in separate context and imported no study code, but it had read the headline numbers before writing its checks, so this is not independent replication. The rerun used the same machine and lockfile. The width reproduction under "Reproduction of the published widths" ran before the seal and is actual local execution only.

Terms. StratPPI here is the stratified PPI interval in the form that reproduces the paper's Figure 2 (variance divisor n_k, at least 1 label per stratum, lambda_k not clipped), with K = 10 equal-mass strata on the autorater score and proportional allocation unless a section says otherwise. PPI++ is `ppi_py` 0.2.3's `ppi_mean_ci` with its defaults; it is the control. A trial draws n human labels and 3,000 - n autorater scores with replacement from one system's 1,000 labeled answers, whose mean human label is the target. Every system has 3,000 trials for each interval, n and K. The width calibration ratio of an interval is its mean width divided by 2 x 1.96 x the RMSE of its estimates over the same trials; it is near 1 when the stated width matches the real spread of the estimates.

## Primary result

The sealed primary endpoint is D-bar, the mean over the 18 cohort systems of PPI++'s calibration ratio minus StratPPI's at n = 50. The cohort rule, fixed before the run, takes every AttributedQA system with exactly 1,000 human labels except RTR-10.

- D-bar is 0.2136 over 18 of 18 systems, with a 95 percent t interval of 0.2042 to 0.2229 (17 degrees of freedom). The target was a mean of at least 0.05 with a lower limit of at least 0.03, so the classification is "above target".
- The control: PPI++'s ratio averages 0.957 and StratPPI's 0.744. The gap lies between 0.171 (RTR-2) and 0.239 (Post-5) on every system.
- In widths and error: at n = 50 StratPPI's interval averages 0.1439 wide and PPI++'s 0.1851, so StratPPI is 22.3 percent narrower (the mean of per-system reductions). The RMSE of the two estimates is 0.0493 for both (0.04935 and 0.04933). The classical interval averages 0.2693 wide with an RMSE of 0.0692.
- Sensitivity: the family cluster bootstrap gives 0.2043 to 0.2217 (7 families, 10,000 resamples), the leave-one-family-out means run from 0.2092 to 0.2165, and the Monte Carlo-only interval is 0.2062 to 0.2209. All three agree with the classification.
- Convention: the analysis read the protocol's 1.96 as the normal quantile 1.959964. Taken as the exact number 1.96, it lowers every ratio by 1.84e-5 relative and gives D-bar = 0.2135. Both values round to 0.214, and no classification, condition or decision changes (`results/extension-validation.json`, `recomputed.primary_endpoint_by_reading`).

The design behind these numbers differs from the paper's in the three ways listed under "Methods and limits: coverage under this study's setup".

## The gap at every n

| n | 50 | 75 | 100 | 150 | 200 | 300 | 500 |
|---|---:|---:|---:|---:|---:|---:|---:|
| D-bar | 0.214 | 0.149 | 0.118 | 0.078 | 0.060 | 0.042 | 0.019 |
| 95 percent t interval | 0.204 to 0.223 | 0.143 to 0.156 | 0.108 to 0.128 | 0.069 to 0.087 | 0.053 to 0.066 | 0.035 to 0.049 | 0.012 to 0.027 |
| PPI++ ratio | 0.957 | 0.971 | 0.986 | 0.983 | 0.989 | 0.994 | 0.994 |
| StratPPI ratio | 0.744 | 0.822 | 0.868 | 0.905 | 0.929 | 0.952 | 0.975 |
| StratPPI width against PPI++'s, percent narrower | 22.3 | 16.8 | 14.2 | 12.2 | 11.5 | 11.5 | 13.1 |
| StratPPI RMSE against PPI++'s, percent lower | -0.1 | 1.7 | 2.6 | 4.6 | 5.8 | 7.6 | 11.4 |
| Classification | above target | above target | above target | above target | above target | inconclusive | tie |

At n = 300 the gap, 0.042, is below the 0.05 target and its 90 percent interval (0.036 to 0.048) is outside the 0.03 margin, so the result there is inconclusive. At n = 500 the 90 percent interval is 0.013 to 0.025, inside the margin, which makes it a tie. There StratPPI's interval is 13.1 percent narrower than PPI++'s and its RMSE is 11.4 percent lower, so by 50 labels per stratum most of the width gain is precision.

## Answer to the question

The answer table in PROTOCOL.md, fixed before the run, gives "variance artifact". The primary endpoint is above target and all four conditions hold on the cohort means at n = 50:

- (a) StratPPI's calibration ratio is 0.744, against a limit of 0.90.
- (b) Its coverage of the target is 84.4 percent, against a limit of 93 percent.
- (c) The gap at n = 500 is 0.019, inside the 0.03 limit.
- (d) Its true-variance coverage is 95.1 percent, where at least 94 percent was required. This is the share of trials whose estimate lies within 1.96 standard deviations of the target, using the spread of the estimates themselves, so the estimates are centred and the shortfall is in the stated width.

The other two answers do not fit. "Real precision" needs a tie at n = 50 and coverage of at least 93.5 percent, and "centering problem" needs a true-variance coverage below 94 percent.

## Methods and limits: coverage under this study's setup

RTR-10 is the AttributedQA system in the paper's own Figure 2. The numbers below measure the published-form interval under this study's design. They are not a test of the paper's theorems, which concern the limit of large n, and each should be read with the three setup differences listed after them.

Coverage at n = 50:

- Cohort, 18 systems: StratPPI covers 84.4 percent (83.0 to 85.2 by system), PPI++ 93.5 percent (91.6 to 94.7) and the classical interval 94.3 percent.
- RTR-10, run again under the seal with new draws: StratPPI covers 85.1 percent with a ratio of 0.747, and PPI++ 93.0 percent with a ratio of 0.948. The gap is 0.201 (Monte Carlo s.e. 0.016). The development check before the seal gave 85.9 percent and 0.755 at 2,000 trials, within one combined Monte Carlo standard error of these values.
- Under heuristic allocation StratPPI covers 81.5 percent on the cohort, with a ratio of 0.672, and 82.9 percent on RTR-10.
- StratPPI's cohort coverage rises with n: 84.4, 88.5, 90.7, 92.1, 92.9, 93.7 and 94.3 percent at n = 50, 75, 100, 150, 200, 300 and 500. PPI++ covers 93.5 to 94.7 percent across the same n.

The setup differs from the paper's in three ways.

1. Sampling. This study draws labels and scores with replacement from each system's 1,000 labeled answers, so the target is known and coverage can be scored. That matches the i.i.d. sampling model of the paper's Theorem 2. The paper draws labels without replacement from a pool of 3,000 rows, 2,000 of which carry no human label, so its target is unknown, and its real-data figures report widths only. Under the paper's design this study reproduced widths only.
2. Choices the paper does not state: the variance divisor, the minimum labels per stratum and whether lambda_k is clipped to [0, 1]. This study took the combination that reproduces Figure 2 (60 of 60 width reductions within 3.0 points). The clipped form P, which treats lambda_k the way `ppi_py` treats PPI++'s, covers 89.6 percent at n = 50 on the cohort, with a ratio of 0.857 and an RMSE of 0.0471, and misses the published widths (46 of 60 within 3.0 points). On the same draws, 3,356 trials are covered by P alone and 554 by the published form alone, summed over the 18 systems.
3. Sample size. The paper states in its Limitations paragraph that its coverage guarantees are asymptotic. At n = 50 with K = 10, proportional allocation gives every stratum 5 labels, and on average 5.45 of the 10 strata drew labels that all agree (5.62 under heuristic allocation). For such a stratum the fitted lambda_k is 0 and its plug-in variance is exactly zero. The heuristic gives strata between 1 and 19 labels at n = 50 across the 19 systems.

At n = 500, with 50 labels per stratum, StratPPI covers 94.3 percent and PPI++ 94.6 percent, and StratPPI is both narrower and more accurate than PPI++, as the paper's Proposition 1 leads one to expect for large n.

## Remedies

The protocol's rule at n = 50, proportional allocation: a remedy "restores coverage" if its cohort-mean coverage is at least 93.5 percent, "keeps the precision" if it keeps at least two thirds of StratPPI's RMSE gain over the classical interval, and is "deployable" if both hold.

| Remedy | Coverage, percent (95 percent t interval) | RMSE gain kept | Width gain kept | Width over PPI++'s | Deployable |
|---|---|---:|---:|---:|---|
| K cap, K = 5 (the primary remedy) | 89.5 (89.2 to 89.8) | 1.046 | 0.850 | 0.879 | no |
| Welch, K = 10 | 91.4 (91.0 to 91.8) | 1 by construction | 0.757 | 0.943 | no |
| Floor, K = 10 | 97.7 (97.3 to 98.1) | 1 by construction | 0.338 | 1.233 | yes |

- The K cap does not restore coverage at n = 50, or at n = 75 with K = 7 (90.4 percent), although it keeps all of the RMSE gain (104.6 percent at n = 50, bootstrap interval 102.8 to 106.7).
- The Welch remedy, with divisors n_k - 1 and N_k - 1 and a Welch-Satterthwaite t quantile, covers 91.4 percent at n = 50 and 92.2 percent at n = 75. Under heuristic allocation it is undefined at both n on all 18 systems, because every system has a stratum with a single label there.
- The floor remedy raises a stratum's rectifier variance to p(1 - p) at p = (s + 1)/(n_k + 2), with s the stratum's count of positive labels, whenever the plug-in value is smaller. It is the only deployable remedy under the rule, because it keeps the published estimate and with it the whole RMSE gain. It covers 97.7 percent, keeps 33.8 percent of the width gain over classical and averages 1.233 times PPI++'s width. At n = 75 it covers 97.5 percent at 1.166 times PPI++'s width. Under heuristic allocation it covers 99.7 percent at n = 50 with 1.99 times PPI++'s width, which is wider than the classical interval.
- No tested remedy, under either allocation, reaches 93.5 percent coverage at n = 50 while staying narrower than PPI++.

## Secondary predictions

The Holm family: two-sided one-sample t-tests over the 18 per-system differences, adjusted together at a familywise 0.05. All five predictions written before the run are supported.

| Id | Difference | Mean (95 percent t interval) | Holm-adjusted p |
|---|---|---|---:|
| H1 | ratio, heuristic minus proportional, n = 50 | -0.072 (-0.101 to -0.044) | 4.9e-5 |
| H2 | ratio, K = 2 minus K = 20, n = 100 | 0.209 (0.202 to 0.216) | 4.7e-21 |
| H3 | coverage, K cap minus published, n = 50 | 0.051 (0.047 to 0.055) | 3.8e-15 |
| H4 | coverage, Welch minus published, n = 50 | 0.070 (0.067 to 0.073) | 8.0e-19 |
| H5 | coverage, floor minus published, n = 50 | 0.133 (0.128 to 0.139) | 7.0e-20 |

For H4 and H5 no system falls below the floor of 50 discordant trials. Summed over the 18 systems, the Welch interval covers in 3,794 trials where the published one misses and the reverse never happens; for the floor the counts are 7,209 and 0.

Descriptive results, untested:

- K sweep at n = 100: StratPPI's mean ratio is 0.963, 0.936, 0.868 and 0.754 for K = 2, 5, 10 and 20, and it falls at every step on 16 of 18 systems.
- The heuristic's coverage shortfall at n = 50 is largest on the two systems whose attribution passages the autorater chose, which rank first and second of 18: Post+auto_ais_reranking covers 67.6 percent and RTR+auto_ais_reranking 72.0 percent.
- The paper's measure, width reduction against the classical interval, is 46.5 percent for StratPPI and 31.2 percent for PPI++ at n = 50 on the cohort under this study's design, while both cut the RMSE against classical by 28.7 percent. These cohort values are not comparable with Figure 2's RTR-10 values, which come from the paper's pool design.

## Reproduction of the published widths

Actual local execution before the seal, RTR-10 only, under the paper's design: labels drawn without replacement from a pool of 3,000 rows, 1,000 trials per n, 20 values of n from 50 to 525 (BASELINE_FIDELITY.md).

- An independent reimplementation of StratPPI in the published form reproduces all 60 width reductions read from Figure 2 within the 3.0-point tolerance set before the run. The largest deviation is 1.4 points (proportional, n = 125). Classical widths match the figure within 0.37 percent at all 20 values of n, and the published order of the methods holds at every n.
- At n = 50 the reductions are 23.8, 40.3 and 46.7 percent for PPI++, proportional StratPPI and heuristic StratPPI, against 23.4, 39.5 and 46.2 read from the figure.
- The other four forms miss the tolerance: P with lambda_k clipped (46 of 60), P with the full pool of 3,610 rows (47 of 60), P with at least 2 labels per stratum (46 of 60), and P with divisor n_k - 1 (33 of 60, with misses of 13.6 and 16.3 points at n = 50).

## What failed

- The clipped form P, the reading that matches `ppi_py`'s PPI++, missed the published widths: 46 of 60 within 3.0 points, with the largest misses 5.5 points at n = 50 (proportional) and 6.5 points at n = 75 (heuristic). The published form was found among the variants declared before the run.
- The development check's precision condition failed at 2,000 trials (gap s.e. 0.0185 against a maximum of 0.0167), so the sealed run used 3,000 trials.
- The primary remedy, the K cap, did not restore coverage (89.5 percent at n = 50 and 90.4 at n = 75, against 93.5). Neither did the Welch remedy (91.4 and 92.2). The one deployable remedy, the floor, is wider than PPI++ at both n.
- The arithmetic in GAP.md expected StratPPI on RTR-10 at n = 50 to cover about 89 percent (proportional) and 85 percent (heuristic). The run gave 85.1 and 82.9 percent. GAP.md stated that its arithmetic ignored the spread of the estimated standard error, which lowers coverage further.
- Tooling: `ppi_py`'s own `tests/test_mean.py` gave 5 passed and 3 failed in this environment, none on the one-dimensional mean path used here (FEASIBILITY.md). The validator's first development attempt found the two readings of the protocol described under "Primary result" and a slip in its own comparison code (`results/validation/dev/README.md`).

## Precision floor

Applied as PROTOCOL.md fixes it. Below its floor a result is inconclusive.

- Primary endpoint: 18 of 18 systems are valid, where the floor is 15. The per-system Monte Carlo s.e. of the gap is 0.0152 to 0.0163 and the s.e. of D-bar is 0.0044. D-bar is far above the planned minimum detectable effect of 0.055 to 0.0875 at 80 percent power, so the result clears the floor.
- Gap by n: inconclusive at n = 300, a tie by the equivalence test at n = 500, above target at every other n.
- RTR-10 is one system and is reported apart, never in a cohort statistic. Its gap of 0.201 carries a Monte Carlo s.e. of 0.016.

Paired comparisons need 50 discordant trials per system, and a cohort comparison is inconclusive when more than 6 of the 18 systems fall short. H4 and H5 have 0 of 18 below the floor. These descriptive pairs are inconclusive:

| Pair, proportional unless stated | n | K | Systems below the floor |
|---|---:|---:|---:|
| Welch against published | 150, 200, 300, 500 | 10 | 15, 18, 18, 18 of 18 |
| Welch against published | 100 | 2 and 5 | 18 of 18 at each |
| Clipped against published | 500 | 10 | 15 of 18 |
| Clipped against published | 100 | 2 | 11 of 18 |
| Floor against published | 500 | 10 | 8 of 18 |
| Heuristic Welch against heuristic published | 200, 300, 500 | 10 | 9, 17, 18 of 18 |

Every other pair has at most 5 systems below the floor. The heuristic Welch interval exists on only 2 and 9 systems at n = 100 and 150 with K = 10, and on 9 and 6 systems at n = 50 with K = 5 and n = 75 with K = 7, so those comparisons are descriptive only.

## Limits

- One benchmark and one autorater: AttributedQA with its AutoAIS score (`nli_score`), 18 cohort systems plus RTR-10, n from 50 to 500 and K from 2 to 20. Nothing here bears on Seahorse, Galaxy, Chatbot Arena or another autorater.
- The 18 systems answer the same 1,000 questions and share retrievers and readers, so they are not independent draws of QA systems. The t interval treats them as independent; the family bootstrap and the leave-one-family-out means agree with it.
- The population of each system is its 1,000 labeled answers, and the unlabeled scores are resampled from those same answers, not from the 2,610 unlabeled rows in the release.
- The calibration ratio and the true-variance coverage use the spread of estimates across trials, which no user has. They are diagnostics, not methods.
- The published form was inferred from Figure 2. The paper released no code, so the authors' implementation may differ in ways the widths do not show.
- The cohort was not computed before the seal, but it was not unseen: per-system label counts, attribution rates and published per-system results (Liu et al. 2026; Bohnet et al. 2022) were read earlier (`results/exposure-ledger.md`).
- In 45 trials (proportional allocation, n = 50 with K = 5 or 10, or n = 75 with K = 10) every stratum's labels agree, so the published interval has width 0, and the run stores a Welch width of 0 there.
- The validator re-simulated n = 50 only (19 systems, 2,000 trials, its own seeds). At the other n it recomputed every metric from the run's stored trials but did not regenerate them; the individual draws are not stored.

## Evidence

| File | sha256 | Holds |
|---|---|---|
| `results/extension/analysis-001/cohort.json` | `0a7163967fbf825cc3ebc0cc507aa6202c0db2b2eb5577c146b66d262189f72d` | primary endpoint, conditions, answer, remedies, Holm family, descriptive tables |
| `results/extension/analysis-001/per_system.json` | `ad9ee3e133a7e5dcd45cd1b018087f62ba13ef84252406836f9c89c24ef3bdfb` | every metric by system, interval, K and n |
| `results/extension/run-001/config.json` | `fc0326d6d89643cd4a011bb1b514edd43ef7ef0f833fd7746435464dbfbeec06` | seal record, versions, targets, strata and allocations |
| `results/extension-validation.json` | `d444f80002cd1ac19dbfb0cf36d0ed82e0cad4606e6fac87554092d886fc4608` | 170 checks, 21 of 21 corruptions rejected, recomputed values |
| `results/rerun.json` | `895678a78b306e18bd6e4605474ee0edced0404702e15b5340988df0be2624cb` | clean rerun: 34 comparisons, matched |
| `results/baseline/run-001/comparison.json` | `f32fc05aa7147b1ad077db5f729d3b2e7f0f0ab979c7ca432936a7ff71da8820` | width reproduction against Figure 2 |
| `PROTOCOL.md` | `9da0baae4e14d97f30d53b4a9ed71d3e32464bc7492bc3a92c06be8291ce728f` | the sealed protocol |

CLAIMS.md and `claims.json` hold every sentence and number meant for the site and the email. `python3 tools/check_claims.py` recomputes each displayed number from these files and exits 0 only if all of them match.

## Unrun

- A rerun on a second machine, under the tolerance PROTOCOL.md sets for another machine or platform (estimates and half-widths within 1e-12, metrics within 1e-9, identical decisions). No comparator for that tolerance is written: `validate/compare_rerun.py` applies the same-machine rule and reads the stage 11 paths. The commands run from the package root on the second machine, with uv and CPython 3.13 available and `ratings.zip` (sha256 `ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4`) at `../../cache/attributed-qa/ratings.zip`. On macOS, prefix the last three with the network-denying wrapper given under Unrun in PROTOCOL.md.

  ```
  uv sync --frozen --no-build --no-cache --project environment
  environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/machine2/receipts/extract-001.json.gz --input ../../cache/attributed-qa/ratings.zip --output data/cohort-machine2 -- environment/.venv/bin/python scripts/extract_cohort.py --zip ../../cache/attributed-qa/ratings.zip --out-dir data/cohort-machine2
  environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/machine2/receipts/run-001.json.gz --input PROTOCOL.md --input results/freeze.json --input data/cohort-machine2/manifest.json --input data/dev/rtr10.csv --output results/machine2/run-001 -- environment/.venv/bin/python scripts/run_extension.py --out results/machine2/run-001 --cohort-dir data/cohort-machine2
  environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/machine2/receipts/analysis-001.json.gz --input results/machine2/run-001/config.json --input results/machine2/run-001/srs_trials.csv.gz --input results/machine2/run-001/strat_trials.csv.gz --output results/machine2/analysis-001 -- environment/.venv/bin/python scripts/analyse_extension.py --run results/machine2/run-001 --out results/machine2/analysis-001
  ```

- A variant that draws labels without replacement from each system's 1,000 labeled answers and uses the rest of them as the unlabeled pool, which keeps the target known while following the paper's kind of sampling. It would test the objection in SUBSTANCE.md. It is proposed; no code is written, so there is no command yet.
- Coverage under the paper's own pool design cannot be computed, because the target there is unknown.
- Not attempted, by the protocol's scope: the Seahorse, Galaxy and Chatbot Arena panels (their scores are unreleased or unlicensed, GAP.md) and the four AttributedQA systems with 301 to 709 labels.
- Later stages, not run yet: the website and its application, local QA, the audit and the outreach draft.
