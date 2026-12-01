# Data and licenses

## Data used

| Data | Source | License | In this package |
|---|---|---|---|
| AttributedQA human ratings and AutoAIS scores (`ratings.zip`, 14,472,510 bytes, sha256 `ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4`) | https://github.com/google-research-datasets/Attributed-QA, main at commit 01f114b, read 30 Nov 2026 | Apache License 2.0 (repository LICENSE); the README's citation block lists CC BY 4.0 | Not redistributed. `scripts/extract_dev_slice.py` and `scripts/extract_cohort.py` read the downloaded zip and check its hash. |
| Development slice `data/dev/rtr10.csv` (RTR-10 rows only, 3,610 rows, 1,000 labeled) | derived from `ratings.zip` | as the source | Kept in the private handoff, not in the public release; rebuilt by `scripts/extract_dev_slice.py`. |
| Cohort slices `data/cohort/` (18 systems, 1,000 labels each) and `data/cohort-rerun/` | derived from `ratings.zip` | as the source | Same as above; rebuilt by `scripts/extract_cohort.py`. |
| Stratified trial files `results/extension/run-001/strat_trials.csv.gz` and `results/rerun/run-001/strat_trials.csv.gz` (65,065,536 bytes each, byte-identical) | output of `scripts/run_extension.py` | as the source | Kept in the private handoff, not in the public release, because each is over the 20 MB public-file limit. The run command under Unrun in `PROTOCOL.md` rebuilds them, and `results/rerun.json` records that a clean rerun reproduced them byte for byte. The validator in `validate/` needs them, so it runs on the public files only after that run. |
| The paper, arXiv 2406.04291v2 (sha256 `9fab73121e60b8c2635a123c82189f52c7f3d4b5f282dc457c2939ad84e4955d`) | https://arxiv.org/abs/2406.04291 | arXiv distribution license (not redistributed) | `private/` only. Figure 2 values were digitized into `results/baseline/published-figure2-attributedqa.json`; no figure or text is copied. |

Not used: the Seahorse panel (its autorater scores are unreleased), the ppi_py galaxies file (no license found for it) and the Chatbot Arena panel.

## Code and dependencies

| Item | License | How it is used |
|---|---|---|
| This package's code and documents | MIT (`LICENSE`) | |
| ppi_py / `ppi-python` 0.2.3 | MIT, "Copyright (c) 2023 Anastasios Angelopoulos" | Wheel from PyPI; PPI++ and the classical interval. Mean code identical to commit 3d1f0c6. |
| NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, statsmodels 0.15.0, scikit-learn 1.9.1, numba 0.68.1 and the rest of `environment/uv.lock` | BSD, MIT, Apache-2.0, PSF-2.0 and MIT-CMU licenses as recorded in each wheel's metadata (`THIRD_PARTY_NOTICES.md` lists them) | Installed from wheels; none is copied into this package. |
| Vite, TypeScript | MIT, Apache License 2.0 | Site build tools only, from `website/package-lock.json`. |
| Newsreader, Atkinson Hyperlegible Next | SIL Open Font License 1.1 | Shipped with the site, license texts in `website/public/licenses/`. |
| GLIDE (Apache-2.0, commit c90f04de) | Apache License 2.0 | Read as a second implementation of stratified PPI++; nothing copied. |
| hongfu001/OpenPPI | no license file | Not used and nothing copied; the mechanism was reimplemented from the paper. |

No dependency requires a license other than MIT for this package's own code.
