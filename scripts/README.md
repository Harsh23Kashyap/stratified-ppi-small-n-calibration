# scripts

Every script runs from the package root with `environment/.venv/bin/python`, writes only new files and refuses to overwrite an existing output. `extract_cohort.py`, `run_extension.py` and `analyse_extension.py` also refuse to start unless every file listed in `results/freeze.json` is unchanged and the list includes the files they run on.

| Script | What it does | Output |
|---|---|---|
| `extract_dev_slice.py --zip <ratings.zip> --out-dir data/dev` | Checks the pinned sha256 of `ratings.zip` and keeps the RTR-10 rows only | `data/dev/rtr10.csv`, `data/dev/rtr10.manifest.json` |
| `digitize_figure2.py --out <json>` | Reads the published AttributedQA curves off the Figure 2 raster (needs the paper figure under `private/figures/`) | `results/baseline/published-figure2-attributedqa.json` |
| `run_baseline.py --slice data/dev/rtr10.csv --out results/baseline/run-NNN` | The width reproduction and its comparison with the published curves, for the configurations fixed in `BASELINE_FIDELITY.md` | `config.json`, `trials.csv.gz`, `summary.json`, `comparison.json`, `progress.jsonl` |
| `run_dev_check.py --slice data/dev/rtr10.csv --out results/dev/run-NNN` | The discriminating-power check planned in `results/dev/README.md` | `trials.csv.gz`, `summary.json`, `progress.jsonl` |
| `select_form.py results/baseline/run-NNN/comparison.json` | Picks the published form of StratPPI by the rule in BASELINE_FIDELITY.md and prints the matching `run_dev_check.py` arguments | stdout |
| `summarise_baseline.py --run results/baseline/run-NNN` | Prints the comparison with the published curves as markdown tables | stdout |
| `protocol_power.py` | Planning arithmetic for PROTOCOL.md: how often the primary decision rule calls each outcome on simulated cohorts | `results/protocol/power.json` |
| `extract_cohort.py --zip <ratings.zip> --out-dir data/cohort` | After the seal only: checks the seal and the pinned sha256, applies the cohort rule of PROTOCOL.md and writes one slice per cohort system | `data/cohort/*.csv`, `data/cohort/manifest.json` |
| `run_extension.py --out results/extension/run-NNN` | After the seal only: every arm of PROTOCOL.md on RTR-10 and the 18 cohort systems; raw trials, no metrics; `--smoke` runs 8 trials and marks the output | `config.json`, `srs_trials.csv.gz`, `strat_trials.csv.gz`, `progress.jsonl` |
| `analyse_extension.py --run results/extension/run-NNN --out results/extension/analysis-NNN` | The analysis plan of PROTOCOL.md from the raw trials and the slices | `per_system.json`, `cohort.json` |
| `run_with_receipt.py --receipt <path> --input <file> --output <dir> -- <command>` | Runs one command and keeps a gzip receipt: command, return code, time, stdout, stderr, input and output hashes, all paths relative to the package | `results/*/receipts/*.json.gz` |

The two runs, as executed in one job (inside the network-denied wrapper described in `environment/README.md`, through the one-heavy-job queue):

```
environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/baseline/receipts/run-001.json.gz --input data/dev/rtr10.csv --input results/baseline/published-figure2-attributedqa.json --output results/baseline/run-001 -- environment/.venv/bin/python scripts/run_baseline.py --slice data/dev/rtr10.csv --out results/baseline/run-001
FORM=$(environment/.venv/bin/python scripts/select_form.py results/baseline/run-001/comparison.json)
environment/.venv/bin/python scripts/run_with_receipt.py --receipt results/dev/receipts/run-001.json.gz --input data/dev/rtr10.csv --input results/baseline/run-001/comparison.json --output results/dev/run-001 -- environment/.venv/bin/python scripts/run_dev_check.py --slice data/dev/rtr10.csv --out results/dev/run-001 $FORM
```

`select_form.py` printed `--no-clip`, so the check ran the unclipped form.

To read a receipt: `python3 -c "import gzip, json, sys; print(json.dumps(json.load(gzip.open(sys.argv[1])), indent=1))" <receipt>`.

The stage 9 commands for the three sealed scripts, with the network-denied wrapper and the heavy-job queue, are under Unrun in `PROTOCOL.md`. `protocol_power.py` ran once before the seal: `environment/.venv/bin/python scripts/protocol_power.py`.
