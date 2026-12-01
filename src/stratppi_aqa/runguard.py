"""Seal check and write-once outputs for the sealed scripts (PROTOCOL.md, Methods).

The seal is the toolkit's results/freeze.json. When the toolkit is present (PRT_TOOLKIT, or
../../toolkit from the package root) its prt.integrity.check_seal does the check; on a fresh
extraction without the toolkit the same comparison of sha256 digests runs here.
"""
import hashlib
import json
import os
import sys


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _toolkit_check(root, seal_rel):
    toolkit = os.environ.get("PRT_TOOLKIT") or os.path.join(root, "..", "..", "toolkit")
    if not os.path.isfile(os.path.join(toolkit, "prt", "integrity.py")):
        return None
    sys.path.insert(0, os.path.abspath(toolkit))
    try:
        from prt import integrity
    finally:
        sys.path.pop(0)
    return integrity.check_seal(root, seal_rel)


def local_check(root, seal_rel):
    with open(os.path.join(root, seal_rel)) as f:
        record = json.load(f)
    changed = []
    for rel, digest in record["files"].items():
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            changed.append(f"missing: {rel}")
        elif sha256(path) != digest:
            changed.append(f"changed: {rel}")
    return changed


def check_seal(root, seal_rel, required):
    """Return (problems, info). Any problem means the sealed script must not start."""
    path = os.path.join(root, seal_rel)
    if not os.path.isfile(path):
        return [f"no seal at {seal_rel}"], None
    with open(path) as f:
        record = json.load(f)
    problems = [f"not covered by the seal: {rel}" for rel in required if rel not in record.get("files", {})]
    found = _toolkit_check(root, seal_rel)
    checker = "prt.integrity.check_seal" if found is not None else "stratppi_aqa.runguard.local_check"
    problems += found if found is not None else local_check(root, seal_rel)
    info = {"seal": seal_rel, "seal_sha256": sha256(path), "label": record.get("label"),
            "sealed_at": record.get("sealed_at"), "checker": checker}
    return problems, info


def require_seal(root, seal_rel, required):
    problems, info = check_seal(root, seal_rel, required)
    if problems:
        sys.exit("refusing to start, the seal check failed:\n  " + "\n  ".join(problems))
    return info


def new_dir(path):
    """Create an output directory that must not exist yet; first outputs are never overwritten."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    try:
        os.mkdir(path)
    except FileExistsError:
        sys.exit(f"{path} exists; outputs are never overwritten, use a new directory")
