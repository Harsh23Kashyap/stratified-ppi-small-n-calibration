"""Compare the clean rerun with the first outputs under PROTOCOL.md, Rerun tolerance (same machine and lockfile).

Run from the package root after the rerun has finished:

    environment/.venv/bin/python validate/compare_rerun.py --out results/rerun.json

Exact rules: slices, manifest and both trial files byte for byte; per_system.json byte for byte;
config.json equal except out, cohort_dir, cohort_manifest.path and each cohort system's slice
path; cohort.json equal except run; progress.jsonl equal except elapsed_s. Receipt timings and
stdout timing lines are excluded.
"""
import argparse
import gzip
import json
import os
import re
import sys

import common as C

FIRST = {"cohort": "data/cohort", "run": "results/extension/run-001", "analysis": "results/extension/analysis-001",
         "receipts": "results/extension/receipts"}
RERUN = {"cohort": "data/cohort-rerun", "run": "results/rerun/run-001", "analysis": "results/rerun/analysis-001",
         "receipts": "results/rerun/receipts"}
WRAP = ("/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' /usr/bin/env -i HOME=/tmp "
        "PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX=/var/empty")
PY = "environment/rerun/.venv/bin/python"
COMMANDS = [
    "TMPDIR=<package>/results/rerun/tmp UV_PYTHON=/opt/homebrew/bin/python3.13 UV_PYTHON_DOWNLOADS=never "
    "UV_PROJECT_ENVIRONMENT=<package>/environment/rerun/.venv uv sync --frozen --no-build --no-cache --project environment",
    f"{WRAP} {PY} scripts/run_with_receipt.py --receipt results/rerun/receipts/extract-001.json.gz "
    "--input ../../cache/attributed-qa/ratings.zip --output data/cohort-rerun -- "
    f"{PY} scripts/extract_cohort.py --zip ../../cache/attributed-qa/ratings.zip --out-dir data/cohort-rerun",
    f"cd ../../toolkit && python3 -m prt heavy -- {WRAP} /bin/sh -c 'cd ../projects/stratified-ppi-llm-judge-evaluation && "
    f"{PY} scripts/run_with_receipt.py --receipt results/rerun/receipts/run-001.json.gz --input PROTOCOL.md "
    "--input results/freeze.json --input data/cohort-rerun/manifest.json --input data/dev/rtr10.csv "
    f"--output results/rerun/run-001 -- {PY} scripts/run_extension.py --out results/rerun/run-001 --cohort-dir data/cohort-rerun && "
    f"{PY} scripts/run_with_receipt.py --receipt results/rerun/receipts/analysis-001.json.gz "
    "--input results/rerun/run-001/config.json --input results/rerun/run-001/srs_trials.csv.gz "
    "--input results/rerun/run-001/strat_trials.csv.gz --output results/rerun/analysis-001 -- "
    f"{PY} scripts/analyse_extension.py --run results/rerun/run-001 --out results/rerun/analysis-001'",
    "environment/.venv/bin/python validate/compare_rerun.py --out results/rerun.json",
]
EXCLUDED = ["progress.jsonl elapsed_s", "receipt seconds", "receipt stdout and stderr timing lines",
            "receipt cmd, input and output paths (they name the rerun directories)",
            "config.json out, cohort_dir, cohort_manifest.path and each cohort system's slice (paths)",
            "cohort.json run (path)"]


def leaves(obj, prefix=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from leaves(v, f"{prefix}.{k}" if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from leaves(v, f"{prefix}[{i}]")
    else:
        yield prefix, obj


def json_diff(a, b, allowed):
    """Paths where two JSON documents differ, split into allowed ones (path rule) and the rest."""
    la, lb = dict(leaves(a)), dict(leaves(b))
    diff = sorted(p for p in set(la) | set(lb) if la.get(p, "<missing>") != lb.get(p, "<missing>"))
    ok = [p for p in diff if any(re.fullmatch(rule, p) for rule in allowed)]
    return ok, [p for p in diff if p not in ok], la, lb


def path_swapped(first, rerun):
    return isinstance(first, str) and isinstance(rerun, str) and (
        first.replace(FIRST["cohort"], RERUN["cohort"]).replace(FIRST["run"], RERUN["run"]) == rerun)


def installed(venv):
    site = os.path.join(C.path(venv), "lib", "python3.13", "site-packages")
    return sorted(d[:-len(".dist-info")] for d in os.listdir(site) if d.endswith(".dist-info"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out_path = C.path(a.out)
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {a.out}")
    compared, differences, notes = [], [], {}

    first_files = sorted(os.listdir(C.path(FIRST["cohort"])))
    rerun_files = sorted(os.listdir(C.path(RERUN["cohort"])))
    compared.append(f"{FIRST['cohort']}/ file list")
    if first_files != rerun_files:
        differences.append(f"cohort file lists differ: {sorted(set(first_files) ^ set(rerun_files))}")
    for name in first_files:
        rel_a, rel_b = f"{FIRST['cohort']}/{name}", f"{RERUN['cohort']}/{name}"
        compared.append(f"{rel_a} (bytes)")
        if name in rerun_files and C.sha256_file(rel_a) != C.sha256_file(rel_b):
            differences.append(f"{rel_b} differs from {rel_a}")

    for name in ("srs_trials.csv.gz", "strat_trials.csv.gz"):
        rel_a, rel_b = f"{FIRST['run']}/{name}", f"{RERUN['run']}/{name}"
        compared.append(f"{rel_a} (bytes)")
        ha, hb = C.sha256_file(rel_a), C.sha256_file(rel_b)
        notes[name] = {"first": ha, "rerun": hb}
        if ha != hb:
            differences.append(f"{rel_b} differs from {rel_a}")

    rel_a, rel_b = f"{FIRST['analysis']}/per_system.json", f"{RERUN['analysis']}/per_system.json"
    compared.append(f"{rel_a} (bytes)")
    notes["per_system.json"] = {"first": C.sha256_file(rel_a), "rerun": C.sha256_file(rel_b)}
    if notes["per_system.json"]["first"] != notes["per_system.json"]["rerun"]:
        differences.append(f"{rel_b} differs from {rel_a}")

    cfg_a, cfg_b = C.load_json(f"{FIRST['run']}/config.json"), C.load_json(f"{RERUN['run']}/config.json")
    cohort_names = [s for s, v in cfg_a["systems"].items() if v.get("role") == "cohort"]
    allowed = [r"out", r"cohort_dir", r"cohort_manifest\.path"] + [rf"systems\.{re.escape(s)}\.slice" for s in cohort_names]
    ok, bad, la, lb = json_diff(cfg_a, cfg_b, allowed)
    compared.append(f"{FIRST['run']}/config.json (every field)")
    notes["config_paths_that_differ"] = ok
    differences += [f"config.json {p}: {la.get(p)!r} then {lb.get(p)!r}" for p in bad]
    differences += [f"config.json {p}: {la.get(p)!r} then {lb.get(p)!r} is not the directory swap"
                    for p in ok if not path_swapped(la.get(p), lb.get(p))]

    co_a, co_b = C.load_json(f"{FIRST['analysis']}/cohort.json"), C.load_json(f"{RERUN['analysis']}/cohort.json")
    ok, bad, la, lb = json_diff(co_a, co_b, [r"run"])
    compared.append(f"{FIRST['analysis']}/cohort.json (every field)")
    notes["cohort_paths_that_differ"] = ok
    differences += [f"cohort.json {p}: {la.get(p)!r} then {lb.get(p)!r}" for p in bad]
    if ok and not path_swapped(la.get("run"), lb.get("run")):
        differences.append("cohort.json run is not the directory swap")
    notes["primary"] = {"first": co_a["primary"]["classification"], "rerun": co_b["primary"]["classification"],
                        "first_mean": co_a["primary"]["mean"], "rerun_mean": co_b["primary"]["mean"],
                        "answer_first": co_a["answer"], "answer_rerun": co_b["answer"]}

    def progress(rel):
        with open(C.path(rel), encoding="utf-8") as f:
            return [{k: v for k, v in json.loads(l).items() if k != "elapsed_s"} for l in f if l.strip()]

    compared.append(f"{FIRST['run']}/progress.jsonl (every field but elapsed_s)")
    if progress(f"{FIRST['run']}/progress.jsonl") != progress(f"{RERUN['run']}/progress.jsonl"):
        differences.append("progress.jsonl differs apart from timings")

    receipts = {}
    for name in ("extract-001", "run-001", "analysis-001"):
        r = C.load_receipt(f"{RERUN['receipts']}/{name}.json.gz")
        files = {**r.get("input_sha256", {}), **r.get("output_sha256", {})}
        stale = [p for p, d in files.items() if C.sha256_file(p) != d]
        receipts[name] = {"returncode": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                          "files_hashed": len(files), "hash_mismatch": stale}
        compared.append(f"{RERUN['receipts']}/{name}.json.gz (return code, timeout, hashes)")
        if r["returncode"] != 0 or r["timed_out"] or stale:
            differences.append(f"receipt {name}: return code {r['returncode']}, timed out {r['timed_out']}, stale {stale}")
        first = C.load_receipt(f"{FIRST['receipts']}/{name}.json.gz")
        strip = lambda s: re.sub(r"done at [0-9.]+ s", "done at <t> s", s)
        compared.append(f"{FIRST['receipts']}/{name}.json.gz stdout (timings removed)")
        if strip(first["stdout"]) != strip(r["stdout"]):
            differences.append(f"receipt {name}: stdout differs apart from timings")

    env_first, env_rerun = installed("environment/.venv"), installed("environment/rerun/.venv")
    compared.append("installed distributions of environment/.venv and environment/rerun/.venv (names and versions)")
    if env_first != env_rerun:
        differences.append(f"installed sets differ: {sorted(set(env_first) ^ set(env_rerun))}")
    with open(C.path("results/rerun/logs/env-sync.log"), encoding="utf-8") as f:
        sync_log = f.read()
    sync_ok = "--no-cache" in sync_log and "Installed 25 packages" in sync_log and "exit=0" in sync_log
    compared.append("results/rerun/logs/env-sync.log (no-cache install of 25 packages, exit 0)")
    if not sync_ok:
        differences.append("the environment log does not show a no-cache install of 25 packages with exit 0")

    record = {
        "label": "clean rerun",
        "environment": ("fresh virtual environment environment/rerun/.venv built from environment/uv.lock with uv 0.11.31 "
                        "sync --frozen --no-build --no-cache (25 wheels downloaded from PyPI, no uv cache read or written); "
                        "every step with PYTHONDONTWRITEBYTECODE=1 and PYTHONPYCACHEPREFIX=/var/empty, so no Python bytecode "
                        "was read or written; network denied by sandbox-exec; empty environment by env -i; a fresh cohort "
                        "extraction into data/cohort-rerun; same machine and lockfile as the first run"),
        "commands": COMMANDS,
        "compared": compared,
        "excluded_fields": EXCLUDED,
        "tolerances": {"rule": "same machine and lockfile, so exact (PROTOCOL.md, Rerun tolerance)",
                       "bytes": "slices, manifest, srs_trials.csv.gz, strat_trials.csv.gz, per_system.json",
                       "fields": "config.json and cohort.json equal except the excluded path fields"},
        "matched": not differences,
        "differences": differences,
        "hashes": notes,
        "receipts": receipts,
        "installed": env_rerun,
        "validation_carries_over": ("The rerun's trial files and per_system.json are byte-identical to the first outputs, "
                                    "so results/extension-validation.json applies to them unchanged."
                                    if not differences else "not applicable: the rerun differs"),
    }
    with open(out_path, "x", encoding="utf-8") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": record["matched"], "differences": differences[:10], "compared": len(compared)}, indent=1))
    return 0 if record["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
