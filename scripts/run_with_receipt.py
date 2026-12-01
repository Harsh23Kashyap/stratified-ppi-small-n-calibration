"""Run one command from the package root and keep a gzip receipt of it.

The receipt has the fields of the toolkit's run_with_receipt (cmd, cwd, returncode, timed_out,
seconds, stdout, stderr, input_sha256) plus output_sha256, with every path relative to the
package root so that no local path is stored. It refuses to overwrite an existing receipt.
"""
import argparse
import gzip
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def tree_hashes(rel_dir):
    out = {}
    for dirpath, _, files in os.walk(os.path.join(ROOT, rel_dir)):
        for name in sorted(files):
            path = os.path.join(dirpath, name)
            out[os.path.relpath(path, ROOT)] = sha256(path)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--receipt", required=True)
    ap.add_argument("--input", action="append", default=[])
    ap.add_argument("--output", action="append", default=[])
    ap.add_argument("--timeout", type=float, default=4 * 3600)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    cmd = args.cmd[1:] if args.cmd[:1] == ["--"] else args.cmd
    if os.path.abspath(os.getcwd()) != ROOT:
        sys.exit("run from the package root")
    receipt_path = os.path.join(ROOT, args.receipt)
    if os.path.exists(receipt_path):
        sys.exit(f"{args.receipt} exists; receipts are never overwritten")

    inputs = {p: sha256(os.path.join(ROOT, p)) for p in args.input}
    started = time.time()
    timed_out = False
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout)
        rc, out, err = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out, rc = True, None
        out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = exc.stderr.decode() if isinstance(exc.stderr, bytes) else (exc.stderr or "")
    seconds = round(time.time() - started, 3)
    outputs = {}
    for rel in args.output:
        if os.path.isdir(os.path.join(ROOT, rel)):
            outputs.update(tree_hashes(rel))
        elif os.path.exists(os.path.join(ROOT, rel)):
            outputs[rel] = sha256(os.path.join(ROOT, rel))
    receipt = {"cmd": cmd, "cwd": ".", "returncode": rc, "timed_out": timed_out, "seconds": seconds,
               "stdout": out.replace(ROOT, "<package>"), "stderr": err.replace(ROOT, "<package>"),
               "input_sha256": inputs, "output_sha256": outputs}
    os.makedirs(os.path.dirname(receipt_path), exist_ok=True)
    with open(receipt_path, "xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        gz.write(json.dumps(receipt).encode())
    sys.stdout.write(out)
    sys.stderr.write(err)
    print(f"receipt {args.receipt}: returncode {rc}, {seconds} s", file=sys.stderr)
    sys.exit(1 if rc is None else rc)


if __name__ == "__main__":
    main()
