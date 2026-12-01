# src

`stratppi_aqa` is the study's own code. Classical and PPI++ intervals call `ppi_py` 0.2.3 unchanged; StratPPI is reimplemented from the paper.

- `data.py`: loads a slice written by `scripts/extract_dev_slice.py` (label 1 for a human "Y", 0 for "N", NaN when unlabeled) and builds the fixed unlabeled pool.
- `strata.py`: equal-mass strata on the autorater score, the Appendix B allocation heuristic and integer allocation (largest remainder, a minimum per stratum, a cap at the stratum's labeled rows).
- `estimators.py`: the three intervals. `stratum_terms` repeats `ppi_py`'s PPI++ arithmetic inside one stratum, and `stratppi` combines strata with their weights as in Theorem 2.
- `remedies.py`: the two variance remedies of PROTOCOL.md (divisor n_k - 1 with a Welch-Satterthwaite t quantile, and the uniform-prior floor), both on the published estimate and lambda_k.
- `cohort.py`: the evaluation cohort rule, the system families and the per-system slices written after the seal.
- `analysis.py`: per-arm metrics (coverage, RMSE, calibration ratio with a bootstrap s.e.), the primary decision rule, Holm, exact McNemar and the bootstraps over systems and families.
- `runguard.py`: the seal check (the toolkit's `prt.integrity.check_seal` when it is present, the same digest check otherwise) and write-once output directories.
- `designs.py`: the paper's design (labels drawn without replacement from a fixed pool, the rest unlabeled) for the width reproduction, and a with-replacement design over one system's labeled rows, where the target is known, for coverage and RMSE.

Nothing here runs on import. The tests in `tests/` import this package with `src/` on the path (`pytest.ini`), and the scripts add it themselves.
