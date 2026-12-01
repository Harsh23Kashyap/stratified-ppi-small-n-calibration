# Clean rerun (stage 11)

The rerun PROTOCOL.md describes under Rerun tolerance, into new directories. The first outputs in `data/cohort/` and `results/extension/` were not touched. The exact commands are in `results/rerun.json` under `commands`.

1. A fresh virtual environment, `environment/rerun/.venv`, built from `environment/uv.lock` with `uv sync --frozen --no-build --no-cache`: 25 wheels downloaded from PyPI, the same 25 distributions and versions as `environment/.venv` (`logs/env-sync.log`, 25 s). It was deleted after the comparison to free 378 MB; `results/rerun.json` lists what it held.
2. A fresh cohort extraction into `data/cohort-rerun/` (`receipts/extract-001.json.gz`, 1.1 s).
3. The run into `run-001/` and its analysis into `analysis-001/`, one job in the heavy-job queue (`logs/run-and-analysis-001.log`): queued 23:15:12 UTC on 30 Nov, started 00:36:44 UTC on 1 Dec, run 1,565.1 s, analysis 32.1 s, both return code 0.

The environment build needed the network to fetch the wheels. The extraction, run and analysis then ran with network denied (`sandbox-exec`), an empty environment (`env -i`), `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPYCACHEPREFIX=/var/empty`, so no Python bytecode was read or written.

Outcome, from `validate/compare_rerun.py` (`results/rerun.json`): matched, with no differences. The 18 slices and the manifest, both trial files and `per_system.json` are byte for byte the same as the first outputs. `config.json` differs only in `out`, `cohort_dir`, `cohort_manifest.path` and the 18 cohort slice paths, `cohort.json` only in `run`, and `progress.jsonl` only in `elapsed_s`. `logs/compare-controls.log` shows the comparator flagging four planted differences.
