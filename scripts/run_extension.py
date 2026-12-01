"""Stage 9 extension run (PROTOCOL.md, Methods) on the development system and the 18 cohort systems.

Population: a system's 1,000 human-labeled rows; target: their mean label. Each trial draws n
labeled rows and 3,000 - n unlabeled scores with replacement, inside each stratum for StratPPI.
Writes raw trials only; scripts/analyse_extension.py computes every metric from them.
"""
import argparse
import gzip
import json
import os
import platform
import sys
import time
import zlib
from importlib.metadata import version

import numpy as np
import scipy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from stratppi_aqa import cohort, data, designs, estimators, remedies, runguard  # noqa: E402

ALPHA = 0.05
SEED = 4291
TRIALS = 3000
SMOKE_TRIALS = 8
N_GRID = (50, 75, 100, 150, 200, 300, 500)
K_MAIN = 10
K_SWEEP = (2, 5, 20)
K_SWEEP_N = 100
UNLABELED_TOTAL = 3000
MINIMUM_LABELS = 1
SCHEME_CODE = {"proportional": 1, "heuristic": 2}
DEV_SLICE = "data/dev/rtr10.csv"
REQUIRED = ["PROTOCOL.md", "scripts/run_extension.py", "environment/uv.lock", DEV_SLICE] + [
    f"src/stratppi_aqa/{m}.py" for m in ("__init__", "cohort", "data", "designs", "estimators", "remedies", "runguard", "strata")]
SRS_HEADER = "system,n,trial,classical_est,classical_half,ppipp_est,ppipp_half\n"
STRAT_HEADER = "system,scheme,K,n,trial,pub_est,pub_half,clip_est,clip_half,welch_half,floor_half,zero_strata\n"


def k_cap(n):
    """The primary remedy: K = min(10, floor(n / 10)), fixed before sampling."""
    return min(K_MAIN, n // 10)


def stratified_sets():
    sets = []
    for scheme in ("proportional", "heuristic"):
        for n in N_GRID:
            sets.append((scheme, K_MAIN, n))
            if k_cap(n) < K_MAIN:
                sets.append((scheme, k_cap(n), n))
    return sets + [("proportional", k, K_SWEEP_N) for k in K_SWEEP]


def rng_for(*key):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(SEED, spawn_key=key)))


def system_code(name):
    return zlib.crc32(name.encode("utf-8"))


def fmt(x):
    return repr(float(x))


def half(iv):
    return (iv.upper - iv.lower) / 2


def resolve(path):
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def load_cohort(cohort_dir, seal):
    manifest_path = os.path.join(resolve(cohort_dir), "manifest.json")
    with open(manifest_path) as f:
        manifest = json.load(f)
    problems = []
    if manifest["input"]["sha256"] != cohort.RATINGS_SHA256:
        problems.append("the cohort manifest names a different ratings.zip")
    if manifest.get("seal", {}).get("seal_sha256") != seal["seal_sha256"]:
        problems.append("the cohort was extracted under a different seal")
    members = manifest["systems"]
    if len(members) != cohort.EXPECTED_SIZE or cohort.DEV_SYSTEM in members:
        problems.append(f"the manifest lists {len(members)} systems; the rule gives {cohort.EXPECTED_SIZE}, without {cohort.DEV_SYSTEM}")
    for name, rec in members.items():
        if "," in name:
            problems.append(f"system name {name!r} contains a comma")
        if runguard.sha256(os.path.join(resolve(cohort_dir), rec["file"])) != rec["sha256"]:
            problems.append(f"slice of {name} does not match the manifest")
    if problems:
        sys.exit("refusing to start:\n  " + "\n  ".join(problems))
    return manifest_path, members


def build_designs(y, f):
    built, invalid = {}, []
    for k in sorted({1, K_MAIN, *K_SWEEP, *(k_cap(n) for n in N_GRID)}):
        d = designs.SuperpopulationDesign(y, f, k, UNLABELED_TOTAL)
        if np.any(d.weights == 0):
            invalid.append(k)
        else:
            built[k] = d
    return built, invalid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cohort-dir", default="data/cohort")
    ap.add_argument("--seal", default="results/freeze.json")
    ap.add_argument("--smoke", action="store_true", help=f"{SMOKE_TRIALS} trials per draw set; the output is marked as not the protocol run")
    args = ap.parse_args()
    seal = runguard.require_seal(ROOT, args.seal, REQUIRED)
    trials = SMOKE_TRIALS if args.smoke else TRIALS
    manifest_path, members = load_cohort(args.cohort_dir, seal)

    systems = [(cohort.DEV_SYSTEM, DEV_SLICE, "development")]
    systems += [(name, os.path.join(args.cohort_dir, members[name]["file"]), "cohort") for name in sorted(members)]
    plan, record = {}, {}
    for name, rel, role in systems:
        y, f = data.load_slice(resolve(rel))
        labeled = int(np.sum(~np.isnan(y)))
        if labeled != cohort.LABELS_REQUIRED:
            sys.exit(f"{name} has {labeled} labeled rows, not {cohort.LABELS_REQUIRED}")
        built, invalid = build_designs(y, f)
        allocations = {}
        for scheme, k, n in stratified_sets():
            if k in built:
                allocations[f"{scheme}|K={k}|n={n}"] = {"labeled": built[k].allocation(n, scheme, MINIMUM_LABELS).tolist(),
                                                        "unlabeled": built[k].unlabeled_allocation(n).tolist()}
        plan[name] = built
        record[name] = {
            "role": role, "family": cohort.family(name), "slice": rel, "slice_sha256": runguard.sha256(resolve(rel)),
            "labeled_rows": labeled, "truth": float(np.nanmean(y)), "invalid_K": invalid,
            "strata": {str(k): {"cuts": d.cuts.tolist(), "weights": d.weights.tolist(),
                                "members": [len(m) for m in d.members], "heuristic_sigma": d.sigma.tolist()}
                       for k, d in built.items() if k != 1},
            "allocations": allocations,
        }

    out_dir = resolve(args.out)
    runguard.new_dir(out_dir)
    config = {
        "mode": "smoke" if args.smoke else "protocol", "protocol_sha256": runguard.sha256(os.path.join(ROOT, "PROTOCOL.md")),
        "seal": seal, "trials": trials, "alpha": ALPHA, "seed": SEED, "n_grid": list(N_GRID), "k_main": K_MAIN,
        "k_sweep": list(K_SWEEP), "k_sweep_n": K_SWEEP_N, "k_cap_rule": "min(10, floor(n / 10))",
        "unlabeled_total": UNLABELED_TOTAL, "minimum_labels_per_stratum": MINIMUM_LABELS,
        "stratified_sets": [list(s) for s in stratified_sets()],
        "rng": "PCG64(SeedSequence(4291, spawn_key=(8, crc32(system), scheme, K, n))); scheme 1 proportional, 2 heuristic, 0 with K 0 for the SRS draws",
        "cohort_manifest": {"path": os.path.relpath(manifest_path, ROOT), "sha256": runguard.sha256(manifest_path)},
        "out": args.out, "cohort_dir": args.cohort_dir,
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                     "ppi-python": version("ppi-python")},
        "systems": record,
    }
    with open(os.path.join(out_dir, "config.json"), "x") as f:
        json.dump(config, f, indent=1)
        f.write("\n")

    srs_raw = open(os.path.join(out_dir, "srs_trials.csv.gz"), "xb")
    strat_raw = open(os.path.join(out_dir, "strat_trials.csv.gz"), "xb")
    srs = gzip.GzipFile(fileobj=srs_raw, mode="wb", mtime=0)
    strat = gzip.GzipFile(fileobj=strat_raw, mode="wb", mtime=0)
    progress = open(os.path.join(out_dir, "progress.jsonl"), "x")
    srs.write(SRS_HEADER.encode())
    strat.write(STRAT_HEADER.encode())
    started = time.time()
    srs_rows = strat_rows = 0
    for name, _, role in systems:
        built, code = plan[name], system_code(name)
        for n in N_GRID:
            rng = rng_for(8, code, 0, 0, n)
            lines = []
            for t in range(trials):
                yl, fl, fu = built[1].srs_sample(rng, n)
                c = estimators.classical(yl, ALPHA)
                p = estimators.ppi_plus_plus(yl, fl, fu, ALPHA)
                values = (c.estimate, half(c), p.estimate, half(p))
                if not np.all(np.isfinite(values)):
                    raise RuntimeError(f"non-finite interval: {name} SRS n={n} trial {t}")
                lines.append(f"{name},{n},{t}," + ",".join(fmt(v) for v in values) + "\n")
            srs.write("".join(lines).encode())
            srs_rows += trials
        for scheme, k, n in stratified_sets():
            if k not in built:
                continue
            d = built[k]
            alloc = record[name]["allocations"][f"{scheme}|K={k}|n={n}"]
            labeled_alloc, unlabeled_alloc = np.array(alloc["labeled"]), np.array(alloc["unlabeled"])
            rng = rng_for(8, code, SCHEME_CODE[scheme], k, n)
            lines = []
            for t in range(trials):
                ys, fs, fus = d.stratified_sample(rng, labeled_alloc, unlabeled_alloc)
                pub, _ = estimators.stratppi(ys, fs, fus, d.weights, ALPHA, ddof=0, clip=False)
                clip, _ = estimators.stratppi(ys, fs, fus, d.weights, ALPHA, ddof=0, clip=True)
                rem = remedies.remedy_intervals(ys, fs, fus, d.weights, ALPHA)
                if rem["floor"].estimate != pub.estimate:
                    raise RuntimeError(f"remedy estimate differs from the published one: {name} {scheme} K={k} n={n} trial {t}")
                welch = rem["welch"]
                values = (pub.estimate, half(pub), clip.estimate, half(clip), half(rem["floor"])) + ((half(welch),) if welch else ())
                if not np.all(np.isfinite(values)):
                    raise RuntimeError(f"non-finite interval: {name} {scheme} K={k} n={n} trial {t}")
                zero = sum(1 for v in ys if np.all(v == v[0]))
                lines.append(f"{name},{scheme},{k},{n},{t},{fmt(pub.estimate)},{fmt(half(pub))},{fmt(clip.estimate)},"
                             f"{fmt(half(clip))},{fmt(half(welch)) if welch else ''},{fmt(half(rem['floor']))},{zero}\n")
            strat.write("".join(lines).encode())
            strat_rows += trials
        elapsed = round(time.time() - started, 2)
        progress.write(json.dumps({"system": name, "role": role, "elapsed_s": elapsed, "srs_rows": srs_rows, "strat_rows": strat_rows}) + "\n")
        progress.flush()
        print(f"{name}: done at {elapsed} s", flush=True)
    srs.close()
    strat.close()
    srs_raw.close()
    strat_raw.close()
    progress.write(json.dumps({"finished": True, "elapsed_s": round(time.time() - started, 2),
                               "srs_rows": srs_rows, "strat_rows": strat_rows}) + "\n")
    progress.close()


if __name__ == "__main__":
    main()
