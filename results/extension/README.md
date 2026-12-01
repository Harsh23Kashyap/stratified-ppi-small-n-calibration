# Extension run (stage 9)

Evidence label: actual local execution. The separate validation (stage 10) and the clean rerun (stage 11) have not run, so under PROTOCOL.md's publication boundary nothing here is a claim yet. Every number is from the producer's analysis script, `scripts/analyse_extension.py`.

## What ran

Every step ran from the package root under the seal `results/freeze.json` (sha256 `8630da626dfdeb259213fb77bcca46347c96c3f7a61178c7400257de8cbc7dbe`, sealed 2026-12-01T02:22:30+0530). Each script checked it with `prt.integrity.check_seal` before starting, and `python3 -m prt check-seal` passed before the first step and after the last. The commands are the three under Unrun in PROTOCOL.md, inside the same network-denied, empty-environment wrapper. Nothing failed, so there is no amendment and no second run directory.

| Step | Receipt | Return code | Seconds | Output |
|---|---|---:|---:|---|
| Cohort extraction | `receipts/extract-001.json.gz` | 0 | 1.6 | `data/cohort/` (18 slices and `manifest.json`) |
| Extension run | `receipts/run-001.json.gz` | 0 | 1,743.3 | `run-001/` |
| Analysis | `receipts/analysis-001.json.gz` | 0 | 84.8 | `analysis-001/` |

- Preflight before the extraction: the sealed test suite gave 72 passed in 57 s with the network denied (`logs/preflight-pytest.log`). Its temporary folder was inside this directory and was deleted afterwards.
- Queue. The run waited 13 minutes in the heavy-job queue: queued 20:58:49 UTC, `config.json` written 21:11:42 UTC, exit 21:40:44 UTC (`logs/run-001.log`). Its 19 systems took 80.5 to 119.0 s each. Other packages' jobs held the queue's second slot during part of the run.
- The analysis also went through the queue, because a timing-sensitive job was waiting for exclusive use of the machine. It was queued at 21:29:34 UTC, before the run ended, got a slot at 22:26:21 UTC and exited at 22:27:46 UTC. Inside its slot, a `/bin/sh` loop waited for `receipts/run-001.json.gz` and ran the analysis only if that receipt's return code was 0 (`logs/analysis-001.log`). The analysis command is the one in PROTOCOL.md, unchanged.

## Files

- `run-001/config.json`: mode `protocol`, the seal record, 3,000 trials, seed 4291, the n grid and the 21 stratified draw sets, versions (Python 3.13.14, NumPy 2.5.5, SciPy 1.18.1, ppi-python 0.2.3), and for each of the 19 systems its slice hash, target, strata, weights and allocations. No system lost a draw set to an empty stratum (`invalid_K` is empty for all 19).
- `run-001/srs_trials.csv.gz` (399,000 rows) and `run-001/strat_trials.csv.gz` (1,197,000 rows): one row per trial with each arm's estimate and half-width. 74 MB together, against the protocol's estimate of about 80 MB.
- `run-001/progress.jsonl`: one line per system and a final `finished` line.
- `analysis-001/per_system.json` and `analysis-001/cohort.json`: every metric, and the primary endpoint with its classification.
- `logs/`: the preflight, the extraction output and both queue logs.

| File | sha256 |
|---|---|
| `data/cohort/manifest.json` | `236242119b822d262f32df9dc5d5a21a290da1dac62b87d8824b116ee8ba4e20` |
| `run-001/config.json` | `fc0326d6d89643cd4a011bb1b514edd43ef7ef0f833fd7746435464dbfbeec06` |
| `run-001/srs_trials.csv.gz` | `a7e01f58beb60c272195b536a1f4e7f1e093602496c0a6786d079cfa25637f36` |
| `run-001/strat_trials.csv.gz` | `f927f1d189d9974de7db169260bd76734dcf1f11ddb520444b68532e8b53eee6` |
| `run-001/progress.jsonl` | `338897d321d1dc2ca11dccf57b16ea4b04cf76ffe13f0da51ba112964f1d55d4` |
| `analysis-001/per_system.json` | `ad9ee3e133a7e5dcd45cd1b018087f62ba13ef84252406836f9c89c24ef3bdfb` |
| `analysis-001/cohort.json` | `0a7163967fbf825cc3ebc0cc507aa6202c0db2b2eb5577c146b66d262189f72d` |
| `receipts/extract-001.json.gz` | `21bf2d9107402d8c65e2dfb3fe5e663e7a5055ae2055c3d53c53893d2fdd54b6` |
| `receipts/run-001.json.gz` | `b284167b9593cb3b7c9fc70253ae194fcb7e3dfb64af001011d393adc14eed14` |
| `receipts/analysis-001.json.gz` | `12ad8fe10aaf95dea3c4c3cf745d3428018b4fce7dd9454fd69fd6f9ae64bdad` |

## Outcome

Values are means over the 18 cohort systems unless marked RTR-10. Each system has 3,000 trials for every arm, K and n. Coverage is the share of nominal 95 percent intervals that contain the system's target.

### Primary endpoint

D-bar, the cohort mean of PPI++'s calibration ratio minus published StratPPI's (proportional, K = 10) at n = 50, is 0.2136 over 18 of 18 systems. Its 95 percent t interval (17 degrees of freedom) is 0.2042 to 0.2229. The target was a mean of at least 0.05 with a lower limit of at least 0.03, so the classification is "above target". Every system's gap is above 0.05; the smallest is 0.171 (RTR-2) and the largest 0.239.

The sensitivity intervals agree with the classification: family cluster bootstrap 0.2043 to 0.2217 (7 families, 10,000 resamples), leave-one-family-out means 0.2092 to 0.2165, and the Monte Carlo-only interval 0.2062 to 0.2209.

### Answer to the question

The answer table in PROTOCOL.md gives "variance artifact". The primary endpoint is above target and all four conditions hold:

- (a) published StratPPI's calibration ratio at n = 50 is 0.744 (limit 0.90);
- (b) its coverage at n = 50 is 84.4 percent (limit 93 percent);
- (c) the gap at n = 500 is 0.019 (limit 0.03 in absolute value);
- (d) its true-variance coverage at n = 50 is 95.1 percent (at least 94 percent required), so the estimates are centered and the shortfall is in the stated width.

At n = 50:

| Arm | Mean width | RMSE | Coverage (percent) | Calibration ratio | True-variance coverage (percent) |
|---|---:|---:|---:|---:|---:|
| Classical | 0.2693 | 0.0692 | 94.3 | 0.992 | 95.2 |
| PPI++ (control) | 0.1851 | 0.0493 | 93.5 | 0.957 | 95.0 |
| StratPPI, published form, proportional, K = 10 | 0.1439 | 0.0493 | 84.4 | 0.744 | 95.1 |
| StratPPI, published form, heuristic, K = 10 | 0.1251 | 0.0481 | 81.5 | 0.672 | 94.7 |

Against PPI++ at n = 50, proportional StratPPI's interval is 22.3 percent narrower and its RMSE 0.05 percent higher (means of per-system reductions). Its coverage ranges from 83.0 to 85.2 percent across the 18 systems; PPI++'s ranges from 91.6 to 94.7. The paper's own measure, the width reduction against classical, is 46.5 percent for proportional StratPPI and 31.2 percent for PPI++, while both reduce RMSE against classical by 28.7 percent.

The gap and its classification at every n:

| n | 50 | 75 | 100 | 150 | 200 | 300 | 500 |
|---|---:|---:|---:|---:|---:|---:|---:|
| D-bar | 0.214 | 0.149 | 0.118 | 0.078 | 0.060 | 0.042 | 0.019 |
| Classification | above target | above target | above target | above target | above target | inconclusive | tie |

At n = 500 the 90 percent interval of the gap is 0.013 to 0.025, inside the 0.03 margin. There, published StratPPI covers 94.3 percent with ratio 0.975 and PPI++ covers 94.6 percent with ratio 0.994; StratPPI's width is 13.1 percent below PPI++'s and its RMSE 11.4 percent below.

### Remedies

At n = 50, proportional allocation. A remedy "restores coverage" at a mean of at least 93.5 percent and "keeps the precision" if it keeps at least two thirds of published StratPPI's RMSE gain over classical; "deployable" means both.

| Remedy | Coverage (percent, 95 percent t interval) | RMSE gain kept | Width gain kept | Width over PPI++'s | Deployable |
|---|---|---:|---:|---:|---|
| K cap, K = 5 | 89.5 (89.2 to 89.8) | 1.046 | 0.850 | 0.879 | no |
| Welch, K = 10 | 91.4 (91.0 to 91.8) | 1 by construction | 0.757 | 0.943 | no |
| Floor, K = 10 | 97.7 (97.3 to 98.1) | 1 by construction | 0.338 | 1.233 | yes |

The floor remedy is the only deployable one under the protocol's rule, because its RMSE share is 1 by construction. It overcovers, keeps 33.8 percent of the width gain, and its mean interval is 1.233 times as wide as PPI++'s, so at n = 50 it is wider than the control. The K cap keeps 104.6 percent of the RMSE gain (bootstrap interval 102.8 to 106.7) and still covers only 89.5 percent. At n = 75 the coverages are 90.4 (K cap, K = 7), 92.2 (Welch) and 97.5 percent (floor, 1.166 times PPI++'s width). Under heuristic allocation (descriptive only) the Welch remedy is undefined at n = 50 and 75, because every one of the 18 systems has a stratum with 1 label there. The heuristic floor remedy covers 99.7 percent at n = 50, with 1.99 times PPI++'s width.

### Holm family

Two-sided one-sample t-tests over the 18 per-system differences, Holm-adjusted together. All five predictions are supported:

| Id | Difference | Mean (95 percent t interval) | Holm-adjusted p |
|---|---|---|---:|
| H1 | ratio, heuristic minus proportional, n = 50 | -0.072 (-0.101 to -0.044) | 4.9e-5 |
| H2 | ratio, K = 2 minus K = 20, n = 100 | 0.209 (0.202 to 0.216) | 4.7e-21 |
| H3 | coverage, K cap minus published, n = 50 | 0.051 (0.047 to 0.055) | 3.8e-15 |
| H4 | coverage, Welch minus published, n = 50 | 0.070 (0.067 to 0.073) | 8.0e-19 |
| H5 | coverage, floor minus published, n = 50 | 0.133 (0.128 to 0.139) | 7.0e-20 |

For H4 and H5, no system is below the floor of 50 discordant trials. Summed over the 18 systems, the Welch interval covers in 3,794 trials where the published one misses, and the reverse never happens. For the floor interval the counts are 7,209 and 0.

### Descriptive

- K sweep, proportional, n = 100: mean calibration ratios 0.963, 0.936, 0.868 and 0.754 for K = 2, 5, 10 and 20; 16 of 18 systems fall at every step.
- Heuristic coverage shortfall at n = 50: the two AutoAIS-reranked systems rank first and second of 18, covering 67.6 percent (Post+auto_ais_reranking) and 72.0 percent (RTR+auto_ais_reranking).
- Clipped form P, proportional, K = 10, n = 50: coverage 89.6 percent, ratio 0.857, RMSE 0.0471. On the same draws, 3,356 trials are covered by P only and 554 by the published form only, summed over the 18 systems.
- Strata whose labels all agree, K = 10, n = 50: 5.45 of 10 on average under proportional allocation and 5.62 under heuristic allocation.

### RTR-10, the development system

RTR-10 is the paper's own panel. It was used before the seal and is never inside a cohort mean. Its target is 0.655. At n = 50, PPI++ has ratio 0.948 and coverage 93.0 percent, and published proportional StratPPI has ratio 0.747 and coverage 85.1 percent; the gap is 0.201 (Monte Carlo s.e. 0.016). These are new draws, and they agree with the development check (ratio 0.755, coverage 85.9 percent at 2,000 trials) within one combined Monte Carlo standard error.

### Limits

- The design draws with replacement from each system's 1,000 labeled rows, so the target is known. The paper's own design draws labels without replacement from a fixed pool, where the target is unknown; this study reproduced only the paper's widths under that design (BASELINE_FIDELITY.md).
- The published form (divisor n_k, at least 1 label per stratum, lambda_k unclipped) was chosen because it reproduces Figure 2. The paper does not state these choices.
- The paper's guarantees are asymptotic. These results cover AttributedQA with its AutoAIS score, n from 50 to 500 and K from 2 to 20, and nothing else.
- The coverage shortfall on RTR-10 and on the cohort is described as a difference in setup under methods and limits, beside the setup differences, and not as a headline.

## Unrun

- Stage 10, separate validation: not written. Its scripts go in `validate/` and its output in `results/extension-validation.json`; the import check is `cd ../../toolkit && python3 -m prt gate validation ../projects/stratified-ppi-llm-judge-evaluation --producer stratppi_aqa run_extension analyse_extension extract_cohort`.
- Stage 11, clean rerun: not run. As PROTOCOL.md's Rerun tolerance fixes it, a fresh environment from `environment/uv.lock` with uv's cache disabled, then `scripts/extract_cohort.py --zip ../../cache/attributed-qa/ratings.zip --out-dir data/cohort-rerun`, `scripts/run_extension.py --out results/rerun/run-001 --cohort-dir data/cohort-rerun` and `scripts/analyse_extension.py --run results/rerun/run-001 --out results/rerun/analysis-001`, each through `scripts/run_with_receipt.py`, with the comparison in `results/rerun.json`.
