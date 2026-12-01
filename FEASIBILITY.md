# Feasibility

Stage 5, 1 Dec 2026. Everything this study needs runs here on the CPU in minutes. No model is run: the autorater scores and human labels are released, and every trial computes means, variances and covariances over at most 3,610 rows.

## Machine and tools

| Item | Version | Source |
|---|---|---|
| Machine | Apple M4 Pro, 14 cores, 48 GiB RAM, macOS 26.7.3 (build 25G342) | `sysctl`, `sw_vers` |
| Python | CPython 3.13.14 | Homebrew `python@3.13`, pinned by `environment/.python-version` and `requires-python = ">=3.13,<3.14"` |
| uv | 0.11.31 | Homebrew build of 22 Jul 2026 |
| Network isolation | `/usr/bin/sandbox-exec` with the profile `(version 1)(allow default)(deny network*)` | ships with macOS |

## Install commands as run

From the package root, with the shared download cache and no interpreter download:

```
export UV_CACHE_DIR=<workspace>/cache/uv UV_PYTHON=/opt/homebrew/bin/python3.13 UV_PYTHON_DOWNLOADS=never
cd environment && uv lock
cd environment && uv sync --frozen --no-build
uv sync --frozen --no-build --project environment   # re-check from the package root: "Checked 25 packages"
```

`--no-build` refuses every source distribution, so only wheels were installed and no package ran an install script. `<workspace>` is the folder that holds `projects/` and `cache/`.

## Lockfile and installed set

- `environment/pyproject.toml` (sha256 `3935400dff4b26d8433209f91586230d1d6ac1c0c9b0ebf760d2c5d244e59da0`) asks for numpy, scipy, ppi-python 0.2.3, pillow and pytest.
- `environment/uv.lock` (sha256 `56768f6f5e30e5e92952126badb1b7fe2792765b44da45ec147449a943ddaf75`) pins 38 packages with wheel hashes for every platform; 25 are installed here.
- Installed: cloudpickle 3.1.3, formulaic 1.2.2, iniconfig 2.3.1, interface-meta 2.0.1, joblib 1.6.0, llvmlite 0.50.0, narwhals 2.30.0, numba 0.68.1, numpy 2.5.5, packaging 26.4, pandas 3.1.2, patsy 1.0.3, pillow 13.0.0, pluggy 1.7.0, ppi-python 0.2.3, pygments 2.21.0, pytest 9.2.0, python-dateutil 4.0.0, scikit-learn 1.9.1, scipy 1.18.1, statsmodels 0.15.0, threadpoolctl 3.8.0, typing-extensions 4.16.0, tzdata 2026.6, wrapt 2.5.2. The virtual environment takes 382 MB.
- ppi-python lists gdown as a requirement only for `ppi_py.datasets.load_dataset`, which shells out to gdown and is never called here. An override in `pyproject.toml` gives gdown a marker that never matches, so gdown and the ten packages only it pulls in (requests, urllib3, certifi, idna, charset-normalizer, PySocks, beautifulsoup4, soupsieve, filelock, tqdm) are locked but not installed. The twelfth locked package left out, colorama, is for Windows only. `import ppi_py` works without them.

## Isolation checks

- The only `.pth` file in site-packages is uv's `_virtualenv.pth` (`import _virtualenv`). The ppi-python wheel's RECORD lists only `ppi_py/`, a top-level `tests/` folder and its metadata.
- The installed `ppi_py/ppi.py`, `ppi_py/baselines.py` and `ppi_py/utils/statistics_utils.py` have the same sha256 as the files of commit 3d1f0c6 read in stage 3 (`3c329fb5...`, `a2cae60e...`, `834edf74...`). The 0.2.3 wheel (sha256 `f20ea31f90af3339de0f4a48f556c281493e347f49a9fea3d0e164769fdf8b24`, the PyPI digest) was compared with the 0.2.1 and 0.2.2 wheels (sha256 `85d9bf97d9c49b547e6300ef1ee12ce52278df17b7e59c2534de8c8b9bcd7d77` and `fedac49c4f555d950b9709d050cb65fbf1539895ac55f77e4cf95890514a19ec`, also the PyPI digests; all three kept in `<workspace>/cache/wheels/ppi-python/`): the mean interval code of 0.2.2, current from March 2024 when the paper was being written, differs only in the name of the tuning parameter (`lhat` against `lam`) and in a branch for a single coordinate that the 1-d mean never takes.
- Runs use `sandbox-exec` with network denied and `env -i HOME=/tmp PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1`. Checked inside that wrapper: a connection to pypi.org fails with `gaierror`, and the environment holds only HOME, PATH, PYTHONDONTWRITEBYTECODE and three variables that macOS or the numeric libraries set themselves (KMP_DUPLICATE_LIB_OK, KMP_INIT_AT_FORK, LC_CTYPE, __CF_USER_TEXT_ENCODING). No credential is present.
- No model file of any kind is loaded. The paper's figure raster is read with Pillow only to digitize published values.

## Pinned inputs

| Input | sha256 | Where |
|---|---|---|
| AttributedQA `ratings.zip` (repository main at `01f114b203ac98e9374471d26dba5e5e07f93409`) | `ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4` | `<workspace>/cache/attributed-qa/ratings.zip`; the extractor refuses any other hash |
| RTR-10 development slice, 3,610 rows | `e91b4976f0324c464c0879eb2537c0bb5003de0461798043d09cb9e1965021ce` | `data/dev/rtr10.csv`, with `data/dev/rtr10.manifest.json` |
| Figure 2 embedded raster | `40fa0dd9cf3b53a2e61e5cd6a09ea24478e64dd113b4301656d2306c627544f4` | `private/figures/figure2.png` (paper figure, kept private) |
| Its AttributedQA row, rows 939 to 1822 | `3d1c97fff0c6195083355bac0b36994b12b811550369a5a81e5bcf09c147ac67` | `private/figures/figure2-attributedqa-row.png` |
| Digitized published values | `c81214ba04ca4b32a7e5c1de57d7a10669ffa20a22e2e84b5ef54ed1ee78593f` | `results/baseline/published-figure2-attributedqa.json` |
| Paper, arXiv 2406.04291v2 | `9fab73121e60b8c2635a123c82189f52c7f3d4b5f282dc457c2939ad84e4955d` | `private/papers/2406.04291v2.pdf` |

## Preflight

- Imports of numpy, scipy, ppi_py, statsmodels, scikit-learn, numba and pandas succeed inside the sandbox; gdown is not importable.
- `ppi_py`'s own `tests/test_mean.py` (from the stage 3 clone, run against the installed wheel with `--import-mode=importlib`): 5 passed and 3 failed. `test_ppi_mean_elem` raises TypeError because it passes `lambd_optim_mode` while the functions take `lam_optim_mode`, as stage 3 predicted from reading. `test_conformal_mean_ci` fails on `np.infty`, which NumPy 2 removed. `test_ppi_mean_multid` fails its coverage assertion in a 5-dimensional case; the test is unseeded. None of the three is on the 1-d mean path used here, and `test_ppi_mean_ci` and `test_classical_mean_ci` passed. Running the same file from inside the clone fails at import instead, because the clone's `__init__.py` imports `ptd`, which needs tqdm.
- This package's tests (`tests/`, synthetic data only): 38 passed. They check that the StratPPI code equals `ppi_py`'s PPI++ inside a stratum to 1e-12 on 20 random cases and exactly with one stratum, the divisor variant, the allocation and stratum rules, and the paper's Figure 1 simulation against closed-form widths (within 3 percent at n = 100 and n = 1,000, with coverage within 0.05 of the nominal 0.90 over 300 trials), plus smoke runs of both runners and of the rule that picks the published form.

## Fit to the budget

- The baseline is 20 values of n times 1,000 trials for classical and PPI++ in two pools and for six StratPPI draw sets, 280,000 intervals in all; it took 124.3 s of wall time on one core (receipt `results/baseline/receipts/run-001.json.gz`). The discriminating-power check, 38,000 intervals with a 500-resample bootstrap, took 22.9 s. Both ran as one job in the heavy-job queue, which they waited 29 minutes to enter; an earlier submission of the baseline alone waited 55 minutes and was cancelled before it started (`results/baseline/logs/`).
- Disk: 382 MB for the environment, 0.3 MB for the slice, and a few MB of results. The package stays far below the 3 GB limit.
- Not feasible here and not attempted: the Seahorse, Galaxy and Chatbot Arena panels (unreleased scores, or a scored file with no license), as GAP.md records.
