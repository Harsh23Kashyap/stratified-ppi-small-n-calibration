# tests

Run from the package root with `environment/.venv/bin/python -m pytest`. All tests use synthetic data; none reads the AttributedQA ratings.

- `test_estimators.py`: StratPPI's per-stratum terms against `ppi_py`'s `ppi_mean_ci` and `_calc_lam_glm` on 20 random cases (to 1e-12), one stratum against PPI++, the classical interval, a stratum whose labels all agree, the n_k - 1 divisor, allocation rounding and caps, stratum assignment with ties, and the paper design's split of the pool.
- `test_figure1_closed_form.py`: the paper's Figure 1 simulation (K = 2, N = 10,000, alpha = 0.1, the three settings named in the figure) against closed-form asymptotic widths, within 3 percent, with coverage within 0.05 of 0.90 over 300 trials, and the closed forms against values read off the figure.
- `test_runners_smoke.py`: both runners end to end on a synthetic slice with a few trials, including the refusal to reuse an output directory, and `select_form.py` on four planted comparisons.
- `test_remedies.py`: the Welch and floor remedies keep the published estimate and never narrow the interval, the Welch half-width against a hand computation, the single-label case, agreeing labels, and a floor that does not bind.
- `test_cohort.py`: the cohort rule on a synthetic ratings.csv with the released file's columns, names and label counts (18 systems, RTR-10 and the partial systems left out), the families, and write-once slices that load.
- `test_analysis.py`: metrics on a small case, t intervals against SciPy, the primary decision rule on planted cohorts, Holm, exact McNemar, the family bootstrap and the retained share.
- `test_extension_runners.py`: copies of the three sealed scripts in a temporary package tree with its own seal: refusal without a seal, with an uncovered or changed file, with a cohort made under another seal or a changed slice, and a smoke run from extraction to analysis, including the refusal to reuse an output directory and to analyse an unfinished run. It also checks that the local seal check agrees with the toolkit's.
- `conftest.py`: the synthetic ratings.csv used by the cohort and runner tests.
