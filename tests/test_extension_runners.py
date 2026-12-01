"""The sealed scripts in a temporary package tree: seal checks, write-once outputs and a smoke run end to end.

Each test copies scripts/ and src/ into tmp_path, writes synthetic data and its own freeze.json,
and runs the copies there. No AttributedQA data is read.
"""
import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile

import pytest

from stratppi_aqa import cohort, runguard

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = ("extract_cohort.py", "run_extension.py", "analyse_extension.py")
TOOLKIT = os.path.join(ROOT, "..", "..", "toolkit")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def make_tree(tmp_path, ratings_text, patch_ratings_hash=False):
    root = tmp_path / "pkg"
    (root / "scripts").mkdir(parents=True)
    for s in SCRIPTS:
        shutil.copy(os.path.join(ROOT, "scripts", s), root / "scripts" / s)
    shutil.copytree(os.path.join(ROOT, "src", "stratppi_aqa"), root / "src" / "stratppi_aqa",
                    ignore=shutil.ignore_patterns("__pycache__"))
    (root / "PROTOCOL.md").write_text("synthetic protocol for the runner tests\n")
    (root / "environment").mkdir()
    (root / "environment" / "uv.lock").write_text("synthetic lock\n")
    text = ratings_text()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("ratings.csv", text)
    (root / "ratings.zip").write_bytes(buf.getvalue())
    if patch_ratings_hash:
        path = root / "src" / "stratppi_aqa" / "cohort.py"
        path.write_text(path.read_text().replace(cohort.RATINGS_SHA256, sha256_bytes(buf.getvalue())))
    rows = cohort.read_ratings(io.StringIO(text))
    dev = root / "data" / "dev"
    dev.mkdir(parents=True)
    rec = cohort.write_slices(rows, ["RTR-10"], str(dev))["RTR-10"]
    os.rename(dev / rec["file"], dev / "rtr10.csv")
    return root, rows


def seal(root, skip=()):
    files = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ("__pycache__", "results", "cohort")]
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), root)
            if rel not in skip and not rel.endswith(".zip"):
                files[rel] = runguard.sha256(os.path.join(dirpath, name))
    path = root / "results" / "freeze.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"label": "protocol", "sealed_at": "test", "files": files}))
    return runguard.sha256(path)


def write_cohort(root, rows, seal_sha):
    out = root / "data" / "cohort"
    out.mkdir(parents=True)
    slices = cohort.write_slices(rows, cohort.select(rows), str(out))
    manifest = {"input": {"sha256": cohort.RATINGS_SHA256}, "seal": {"seal_sha256": seal_sha}, "systems": slices}
    (out / "manifest.json").write_text(json.dumps(manifest))


def run(root, script, *args):
    env = {k: v for k, v in os.environ.items() if k != "PRT_TOOLKIT"}
    return subprocess.run([sys.executable, str(root / "scripts" / script), *args], capture_output=True, text=True, cwd=root, env=env)


def test_runner_refuses_without_a_valid_seal(tmp_path, ratings_text):
    root, rows = make_tree(tmp_path, ratings_text)
    write_cohort(root, rows, "none")
    proc = run(root, "run_extension.py", "--smoke", "--out", "results/extension/smoke-001")
    assert proc.returncode != 0 and "no seal" in proc.stderr

    seal(root, skip={"scripts/run_extension.py"})
    proc = run(root, "run_extension.py", "--smoke", "--out", "results/extension/smoke-001")
    assert proc.returncode != 0 and "not covered by the seal: scripts/run_extension.py" in proc.stderr

    seal(root)
    (root / "PROTOCOL.md").write_text("edited after the seal\n")
    proc = run(root, "run_extension.py", "--smoke", "--out", "results/extension/smoke-001")
    assert proc.returncode != 0 and "changed: PROTOCOL.md" in proc.stderr
    assert not (root / "results" / "extension").exists()


def test_runner_refuses_a_cohort_that_does_not_match(tmp_path, ratings_text):
    root, rows = make_tree(tmp_path, ratings_text)
    write_cohort(root, rows, "another seal")
    seal(root)
    proc = run(root, "run_extension.py", "--smoke", "--out", "results/extension/smoke-001")
    assert proc.returncode != 0 and "different seal" in proc.stderr

    shutil.rmtree(root / "data" / "cohort")
    write_cohort(root, rows, seal(root))
    victim = next(p for p in (root / "data" / "cohort").iterdir() if p.suffix == ".csv")
    victim.write_text(victim.read_text().replace(",Y,", ",N,", 1))
    proc = run(root, "run_extension.py", "--smoke", "--out", "results/extension/smoke-001")
    assert proc.returncode != 0 and "does not match the manifest" in proc.stderr


def test_extract_run_and_analyse_end_to_end(tmp_path, ratings_text):
    root, _ = make_tree(tmp_path, ratings_text)
    seal(root)
    proc = run(root, "extract_cohort.py", "--zip", "ratings.zip")
    assert proc.returncode != 0 and "does not match the pinned" in proc.stderr

    root, _ = make_tree(tmp_path / "patched", ratings_text, patch_ratings_hash=True)
    seal(root)
    proc = run(root, "extract_cohort.py", "--zip", "ratings.zip")
    assert proc.returncode == 0, proc.stderr
    manifest = json.loads((root / "data" / "cohort" / "manifest.json").read_text())
    assert len(manifest["systems"]) == 18 and manifest["same_labeled_questions"] is True
    assert {rec["family"] for rec in manifest["systems"].values()} >= {"RTR/BM25", "Post/GTR", "AutoAIS-reranked"}
    assert run(root, "extract_cohort.py", "--zip", "ratings.zip").returncode != 0

    proc = run(root, "run_extension.py", "--smoke", "--out", "results/extension/smoke-001")
    assert proc.returncode == 0, proc.stderr
    out = root / "results" / "extension" / "smoke-001"
    config = json.loads((out / "config.json").read_text())
    assert config["mode"] == "smoke" and config["trials"] == 8 and len(config["systems"]) == 19
    with gzip.open(out / "srs_trials.csv.gz", "rt") as fh:
        assert sum(1 for _ in fh) == 1 + 19 * 7 * 8
    with gzip.open(out / "strat_trials.csv.gz", "rt") as fh:
        assert sum(1 for _ in fh) == 1 + 19 * 21 * 8
    assert json.loads((out / "progress.jsonl").read_text().splitlines()[-1])["finished"] is True
    again = run(root, "run_extension.py", "--smoke", "--out", "results/extension/smoke-001")
    assert again.returncode != 0 and "never overwritten" in again.stderr

    proc = run(root, "analyse_extension.py", "--run", "results/extension/smoke-001", "--out", "results/extension/smoke-analysis-001")
    assert proc.returncode == 0, proc.stderr
    report = json.loads((root / "results" / "extension" / "smoke-analysis-001" / "cohort.json").read_text())
    assert report["protocol_run"] is False and len(report["cohort"]) == 18 and report["development"] == ["RTR-10"]
    assert report["primary"]["classification"] in ("above target", "tie", "opposite", "inconclusive")
    assert [h["id"] for h in report["holm_family"]] == ["H1", "H2", "H3", "H4", "H5"]
    per = json.loads((root / "results" / "extension" / "smoke-analysis-001" / "per_system.json").read_text())
    assert "strat_prop_welch|K=10|n=50" in per["Post-1"]["arms"] and "strat_heur|K=5|n=50" in per["Post-1"]["arms"]
    assert run(root, "analyse_extension.py", "--run", "results/extension/smoke-001", "--out",
               "results/extension/smoke-analysis-001").returncode != 0

    unfinished = root / "results" / "extension" / "smoke-002"
    shutil.copytree(out, unfinished)
    lines = (unfinished / "progress.jsonl").read_text().splitlines()
    (unfinished / "progress.jsonl").write_text("\n".join(lines[:-1]) + "\n")
    proc = run(root, "analyse_extension.py", "--run", "results/extension/smoke-002", "--out", "results/extension/smoke-analysis-002")
    assert proc.returncode != 0 and "did not finish" in proc.stderr


@pytest.mark.skipif(not os.path.isfile(os.path.join(TOOLKIT, "prt", "integrity.py")), reason="toolkit not present")
def test_local_seal_check_agrees_with_the_toolkit(tmp_path, ratings_text):
    sys.path.insert(0, os.path.abspath(TOOLKIT))
    try:
        from prt import integrity
    finally:
        sys.path.pop(0)
    root, _ = make_tree(tmp_path, ratings_text)
    seal(root)
    states = []
    states.append((runguard.local_check(str(root), "results/freeze.json"), integrity.check_seal(str(root), "results/freeze.json")))
    (root / "PROTOCOL.md").write_text("edited\n")
    os.remove(root / "environment" / "uv.lock")
    states.append((runguard.local_check(str(root), "results/freeze.json"), integrity.check_seal(str(root), "results/freeze.json")))
    for local, toolkit in states:
        assert local == toolkit
    assert states[0][0] == [] and sorted(states[1][0]) == ["changed: PROTOCOL.md", "missing: environment/uv.lock"]
