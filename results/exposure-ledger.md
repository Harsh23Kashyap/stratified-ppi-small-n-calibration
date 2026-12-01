# Exposure ledger

What any agent saw of the AttributedQA ratings before the seal. The development system is RTR-10. The evaluation cohort, fixed by rule in IDEAS.md, is the 18 other systems with exactly 1,000 human labels. Anything decided after seeing a cohort outcome would be labelled exploratory; so far no cohort outcome has been computed.

## Stage 2, scout (30 Nov 2026)

To check the data claims, the scout opened ratings.csv and printed, for all 23 systems, the row count, the number of human labels, the number of human "Y" labels and the number of rows with `nli_score`. The per-system "Y" counts, and so the attribution rates of every system, were seen. No interval, PPI++ or StratPPI quantity was computed and no interval width was seen.

## Stages 3 and 4, reader and analyst (30 Nov 2026)

- No interval, PPI++, StratPPI, RMSE or coverage quantity was computed for any system.
- From the ratings: per-system row counts, label counts, score coverage and empty answers, and the check that the 19 complete systems share one set of 1,000 labeled questions.
- For RTR-10 only: the 10 equal-count score strata over all 3,610 rows, with score ranges, mean scores, heuristic shares (0.021 to 0.222) and the count of labeled rows per stratum (91 to 120). No label value was used.
- Published per-system results for the 19 complete systems were read in Liu et al. 2026 (Tables 2, 4, 10, 11, 15 and Figure 1) and Bohnet et al. 2022 (Tables 1 to 3).

## Stages 5 to 7, engineer (1 Dec 2026)

- `scripts/extract_dev_slice.py` read every row of ratings.csv to compare its `system_name` with "RTR-10" and kept only the RTR-10 rows in `data/dev/rtr10.csv`. For other systems nothing beyond the system name was read into a variable or summarised. It printed, for RTR-10 only, 3,610 rows: 1,000 labeled and 2,610 marked "-".
- The first 8 rows of the RTR-10 slice (question, answer, label and score) were printed once while checking the file.
- The tests in `tests/` use synthetic data only.
- Baseline, `results/baseline/run-001`, RTR-10 only, under the paper's design (labels drawn without replacement from a fixed pool): interval widths and point estimates for classical, PPI++ and five StratPPI configurations at 20 values of n with 1,000 trials each; the stratum cut points, weights, labeled rows per stratum (98, 89, 103, 119, 100, 108, 92, 94, 103 and 94 in the 3,000-row pool) and heuristic sigma_k; per trial, the number of strata whose labels all agree. No coverage or RMSE is defined under this design and none was computed.
- Discriminating-power check, `results/dev/run-001`, RTR-10 only, under the extension's design: the target (0.655, RTR-10's attribution rate, which the scout had also seen) and, for classical, PPI++ and both StratPPI arms at n = 50, 100, 200 and 500, the mean width, RMSE, bias, coverage, calibration ratio and true-variance coverage, plus proportional StratPPI at n = 100 with K = 2, 5, 10 and 20. All of these were read by the engineer; the headline values are in `results/dev/README.md`.
- Design inputs that changed after these development outcomes, before the seal: the published form of StratPPI became the unclipped variant V-noclip, by the rule fixed in BASELINE_FIDELITY.md before the run, and the trial count for stage 8 needs to rise to at least 2,500 per system and n, because the precision condition in `results/dev/README.md` failed at 2,000. The hypothesis, the cohort rule, the primary endpoint and the margins in IDEAS.md were not changed.
- Every computation in these two runs read `data/dev/rtr10.csv` and nothing else from the ratings (both receipts list their inputs with hashes). Nothing was computed for the 18 cohort systems or for the four systems with partial labels.

## Stage 8, experimenter (1 Dec 2026)

- To write the family rule in PROTOCOL.md, the experimenter listed the distinct `system_name` values in ratings.csv with their row counts: 23 names, 3,610 rows each. No label, score or other field of any system was read.
- For RTR-10 only, the labeled rows' scores were checked for ties (998 distinct values among 1,000) and for strictly increasing quantile cuts at K = 2, 5, 7, 10 and 20. No label value was used.
- `scripts/protocol_power.py` read the development check's bootstrap s.e. of the n = 50 gap (0.0185 at 2,000 trials) from `results/dev/run-001/summary.json` and simulated the decision rule on synthetic cohorts. Timing benchmarks and every new test used synthetic data only.
- Design inputs fixed here after the development outcomes: the trial count of 3,000 per draw set (the precision condition failed at 2,000), and the reading of the supporting conditions in IDEAS.md as conditions on cohort-mean point estimates. Under a stricter reading, the n = 500 condition would use an equivalence test; RTR-10's n = 500 gap was -0.020 (s.e. 0.023) in the development check. The true-variance condition is one-sided (at least 94 percent), because only a shortfall points to the centering. The decision rule of the primary endpoint (point estimate at least 0.05 and lower 95 percent limit at least 0.03) is new in PROTOCOL.md; it turns the IDEAS.md threshold into a test, and the development gap (0.183) is far from both cut points. The hypothesis, the cohort rule, the primary endpoint, the 0.05 target and the margins in IDEAS.md were not changed.
- Nothing was computed for the 18 cohort systems or the four systems with partial labels. This ledger closes at the seal and is sealed with PROTOCOL.md; anything seen later goes into the run's own notes.
