"""Stage 7 discriminating-power check on the RTR-10 development slice (plan in results/dev/README.md).

Population: the system's labeled rows; target: their mean human label. Labeled rows and the
3,000 - n unlabeled scores are drawn with replacement (inside each stratum for StratPPI).
Writes a new run directory and refuses to reuse an existing one.
"""
import argparse
import gzip
import hashlib
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from stratppi_aqa import data, designs, estimators  # noqa: E402

ALPHA = 0.05
SEED = 4291
N_GRID = [50, 100, 200, 500]
K_MAIN = 10
K_SWEEP = [2, 5, 10, 20]
K_SWEEP_N = 100
UNLABELED_TOTAL = 3000
MIN_SE_RATIO_FOR_POWER = 0.05 / 3


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rng_for(*key):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(SEED, spawn_key=(7,) + key)))


def metrics(est, width, truth, z, boot, rng):
    est, width = np.asarray(est), np.asarray(width)
    err = est - truth
    rmse = float(np.sqrt(np.mean(err ** 2)))
    covered = np.abs(err) <= width / 2
    sd = float(est.std(ddof=1))
    idx = rng.integers(0, len(est), size=(boot, len(est)))
    ratio_boot = width[idx].mean(axis=1) / (2 * z * np.sqrt(np.mean(err[idx] ** 2, axis=1)))
    return {
        "trials": int(len(est)), "mean_width": float(width.mean()), "rmse": rmse, "bias": float(err.mean()),
        "sd_estimate": sd, "coverage": float(covered.mean()),
        "coverage_mc_se": float(np.sqrt(covered.mean() * (1 - covered.mean()) / len(est))),
        "calibration_ratio": float(width.mean() / (2 * z * rmse)), "calibration_ratio_boot_se": float(ratio_boot.std(ddof=1)),
        "true_variance_coverage": float(np.mean(np.abs(err) <= z * sd)),
    }, ratio_boot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slice", default="data/dev/rtr10.csv")
    ap.add_argument("--out", required=True)
    ap.add_argument("--trials", type=int, default=2000)
    ap.add_argument("--bootstrap", type=int, default=500)
    ap.add_argument("--ddof", type=int, default=0)
    ap.add_argument("--minimum", type=int, default=1)
    ap.add_argument("--no-clip", action="store_true")
    args = ap.parse_args()
    clip = not args.no_clip

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    os.mkdir(args.out)
    started = time.time()
    progress = open(os.path.join(args.out, "progress.jsonl"), "x")
    raw = open(os.path.join(args.out, "trials.csv.gz"), "xb")
    gz = gzip.GzipFile(fileobj=raw, mode="wb", mtime=0)

    def emit(row):
        gz.write((",".join(str(v) for v in row) + "\n").encode())

    emit(["arm", "K", "n", "trial", "estimate", "width"])
    y, f = data.load_slice(args.slice)
    z = estimators.z_value(ALPHA)
    pop = {k: designs.SuperpopulationDesign(y, f, k, UNLABELED_TOTAL) for k in K_SWEEP}
    truth = pop[K_MAIN].truth
    results = {}

    def stratified_arm(name, k, n, scheme, code):
        d = pop[k]
        alloc = d.allocation(n, scheme, args.minimum)
        ualloc = d.unlabeled_allocation(n)
        rng = rng_for(n, k, code)
        est, wid = [], []
        for t in range(args.trials):
            ys, fs, fus = d.stratified_sample(rng, alloc, ualloc)
            iv, _ = estimators.stratppi(ys, fs, fus, d.weights, ALPHA, ddof=args.ddof, clip=clip)
            est.append(iv.estimate)
            wid.append(iv.width)
            emit([name, k, n, t, f"{iv.estimate:.10g}", f"{iv.width:.10g}"])
        results[(name, k, n)] = (est, wid, alloc.tolist())

    for n in N_GRID:
        d = pop[K_MAIN]
        rng = rng_for(n, 0, 0)
        ce, cw, pe, pw = [], [], [], []
        for t in range(args.trials):
            yl, fl, fu = d.srs_sample(rng, n)
            c = estimators.classical(yl, ALPHA)
            p = estimators.ppi_plus_plus(yl, fl, fu, ALPHA)
            ce.append(c.estimate)
            cw.append(c.width)
            pe.append(p.estimate)
            pw.append(p.width)
            emit(["classical", "", n, t, f"{c.estimate:.10g}", f"{c.width:.10g}"])
            emit(["ppi++", "", n, t, f"{p.estimate:.10g}", f"{p.width:.10g}"])
        results[("classical", None, n)] = (ce, cw, None)
        results[("ppi++", None, n)] = (pe, pw, None)
        stratified_arm("stratppi_prop", K_MAIN, n, "proportional", 1)
        stratified_arm("stratppi_heur", K_MAIN, n, "heuristic", 2)
        progress.write(json.dumps({"n": n, "elapsed_s": round(time.time() - started, 2)}) + "\n")
        progress.flush()
    for k in K_SWEEP:
        if k != K_MAIN:
            stratified_arm("stratppi_prop", k, K_SWEEP_N, "proportional", 1)
    progress.write(json.dumps({"k_sweep": K_SWEEP, "elapsed_s": round(time.time() - started, 2)}) + "\n")
    gz.close()
    raw.close()

    boot_rng = rng_for(99, 99, 99)
    arms = {}
    for (name, k, n), (est, wid, alloc) in results.items():
        key = f"{name}|K={k if k is not None else '-'}|n={n}"
        arms[key], _ = metrics(est, wid, truth, z, args.bootstrap, boot_rng)
        arms[key]["allocation"] = alloc

    checks = {}
    for n in N_GRID:
        w = {a: arms[f"{a}|K={K_MAIN if a.startswith('strat') else '-'}|n={n}"]["mean_width"] for a in ("classical", "ppi++", "stratppi_prop", "stratppi_heur")}
        checks[f"width_order_n={n}"] = {"widths": w, "paper_order_kept": bool(w["classical"] > w["ppi++"] > w["stratppi_prop"] > w["stratppi_heur"]),
                                         "reduction_vs_classical": {a: 100 * (1 - w[a] / w["classical"]) for a in w if a != "classical"}}
        a, b = f"ppi++|K=-|n={n}", f"stratppi_prop|K={K_MAIN}|n={n}"
        diff = arms[a]["calibration_ratio"] - arms[b]["calibration_ratio"]
        se = float(np.sqrt(arms[a]["calibration_ratio_boot_se"] ** 2 + arms[b]["calibration_ratio_boot_se"] ** 2))
        checks[f"ratio_gap_ppi++_minus_prop_n={n}"] = {"difference": diff, "se": se, "se_small_enough_for_0.05": bool(se <= MIN_SE_RATIO_FOR_POWER)}
    sweep = {k: arms[f"stratppi_prop|K={k}|n={K_SWEEP_N}"]["calibration_ratio"] for k in K_SWEEP}
    checks["k_sweep_n=100_calibration_ratio"] = sweep
    prop50 = arms[f"stratppi_prop|K={K_MAIN}|n=50"]["calibration_ratio"]
    checks["ideas_rule_prop_ratio_above_0.95_at_n=50"] = {"ratio": prop50, "move_primary_endpoint_to_k_sweep": bool(prop50 > 0.95)}

    summary = {"slice": args.slice, "slice_sha256": sha256(args.slice), "truth": truth, "population_rows": int(len(pop[K_MAIN].y)),
               "alpha": ALPHA, "seed": SEED, "trials": args.trials, "bootstrap": args.bootstrap,
               "stratppi_form": {"ddof": args.ddof, "clip": clip, "minimum_labels_per_stratum": args.minimum},
               "unlabeled_total": UNLABELED_TOTAL, "weights_K10": pop[K_MAIN].weights.tolist(),
               "arms": arms, "checks": checks, "elapsed_s": round(time.time() - started, 2)}
    with open(os.path.join(args.out, "summary.json"), "x") as fh:
        json.dump(summary, fh, indent=1)
        fh.write("\n")
    progress.write(json.dumps({"finished": True, "elapsed_s": summary["elapsed_s"]}) + "\n")
    progress.close()
    print(json.dumps(checks, indent=1))


if __name__ == "__main__":
    main()
