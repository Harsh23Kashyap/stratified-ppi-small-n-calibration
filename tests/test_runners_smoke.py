"""End-to-end smoke runs of the runners on a synthetic slice, so the real runs cannot fail on plumbing."""
import csv
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def synthetic_slice(path, seed=0):
    rng = np.random.default_rng(seed)
    f = rng.beta(3, 1, size=3610)
    labeled = set(rng.choice(3610, 1000, replace=False).tolist())
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source_row", "question", "answer", "human_rating", "nli_score"])
        for i in range(3610):
            rating = ("Y" if rng.random() < f[i] else "N") if i in labeled else "-"
            w.writerow([i, f"q{i}", f"a{i}", rating, f"{f[i]:.8f}"])


def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", script), *args],
                          capture_output=True, text=True, cwd=ROOT)


def test_baseline_runner(tmp_path):
    slice_path = tmp_path / "slice.csv"
    synthetic_slice(slice_path)
    out = tmp_path / "run"
    proc = run("run_baseline.py", "--slice", str(slice_path), "--out", str(out), "--trials", "3")
    assert proc.returncode == 0, proc.stderr
    comparison = json.load(open(out / "comparison.json"))
    assert set(comparison) == {"P", "V-pool", "V-min2", "V-ddof1", "V-noclip"}
    again = run("run_baseline.py", "--slice", str(slice_path), "--out", str(out), "--trials", "3")
    assert again.returncode != 0


def test_dev_runner(tmp_path):
    slice_path = tmp_path / "slice.csv"
    synthetic_slice(slice_path, seed=1)
    out = tmp_path / "dev"
    proc = run("run_dev_check.py", "--slice", str(slice_path), "--out", str(out), "--trials", "20", "--bootstrap", "20")
    assert proc.returncode == 0, proc.stderr
    summary = json.load(open(out / "summary.json"))
    assert "arms" in summary and "checks" in summary


def test_select_form(tmp_path):
    def comparison(passing, deviations):
        return {c: {"within_tolerance": c in passing,
                    "checks": [{"deviation": deviations.get(c, 5.0)}, {"method": "ordering", "ok": True}]}
                for c in ("P", "V-pool", "V-min2", "V-ddof1", "V-noclip")}

    cases = [({"P", "V-min2"}, {}, ""), ({"V-min2", "V-ddof1"}, {"V-min2": 2.5, "V-ddof1": 1.0}, "--ddof 1 --minimum 2"),
             (set(), {}, ""), ({"V-noclip"}, {}, "--no-clip")]
    for i, (passing, devs, expected) in enumerate(cases):
        path = tmp_path / f"c{i}.json"
        path.write_text(json.dumps(comparison(passing, devs)))
        proc = run("select_form.py", str(path))
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip() == expected
