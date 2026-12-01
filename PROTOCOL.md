# Protocol: width calibration of stratified PPI at few labels per stratum, on AttributedQA

Stage 8, 1 Dec 2026. The study object is Fisch, Maynez, Hofer, Dhingra, Globerson and Cohen, "Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation" (NeurIPS 2024; arXiv 2406.04291v2, sha256 `9fab73121e60b8c2635a123c82189f52c7f3d4b5f282dc457c2939ad84e4955d`). Everything below was fixed before the extension ran.

## Status at registration

- UNRUN. Locally frozen: `results/freeze.json` holds the sha256 of this file and of the 38 other files listed under "Sealed files" in Methods. The sha256 of `results/freeze.json` itself is recorded in CONTINUATION.md and LOCAL_STATUS.json after sealing. A local freeze is not a pre-registration with an outside registry.
- Done before the seal, on the development system RTR-10 only: the width reproduction of Figure 2 (BASELINE_FIDELITY.md, form V-noclip within tolerance, 60 of 60 reductions within 3.0 points) and the discriminating-power check (`results/dev/README.md`, 2,000 trials). Both are actual local execution.
- Not done: the cohort extraction, the extension run, its analysis, the separate validation and the clean rerun. The commands are under Unrun.

## Question

On AttributedQA, how much of StratPPI's width advantage at small n is precision, and how much comes from plug-in variances computed from 1 to 11 labels per stratum? The question is asked on the 18 systems the paper did not use, with RTR-10 (the paper's own panel) reported apart as the development system. A second question: does a design-time cap on the number of strata, or one of two variance corrections, restore coverage, and how much of StratPPI's precision does each keep?

What the study contributes: the coverage and the true precision (RMSE against a known target) of the StratPPI interval in the form that reproduces the paper's Figure 2, at the paper's own small n, on 18 systems; and a test of three remedies taken from survey practice and from the authors' Bayesian PPI paper.

What it is not: a new estimator, a test of the paper's theorems (they concern the limit of large n), or a result about Seahorse, Galaxy, Chatbot Arena, other autoraters, or the paper's own sampling design, under which the target is unknown.

## Hypothesis

Mechanism (IDEAS.md, stage 4). StratPPI's extra width advantage at small n comes from plug-in variances computed from about 1 to 11 labels per stratum, with lambda_k fitted on the same labels, and not from extra precision. A stratum whose few labels all agree contributes zero variance.

The measure that separates the two explanations is the width calibration ratio R of one arm on one system at one n: mean interval width divided by 2 x 1.96 x RMSE over the same trials. R is close to 1 when the stated width matches the estimator's real spread, and a little below 1 even then, because the mean of an estimated standard error falls slightly short of the true one.

Predictions under the mechanism, as stated in IDEAS.md:

1. At n = 50 with K = 10 strata (5 labels per stratum under proportional allocation), PPI++'s ratio exceeds proportional StratPPI's by at least 0.05 on the cohort mean, StratPPI's ratio is at most 0.90, and its nominal 95 percent interval covers at most 93 percent.
2. At n = 500 (50 labels per stratum) the two ratios are within 0.03.
3. Intervals rebuilt around StratPPI's own estimates with the estimator's true spread cover at least 94 percent, so the shortfall lies in the width and not in the centering.

If instead the small-n gain is real precision, the two ratios are within 0.03 at every n and StratPPI covers within 1.5 points of 95 percent at n = 50.

Secondary predictions (IDEAS.md): at n = 100 StratPPI's ratio falls as K rises over 2, 5, 10 and 20; the heuristic allocation is worse calibrated than the proportional one at n = 50; the heuristic's coverage shortfall is largest for the two AutoAIS-reranked systems; StratPPI's RMSE gain over PPI++ at n = 50 is much smaller than its width gain; the remedies close part of the gap.

## Data

- Source: AttributedQA `ratings.zip` (Bohnet et al. 2022, https://github.com/google-research-datasets/Attributed-QA, repository main at `01f114b203ac98e9374471d26dba5e5e07f93409`), 14,472,510 bytes, sha256 `ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4`. It stays in the shared cache (`../../cache/attributed-qa/ratings.zip` from the package root) and is not copied here. License: Apache License 2.0 (repository LICENSE); the README's citation block lists CC BY 4.0.
- Contents: 83,030 rows, 23 systems by 3,610 questions; `nli_score` (the T5-11B AutoAIS entailment score the paper used) on every row; a human label Y or N on 21,189 rows. Nineteen systems have 1,000 labels on the same 1,000 questions; RTR-1, RTR-3, RTR-5 and RTR-7 have 301, 573, 606 and 709.
- Coding: label 1 for Y, 0 for N, unlabeled for any other value; the score is `nli_score` as a number in [0, 1].
- Development slice: `data/dev/rtr10.csv` (RTR-10, 3,610 rows, 1,000 labeled, sha256 `e91b4976f0324c464c0879eb2537c0bb5003de0461798043d09cb9e1965021ce`), written in stage 5 by `scripts/extract_dev_slice.py`. Sealed.
- Cohort slices: written after the seal by `scripts/extract_cohort.py` into `data/cohort/`, one CSV per system in the format of the development slice, with `data/cohort/manifest.json` (input hash, the rule, the label counts of all 23 systems, whether the cohort shares one set of labeled questions, every slice's sha256 and family, and the seal they were written under).
- Inclusion: for each system, every row with a Y or N label, empty answers included. Exclusion: unlabeled rows (this design does not use them), the four partially labeled systems (not analysed at all), and RTR-10 from every cohort statistic.
- Leakage boundaries. Before the seal, nothing was read from the cohort's rows beyond system names, row and label counts, the count of Y labels per system, score coverage, empty answers and which questions carry labels (the exposure ledger lists each item). Tests use synthetic data only. Each interval uses only its own trial's labeled draws, unlabeled scores and stratum weights; the target is used only to score coverage and RMSE. Strata, weights and allocations come from each system's own scores, never from another system or from labels. No setting is tuned on a cohort outcome; any change after seeing one is an amendment and its result is labelled exploratory.

## Evaluation cohort

- Rule, fixed now: every system in `ratings.zip` with exactly 1,000 human labels (Y or N), except RTR-10. The expected members are 18: LLM-as-retriever, Post+auto_ais_reranking, Post-1 to Post-8, RTR+auto_ais_reranking, RTR-2, RTR-4, RTR-6, RTR-8, RTR-9, RTR-11 and RTR-12. The extractor stops if the rule selects any other number, and the runner refuses a manifest with any other number.
- Development slice used before the seal: RTR-10, the paper's panel ("the highest-scoring retrieve-and-read system"; GAP.md gives the identification). The baseline, the discriminating-power check, the choice of published form (V-noclip) and the trial count all used RTR-10 only. RTR-10 is run again under the seal and reported on its own; it never enters a cohort mean.
- Exposure: `results/exposure-ledger.md` (sealed). For cohort systems, agents saw per-system label counts and attribution rates (stage 2), score coverage, empty answers and the shared set of labeled questions (stage 3), published per-system results in Liu et al. 2026 and Bohnet et al. 2022 (stages 3 and 4), and the system names (stage 8). No interval, width, coverage or RMSE was computed for any of them. The cohort is therefore described as "not computed before the seal", never as unseen.
- Families, for the clustering sensitivity, by architecture and retriever (Bohnet et al., Tables 2 and 3 and Section 4.3): RTR with BM25 (RTR-2, RTR-4); RTR with PT_GTR (RTR-6, RTR-8); RTR with GTR (RTR-9, RTR-11, RTR-12); post-hoc with BM25 (Post-1 to Post-4); post-hoc with GTR (Post-5 to Post-8); AutoAIS-reranked (the two systems whose attribution passage the autorater chose); LLM-as-retriever alone. Seven families. `stratppi_aqa.cohort.family` applies this rule to the names.

## Methods

### Design

For each system the population is its 1,000 labeled rows and the target is their mean label. A trial draws n labeled rows and N = 3,000 - n unlabeled scores with replacement from the population. Classical and PPI++ use simple random draws. StratPPI cuts K equal-mass strata at the quantiles of the population's scores (`numpy.quantile`, linear interpolation; a score equal to a cut point goes to the upper stratum), uses the population shares as the weights w_k, and draws n_k labeled rows and N_k unlabeled scores with replacement inside each stratum, where N_k is the largest-remainder rounding of N x w_k with at least 1 per stratum. This is the design of the development check. It matches the i.i.d. sampling model of the paper's theory; the paper's own design (labels drawn without replacement from a fixed pool, target unknown) served only to reproduce widths.

Allocations, as in configuration P of BASELINE_FIDELITY.md: proportional, n x w_k; heuristic, n x w_k sigma_k / sum_j(w_j sigma_j) with sigma_k^2 = mean(f(1 - f)) + var(f) over the stratum's population scores (Appendix B, eq. 63); largest-remainder rounding; at least 1 label per stratum, taken one at a time from the stratum holding the most.

### Arms

On the simple random draws:

- Classical: `ppi_py` 0.2.3 `classical_mean_ci` (divisor n, normal quantile).
- PPI++: `ppi_py` 0.2.3 `ppi_mean_ci` with its defaults (lambda tuned and clipped to [0, 1]). This is the control.

On each stratified draw set, four intervals from the same draws:

- Published StratPPI, form V-noclip of BASELINE_FIDELITY.md: Algorithm 1 with Hessian 1; lambda_k = Cov(Y, f) / ((1 + n_k/N_k) Var(f)), the covariance over the n_k labeled rows (divisor n_k), the score variance over all n_k + N_k scores (divisor n_k + N_k - 1), not clipped, 0 when the score variance is 0; plug-in variance sum_k w_k^2 [lambda_k^2 var(f~_k)/N_k + var(Y_k - lambda_k f_k)/n_k] with divisors N_k and n_k; normal quantile. Code: `estimators.stratppi(..., ddof=0, clip=False)`.
- Clipped StratPPI, form P: the same with lambda_k clipped to [0, 1], kept as a named secondary arm.
- Welch remedy: the published estimate and lambda_k, divisors n_k - 1 and N_k - 1 in the two terms, and a t quantile with Welch-Satterthwaite degrees of freedom V^2 / sum_i(v_i^2 / d_i) over the 2K variance terms v_i with d_i = n_k - 1 or N_k - 1. Defined only when every stratum has at least 2 labels. Code: `remedies.remedy_intervals`.
- Floor remedy: the published estimate and lambda_k; a stratum's rectifier variance var(Y_k - lambda_k f_k) is raised to p(1 - p) at the uniform-prior rate p = (s + 1)/(n_k + 2), s the stratum's count of Y labels, whenever the plug-in value is smaller; normal quantile. Same function.

The K cap is the primary remedy: K = min(10, floor(n/10)) strata, cut before sampling, with the published interval. It gives K = 5 at n = 50 and K = 7 at n = 75, and equals the published K = 10 from n = 100 on. Its draw sets are separate, because the strata differ.

The true-variance interval is a diagnostic computed in the analysis, not a method: an arm's estimate plus or minus 1.96 times the standard deviation of that arm's estimates across trials.

### Grid and fixed parameters

- n in 50, 75, 100, 150, 200, 300 and 500; alpha = 0.05; 3,000 trials per draw set. A smoke run (8 trials) exists for tests; `config.json` records it as mode "smoke" and `cohort.json` as `protocol_run` false.
- Per system, 7 simple random draw sets (one per n) and 21 stratified draw sets: proportional with K = 10 at every n, K = 5 at n = 50, K = 7 at n = 75, and K = 2, 5 and 20 at n = 100; heuristic with K = 10 at every n, K = 5 at n = 50 and K = 7 at n = 75.
- 19 systems (RTR-10 and the 18 cohort systems), so 399,000 simple random trials and 1,197,000 stratified trials.
- A system whose scores leave a stratum empty at some K (many tied scores) loses its draw sets at that K; `config.json` records it under `invalid_K`.

### Scripts and outputs

- `scripts/extract_cohort.py --zip <ratings.zip> --out-dir data/cohort`: checks the seal, the pinned sha256 of the zip, the cohort size and every labeled row's score, then writes the slices and the manifest in exclusive mode into a directory that must not exist. It prints names, families and label counts only.
- `scripts/run_extension.py --out results/extension/run-NNN [--cohort-dir data/cohort]`: checks the seal; checks the manifest (input hash, the seal it was written under, 18 systems without RTR-10, every slice's sha256) and that every system has 1,000 labeled rows; creates the run directory, refusing an existing one; writes `config.json` (mode, seal record, versions, every slice hash, target, strata, weights and allocations), `srs_trials.csv.gz` and `strat_trials.csv.gz` (one row per trial with each arm's estimate and half-width as Python float reprs, which round-trip exactly), and `progress.jsonl`, every file in exclusive mode. Trial t's interval is [est - half, est + half] from the stored values. The run stops on a non-finite interval or if a remedy's estimate differs from the published one.
- `scripts/analyse_extension.py --run results/extension/run-NNN --out results/extension/analysis-NNN`: checks the seal, that the run finished and was made under the same seal, that the slices and targets are unchanged, that every draw set has trials 0 to 2,999, that the Welch column is filled exactly where the allocation allows it, and that no floor interval is narrower than the published one; writes `per_system.json` and `cohort.json` in exclusive mode into a new directory.
- Seal check: when the toolkit is present (`PRT_TOOLKIT`, or `../../toolkit` from the package root) the scripts call `prt.integrity.check_seal`; otherwise `stratppi_aqa.runguard.local_check` makes the same sha256 comparison, and a test checks that the two agree. Each script also refuses a seal that does not cover the files it runs on. `config.json` records which checker ran.
- Receipts: each call runs through `scripts/run_with_receipt.py`, which keeps one gzip receipt (command, return code, time, stdout, stderr, input and output hashes) and never overwrites one.

### Sealed files

`PROTOCOL.md`; `scripts/`: `analyse_extension.py`, `digitize_figure2.py`, `extract_cohort.py`, `extract_dev_slice.py`, `protocol_power.py`, `run_baseline.py`, `run_dev_check.py`, `run_extension.py`, `run_with_receipt.py`, `select_form.py`, `summarise_baseline.py`; `src/stratppi_aqa/`: `__init__.py`, `analysis.py`, `cohort.py`, `data.py`, `designs.py`, `estimators.py`, `remedies.py`, `runguard.py`, `strata.py`; `tests/`: `conftest.py`, `test_analysis.py`, `test_cohort.py`, `test_estimators.py`, `test_extension_runners.py`, `test_figure1_closed_form.py`, `test_remedies.py`, `test_runners_smoke.py`; `pytest.ini`; `environment/pyproject.toml`, `environment/uv.lock`, `environment/.python-version`; `data/dev/rtr10.csv`, `data/dev/rtr10.manifest.json`; `results/exposure-ledger.md`; `results/protocol/power.json`; `results/dev/run-001/summary.json`; `results/baseline/run-001/comparison.json`. Before sealing, the suite gave 72 passed (`environment/.venv/bin/python -m pytest`), all on synthetic data.

## Control

- PPI++ (`ppi_py` 0.2.3 defaults) on simple random draws of the same n from the same population, with the same 3,000 - n unlabeled scores. It has the same label budget, the same autorater scores and the same unlabeled pool size as StratPPI, without strata. It is the method the paper compares against; the paper's PPI++ curve matches this package's `ppi_py` reproduction within 0.7 point at every n (BASELINE_FIDELITY.md); and on RTR-10 at n = 50 it was the better calibrated of the two (ratio 0.939 against 0.755). It is the strongest equally informed interval available here.
- Classical: the reference for every width and RMSE reduction.
- For the remedies, the reference is the published StratPPI interval on the same draws (Welch, floor) or at the same n (K cap).
- Not a control: the true-variance interval, which uses the spread across trials that no user has.

## Primary endpoint

For each cohort system s, D_s = R_s(PPI++, n = 50) - R_s(published StratPPI, proportional, K = 10, n = 50). The primary endpoint is D-bar, the mean of D_s over the 18 cohort systems.

Numerical target: D-bar at least 0.05, with the lower limit of its two-sided 95 percent t interval over systems at least 0.03, the tie margin. On the development system the gap was 0.183 (bootstrap s.e. 0.019, 2,000 trials); that value was seen and is not evidence about the cohort.

Classification of D-bar: "above target" when the target is met; "tie" when its 90 percent t interval lies inside [-0.03, 0.03]; "opposite" when the upper 95 percent limit is at most -0.03; "inconclusive" otherwise, and also when fewer than 15 cohort systems have both arms.

## Analysis plan

### Independent unit

The system: 18 cohort systems, t intervals with 17 degrees of freedom. Trials are Monte Carlo replicates that set each system's precision; trials are never pooled across systems as if they were independent units.

### Clustering

The systems answer the same 1,000 questions and fall into the 7 families above, which share retrievers and readers. The classification uses the system-level t interval. Beside it the report gives: a family cluster bootstrap of D-bar (10,000 resamples of the 7 families with replacement, percentile 95 percent interval); D-bar with each family left out; and a Monte Carlo-only interval, D-bar plus or minus 1.96 x sqrt(sum_s se_s^2)/18, which treats the 18 systems as the whole population. If a sensitivity interval disagrees with the classification, the report says so next to the primary result. Inside a system there is no clustering to handle: each question appears once and rows are resampled independently.

### Minimum detectable effect and sample size

The rule fixes the number of systems at 18. RTR-10's Monte Carlo s.e. of its gap at n = 50 was 0.0185 at 2,000 trials, which scales to 0.0151 at 3,000; the planning assumes the same for every system. The spread of D_s between systems (sigma_b) is unknown before the run. `scripts/protocol_power.py` simulated the decision rule with normal D_s for 18 systems, 20,000 cohorts per point on a 0.0025 grid (planning arithmetic; output `results/protocol/power.json`):

| sigma_b | s.e. of D-bar | MDE at 80 percent power | P(tie) if the gap is 0 | P(above target) if the gap is 0.03 |
|---:|---:|---:|---:|---:|
| 0.02 | 0.0059 | 0.055 | 0.999 | 0.0005 |
| 0.04 | 0.0101 | 0.0625 | 0.778 | 0.018 |
| 0.06 | 0.0146 | 0.075 | 0.270 | 0.024 |
| 0.08 | 0.0192 | 0.0875 | 0.044 | 0.024 |

At sigma_b = 0.04 the MDE is 0.0625 with 2,000, 3,000 or 5,000 trials, while 12 systems would give 0.07 and 30 would give 0.0575. The spread between systems, not the trial count, limits the design, and 3,000 trials meet the development check's per-system condition (s.e. at most 0.0167). A true gap of exactly 0.05 is called above target with probability 0.17 to 0.50 across these spreads, so the design detects gaps of about 0.055 to 0.09 with 80 percent power. A tie can be shown only if the spread is small: at sigma_b = 0.06 a true gap of 0 gives "tie" with probability 0.27.

### Discordant-pair floor

For two intervals on the same draws (Welch, floor or clipped against published, per allocation, K and n), the per-system counts of trials that one covers and the other misses, with an exact McNemar p-value. A system with fewer than 50 discordant trials is inconclusive for that comparison: at 3,000 trials the 1.5-point coverage margin is 45 trials, so fewer than 50 cannot show a difference beyond the margin. A cohort-level paired comparison is inconclusive when more than a third of the systems (more than 6 of 18) are below the floor.

### Equivalence margin for a tie

0.03 on the calibration ratio, and so on D-bar; 1.5 percentage points on coverage. A tie on D-bar is the two one-sided tests at 0.05, that is, a 90 percent t interval inside [-0.03, 0.03].

### Method

Per system, arm, K and n, with target theta and trials t = 1 to 3,000: covered_t when est_t - half_t <= theta <= est_t + half_t; coverage and its s.e. sqrt(c(1 - c)/3,000); mean width (twice the mean half-width); RMSE, bias and the standard deviation of the estimates; R = mean width / (2 x 1.96 x RMSE) with a bootstrap s.e. over trials (1,000 resamples); true-variance coverage, the share with |est_t - theta| at most 1.96 times the standard deviation of the estimates; the mean count of strata whose labels all agree. The per-system s.e. of D_s is the root sum of squares of the two ratios' bootstrap s.e., since the two arms use independent draws.

Cohort statistics are means over the 18 systems with t intervals. The answer to the question combines the primary classification with conditions on cohort-mean point estimates at K = 10 under proportional allocation, checked in this order:

| Answer | Conditions |
|---|---|
| Centering problem | (b) holds and (d) fails: the interval undercovers and the true-variance interval also covers less than 94 percent |
| Variance artifact | primary above target; (a) mean ratio of published StratPPI at n = 50 at most 0.90; (b) its mean coverage at n = 50 at most 0.93; (c) the absolute mean gap at n = 500 at most 0.03; (d) its mean true-variance coverage at n = 50 at least 0.94 |
| Real precision | primary tie; (f) mean coverage of published StratPPI at n = 50 at least 0.935; (g) the absolute mean gap at most 0.03 at every n |
| Inconclusive | anything else, including support for some but not all conditions of an answer |

The gap D-bar and its classification are also reported at every n.

Remedies, at n = 50 and n = 75, for proportional allocation (heuristic results are descriptive): the K cap (K = 5 or 7), the Welch remedy and the floor remedy. For each: cohort-mean coverage with its t interval; "restores coverage" if that mean is at least 0.935; the share of the RMSE gain over classical kept, mean_s(RMSE_classical - RMSE_remedy) / mean_s(RMSE_classical - RMSE_published), with a percentile interval from 10,000 bootstrap resamples of systems; "keeps the precision" if that share is at least two thirds; "deployable" if both hold. Also reported: the share of the width gain kept, computed the same way, and the mean ratio of the remedy's width to PPI++'s. The Welch and floor remedies keep the published estimate, so their RMSE share is 1 by construction and only their coverage and width can differ. If no remedy is deployable at n = 50, the report states that the study found no deployable remedy.

### Seeds

NumPy PCG64 streams from SeedSequence(4291) with spawn keys: (8, crc32 of the system name in UTF-8, scheme, K, n) for the draws, with scheme 1 for proportional, 2 for heuristic, and 0 with K = 0 for the simple random draws; (9, crc32 of the name, arm code, K, n) for each arm's bootstrap, arm codes 0 to 9 in the order classical, PPI++, strat_prop, strat_prop_clip, strat_prop_welch, strat_prop_floor, strat_heur, strat_heur_clip, strat_heur_welch, strat_heur_floor, and K = 0 for the two unstratified arms; (10, 1) for the family bootstrap; (10, 2, arm code, K, n) for the remedy bootstraps; (11,) for the planning simulation. The development check used keys starting with 7, so the sealed run of RTR-10 uses new draws.

### What counts as inconclusive

- The primary endpoint when it is neither above target, tie nor opposite, or when fewer than 15 cohort systems have both arms.
- The answer when no row of the answer table matches in full.
- A Holm-family hypothesis whose adjusted p-value is at least 0.05 or whose mean has the wrong sign, and a paired one also when more than 6 systems are below the discordant-pair floor. These are "not supported at this scale"; no equivalence test is run for them, so they are never read as evidence of no effect.
- A per-system paired comparison with fewer than 50 discordant trials.

## Secondary measures

Holm family (two-sided one-sample t-tests over the 18 per-system differences, adjusted together at a familywise 0.05; a prediction is supported when the adjusted p-value is below 0.05 and the sign matches):

- H1: ratio, heuristic minus proportional, n = 50, K = 10 (predicted negative).
- H2: ratio, K = 2 minus K = 20, proportional, n = 100 (predicted positive).
- H3: coverage, K cap (K = 5) minus published (K = 10), proportional, n = 50 (predicted positive).
- H4: coverage, Welch minus published, proportional, n = 50, K = 10, paired (predicted positive).
- H5: coverage, floor minus published, proportional, n = 50, K = 10, paired (predicted positive).

Descriptive only, with no test: every metric for every arm, K and n, per system and as cohort means; the paper's measure, the percent width reduction against classical, next to the percent RMSE reduction against classical, for PPI++ and both StratPPI arms at every n, and StratPPI's width and RMSE reductions against PPI++; the K sweep at n = 100 and the number of systems whose ratio falls at every step from K = 2 to 20; the heuristic's coverage shortfall at n = 50 by system, with the ranks of the two AutoAIS-reranked systems; the clipped form P and its discordance with the published form; the remedies under heuristic allocation and at n = 75; the mean count of strata whose labels all agree; and RTR-10's own values, beside the cohort and never inside it.

## Costs

- Compute: a synthetic benchmark on this machine took 0.23 ms per simple random trial (two intervals) and 1.2 ms per stratified trial (four intervals), which gives about 81 s per system and 26 minutes for the 19 systems at 3,000 trials, plus file writing. This is an estimate; the run itself is unrun. The analysis is estimated at about 2 minutes. The run goes through the one-heavy-job queue (`prt heavy`), stays under the plan's 4-hour cap, and the receipt wrapper stops any call at 4 hours.
- Disk: about 80 MB of gzip trials per run, scaled from the 8-trial smoke run; the rerun adds the same.
- Labels and information: no new human labels. At each n every arm uses the same n labels and 3,000 - n unlabeled scores. No paid service, no model inference and no network.

## Rerun tolerance

The clean rerun (stage 11) builds a fresh virtual environment from `environment/uv.lock` with uv's cache disabled, extracts into `data/cohort-rerun`, runs into `results/rerun/run-001` with `--cohort-dir data/cohort-rerun`, and analyses into `results/rerun/analysis-001`.

- Same machine and lockfile: the computation is deterministic, so the cohort slices, the manifest and both trial files must match byte for byte, and `per_system.json` exactly. `config.json` may differ only in `out`, `cohort_dir`, `cohort_manifest.path` and each cohort system's `slice` path; `cohort.json` only in `run`. Timings in `progress.jsonl` and in the receipts are excluded.
- Another machine or platform: every stored estimate and half-width within 1e-12 absolute; every metric within 1e-9, except coverage counts, which must match exactly apart from trials whose interval endpoint lies within 1e-12 of the target; every classification, condition and answer identical.

## Stopping rules

The run has a fixed size: every draw set, 3,000 trials, all 19 systems. There is no interim look at a cohort outcome and no early stop. The analysis runs once, on the first run that finished. A run that fails is followed by a fresh run directory with the same code, never by an analysis of partial output.

## Failure handling

- Seal check fails: nothing runs. If a sealed file must change, a dated `AMENDMENT-<n>.md` gives the reason and the change, and a new seal is written with `python3 -m prt seal <pkg> AMENDMENT-<n>.md <every file of results/freeze.json, changed or not> --out results/freeze-amendment-<n>.json --label amendment-<n>`. The scripts then run with `--seal results/freeze-amendment-<n>.json` into new directories. The original seal and outputs stay. Results that follow an amendment made after a cohort outcome was seen are labelled exploratory.
- The extractor stops (hash mismatch, a cohort size other than 18, an unusable score): no run; the data identity is wrong and is resolved first, by an amendment if the rule itself must change.
- The run crashes or is killed: its directory, log and receipt stay, it is never analysed, and the run is repeated into the next `run-NNN` with the same code.
- A system loses draw sets to an empty stratum: recorded under `invalid_K`; endpoints count valid systems; the primary endpoint is inconclusive below 15.
- A non-finite interval, or a remedy estimate that differs from the published one: the run stops, as a crash.
- The separate validation fails or the rerun misses its tolerance: no claim is made from the run; the cause is found, any correction is an amendment, and its new run goes to a new directory.
- The heavy queue is busy or free disk is under 10 GB: the job waits; the queue is never bypassed.
- The run exceeds 4 hours: the receipt records the timeout, and the package becomes an execution kit for this step, with the exact command for personal Codex.
- A result that contradicts the paper's published finding falls under the plan's sensitive-finding rule; see the publication boundary.

## Validation scope

The stage 10 validator is written by a different agent, working only from this file, the raw outputs and the paper's definitions, and it imports none of `stratppi_aqa`, `run_extension`, `analyse_extension` or `extract_cohort` (checked with `python3 -m prt gate validation <pkg> --producer stratppi_aqa run_extension analyse_extension extract_cohort`). It covers:

- Cohort membership: applying the rule to `ratings.zip` itself gives the 18 systems, and each slice matches its rows in the zip.
- Targets: each system's mean label recomputed from its slice equals `config.json`.
- Structure: every draw set present with trials 0 to 2,999; the Welch column filled exactly where every allocated stratum has at least 2 labels; floor and Welch half-widths never below the published one on the same row; allocations summing to n.
- Recomputation: every per-system metric in `per_system.json` from the trial files and the targets (bootstrap s.e. by its own bootstrap or a delta method, within 15 percent relative), then D-bar, its intervals and classification, the conditions, the answer, the remedy table and the Holm family from its own per-system values.
- Independent re-simulation: its own implementation of the design and of the published StratPPI interval (for PPI++ it may call `ppi_py`, which is third-party code), for at least 3 cohort systems at n = 50 with 2,000 trials and its own seeds; coverage and ratio must agree with the run within 4 combined Monte Carlo s.e.
- Corruption tests, each of which must be rejected: a flipped label in a copy of a slice; a changed score; a cohort system dropped or RTR-10 added; the published and floor half-widths swapped on one row; a deleted trial row; a planted per-system gap.

It cannot check the individual draws, which are not stored; the re-simulation checks the mechanism instead.

## Application and publication boundary

- No result from this protocol goes into FINDINGS, a site, a README claim or an email draft until the run, the separate validation and the clean rerun have passed, and then only with the evidence labels of the plan.
- RTR-10 is the paper's own panel. Its numbers are reported beside the cohort, as the development system seen before the seal. A coverage shortfall there falls under the plan's sensitive-finding rule: it is described in methods and limits as a difference in setup (implementation choices the paper does not state, this study's with-replacement design against the paper's pool design, and the paper's own statement that its guarantees are asymptotic), it is never a headline, and deployment waits for Harsh's decision.
- Claims stay inside the tested setting: AttributedQA with its AutoAIS score, the with-replacement design over each system's 1,000 labeled rows, n from 50 to 500 and K from 2 to 20.
- The application (a labelling-budget planner) replays saved results. Any live computation in it is labelled live and kept out of the study's totals.

## Unrun

All of the following are unrun. Every command starts in the package root. The wrapper `/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' /usr/bin/env -i HOME=/tmp PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1` denies the network and starts from an empty environment, as in `environment/README.md`.

1. Extract the cohort (seconds):

   ```
   /usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' /usr/bin/env -i HOME=/tmp PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/extension/receipts/extract-001.json.gz --input ../../cache/attributed-qa/ratings.zip --output data/cohort -- environment/.venv/bin/python scripts/extract_cohort.py --zip ../../cache/attributed-qa/ratings.zip --out-dir data/cohort
   ```

2. The run (estimated at about 30 minutes), through the one-heavy-job queue:

   ```
   cd ../../toolkit && python3 -m prt heavy -- /usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' /usr/bin/env -i HOME=/tmp PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 /bin/sh -c 'cd ../projects/stratified-ppi-llm-judge-evaluation && environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/extension/receipts/run-001.json.gz --input PROTOCOL.md --input results/freeze.json --input data/cohort/manifest.json --input data/dev/rtr10.csv --output results/extension/run-001 -- environment/.venv/bin/python scripts/run_extension.py --out results/extension/run-001'
   ```

3. The analysis (estimated at about 2 minutes):

   ```
   /usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' /usr/bin/env -i HOME=/tmp PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/extension/receipts/analysis-001.json.gz --input results/extension/run-001/config.json --input results/extension/run-001/srs_trials.csv.gz --input results/extension/run-001/strat_trials.csv.gz --output results/extension/analysis-001 -- environment/.venv/bin/python scripts/analyse_extension.py --run results/extension/run-001 --out results/extension/analysis-001
   ```

4. The separate validation (stage 10): its scripts go in `validate/` and its output in `results/extension-validation.json`. Not written yet.
5. The clean rerun (stage 11), as described under Rerun tolerance, with its comparison in `results/rerun.json`. Not run.
