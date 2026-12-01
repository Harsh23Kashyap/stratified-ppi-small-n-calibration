# validate

The separate validation of the sealed extension run (stage 10) and the comparison for the clean rerun (stage 11). An agent that did not write the study code wrote both. The checks in the ten validation files (everything here except `compare_rerun.py`) were final before that agent read any study code. The agent then read the study scripts, to check them before the rerun ran them, and changed only the independence note that `validate_extension.py` writes into the record (`results/validation/dev/validate_extension.post-read.diff`). It wrote `compare_rerun.py` after that. `results/extension-validation.json` lists the sha256 of every file here.

The validator works from `PROTOCOL.md`, the raw outputs in `results/extension/run-001/`, the slices in `data/cohort/` and `data/dev/`, `ratings.zip`, the seal and the receipts. It imports none of `stratppi_aqa`, `run_extension`, `analyse_extension` or `extract_cohort`. For PPI++ and the classical interval it calls `ppi_py` 0.2.3, which is third-party code.

Run from the package root, with network denied and an empty environment as for the study's own runs:

```
/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' /usr/bin/env -i HOME=/tmp PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 environment/.venv/bin/python validate/validate_extension.py --out results/extension-validation.json
```

It takes about 40 seconds, refuses to overwrite an existing output and exits 0 only when every check passed. The recorded run went through the heavy-job queue; its log is `results/validation/validate-002.log` (the first submission, `validate-001.log`, was cancelled in the queue before it started).

| File | What it checks or computes |
|---|---|
| `common.py` | The fixed design of PROTOCOL.md restated (cohort names, families, grid, draw sets, arm names), file readers and hashes |
| `inputs_check.py` | `ratings.zip` hash and counts, the cohort rule applied to the zip, each slice against its rows in the zip, targets, strata, weights and all 399 allocations rebuilt from the scores, config, manifest, seal, receipts, progress log |
| `design_rules.py` | Quantile cuts, stratum assignment, eq. (63) sigmas, largest-remainder allocation with at least 1 per stratum |
| `trial_checks.py` | Both trial files: every draw set once with trials 0 to 2,999 in order, finite values, the Welch column filled exactly where every stratum has 2 labels, floor and Welch never narrower than published, the classical interval rebuilt from its own estimate, exact float round trip |
| `recompute.py` | Every per-system metric from the trials and targets: coverage, width, RMSE, bias, sd, calibration ratio with its own bootstrap and a delta-method s.e., true-variance coverage |
| `cohort_stats.py` | D-bar with its t intervals and classification at every n, family bootstrap, leave-one-family-out, Monte Carlo-only interval, conditions (a) to (g), the answer, the remedy table, McNemar counts, the Holm family, the descriptive tables |
| `compare_producer.py` | The validator's values against `analysis-001/per_system.json` and `cohort.json`, with tolerances fixed before the first comparison |
| `resimulate.py` | Its own implementation of the design and of the published StratPPI interval and remedies, run on all 19 systems at n = 50 with 2,000 trials and its own seeds |
| `corruptions.py` | Planted corruptions on in-memory copies (reordered rows, changed scores, membership changes, flipped labels, swapped half-widths, a deleted row, planted gaps, a flipped byte), each of which must be rejected |
| `validate_extension.py` | Runs all of the above and writes the record |
| `compare_rerun.py` | Stage 11: compares the clean rerun with the first outputs under the rules of PROTOCOL.md, Rerun tolerance, and writes `results/rerun.json` |

`results/validation/dev/` keeps the four development attempts that came before the recorded run, with their logs and a table of what each one showed.
