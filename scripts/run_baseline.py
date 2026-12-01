"""Reproduce the widths of Figure 2's AttributedQA row on the RTR-10 development slice.

Configurations and the tolerance are fixed in BASELINE_FIDELITY.md. Writes a new run directory
and refuses to reuse an existing one.
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import platform
import sys
import time
from importlib.metadata import version

import numpy as np
import scipy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from stratppi_aqa import data, designs, estimators  # noqa: E402

N_GRID = list(range(50, 526, 25))
K = 10
ALPHA = 0.05
SEED = 4291
POOL_EXTRA = {"pool3000": 2000, "pool3610": None}
CONFIGS = {
    "P": {"pool": "pool3000", "minimum": 1, "ddof": 0, "clip": True},
    "V-pool": {"pool": "pool3610", "minimum": 1, "ddof": 0, "clip": True},
    "V-min2": {"pool": "pool3000", "minimum": 2, "ddof": 0, "clip": True},
    "V-ddof1": {"pool": "pool3000", "minimum": 2, "ddof": 1, "clip": True},
    "V-noclip": {"pool": "pool3000", "minimum": 1, "ddof": 0, "clip": False},
}
SCHEMES = {"stratppi_prop": ("proportional", 1), "stratppi_heur": ("heuristic", 2)}
POOL_CODE = {"pool3000": 3000, "pool3610": 3610}
TOL_POINTS = 3.0
TOL_CLASSICAL_REL = 0.03


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rng_for(n, design_code, pool, minimum):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(SEED, spawn_key=(n, design_code, POOL_CODE[pool], minimum))))


def summarise(widths, classical_widths):
    widths = np.asarray(widths)
    red = 100 * (classical_widths - widths) / classical_widths
    return {
        "mean_width": float(widths.mean()), "sd_width": float(widths.std(ddof=1)),
        "reduction_mean_per_trial": float(red.mean()), "reduction_se": float(red.std(ddof=1) / np.sqrt(len(red))),
        "reduction_q16": float(np.quantile(red, 0.16)), "reduction_q84": float(np.quantile(red, 0.84)),
        "reduction_ratio_of_means": float(100 * (1 - widths.mean() / classical_widths.mean())),
    }


def compare(summary, published):
    pub_red = published["panels"]["reduction"]["series"]
    pub_cls = published["panels"]["width"]["series"]["classical"]
    verdicts = {}
    for cfg, spec in CONFIGS.items():
        pool = spec["pool"]
        checks, worst = [], {}
        cls_ok = True
        for n in N_GRID:
            got = summary[pool]["classical"][str(n)]["mean_width"]
            ref = pub_cls[str(n)]
            rel = (got - ref) / ref
            cls_ok &= abs(rel) <= TOL_CLASSICAL_REL
            checks.append({"method": "classical_width", "n": n, "ours": got, "published": ref, "relative_error": rel, "ok": abs(rel) <= TOL_CLASSICAL_REL})
        red_ok, order_ok = True, True
        for n in N_GRID:
            ours = {}
            for method in ("ppi++", "stratppi_prop", "stratppi_heur"):
                src = summary[pool]["ppi++"] if method == "ppi++" else summary[cfg][method]
                got = src[str(n)]["reduction_mean_per_trial"]
                ref = pub_red[method][str(n)]
                dev = got - ref
                ours[method] = got
                ok = abs(dev) <= TOL_POINTS
                red_ok &= ok
                if abs(dev) > abs(worst.get(method, {}).get("deviation", 0.0)):
                    worst[method] = {"n": n, "deviation": dev}
                checks.append({"method": method, "n": n, "ours": got, "published": ref, "deviation": dev, "ok": ok})
            ordered = ours["stratppi_heur"] > ours["stratppi_prop"] > ours["ppi++"] > 0
            order_ok &= ordered
            checks.append({"method": "ordering", "n": n, "ok": bool(ordered)})
        verdicts[cfg] = {"classical_width_within_tolerance": bool(cls_ok), "reductions_within_tolerance": bool(red_ok),
                         "ordering_kept": bool(order_ok), "within_tolerance": bool(cls_ok and red_ok and order_ok),
                         "largest_deviation": worst, "checks": checks}
    return verdicts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slice", default="data/dev/rtr10.csv")
    ap.add_argument("--published", default="results/baseline/published-figure2-attributedqa.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--trials", type=int, default=1000)
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    os.mkdir(args.out)
    started = time.time()
    progress = open(os.path.join(args.out, "progress.jsonl"), "x")

    y_all, f_all = data.load_slice(args.slice)
    pools = {}
    for pool, extra in POOL_EXTRA.items():
        idx = data.pool_indices(y_all, extra, SEED)
        pools[pool] = {"index": idx, "design": designs.PaperDesign(y_all[idx], f_all[idx], K)}

    config_record = {
        "slice": args.slice, "slice_sha256": sha256(args.slice), "published": args.published,
        "published_sha256": sha256(args.published), "trials": args.trials, "n_grid": N_GRID, "K": K,
        "alpha": ALPHA, "seed": SEED, "configs": CONFIGS, "tolerance_points": TOL_POINTS,
        "tolerance_classical_relative": TOL_CLASSICAL_REL,
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                     "ppi-python": version("ppi-python")},
        "pools": {}, "allocations": {},
    }
    for pool, rec in pools.items():
        d = rec["design"]
        config_record["pools"][pool] = {
            "rows": int(len(rec["index"])), "labeled_rows": int(len(d.labeled)),
            "row_index_sha256": hashlib.sha256(rec["index"].astype(np.int64).tobytes()).hexdigest(),
            "cuts": d.cuts.tolist(), "weights": d.weights.tolist(), "labeled_per_stratum": d.capacity.tolist(),
            "heuristic_sigma": d.sigma.tolist(),
        }

    trials_path = os.path.join(args.out, "trials.csv.gz")
    raw = open(trials_path, "xb")
    gz = gzip.GzipFile(fileobj=raw, mode="wb", mtime=0)
    out = csv.writer(_TextSink(gz))
    out.writerow(["config", "method", "n", "trial", "estimate", "width", "zero_variance_strata"])

    widths = {}
    for n in N_GRID:
        for pool, rec in pools.items():
            d = rec["design"]
            rng = rng_for(n, 0, pool, 0)
            cls, ppp = [], []
            for t in range(args.trials):
                c, p = d.srs_trial(rng, n, ALPHA)
                cls.append(c.width)
                ppp.append(p.width)
                out.writerow([pool, "classical", n, t, f"{c.estimate:.10g}", f"{c.width:.10g}", ""])
                out.writerow([pool, "ppi++", n, t, f"{p.estimate:.10g}", f"{p.width:.10g}", ""])
            widths[(pool, "classical", n)] = np.array(cls)
            widths[(pool, "ppi++", n)] = np.array(ppp)
        groups = {}
        for cfg, spec in CONFIGS.items():
            groups.setdefault((spec["pool"], spec["minimum"]), []).append(cfg)
        for (pool, minimum), cfgs in groups.items():
            d = pools[pool]["design"]
            for method, (scheme, code) in SCHEMES.items():
                alloc = d.allocation(n, scheme, minimum)
                config_record["allocations"].setdefault(f"{pool}/min{minimum}/{scheme}", {})[str(n)] = alloc.tolist()
                rng = rng_for(n, code, pool, minimum)
                per_cfg = {cfg: [] for cfg in cfgs}
                for t in range(args.trials):
                    ys, fs, fus = d.stratified_sample(rng, alloc)
                    zero = sum(1 for yk in ys if np.all(yk == yk[0]))
                    for cfg in cfgs:
                        spec = CONFIGS[cfg]
                        iv, _ = estimators.stratppi(ys, fs, fus, d.weights, ALPHA, ddof=spec["ddof"], clip=spec["clip"])
                        per_cfg[cfg].append(iv.width)
                        out.writerow([cfg, method, n, t, f"{iv.estimate:.10g}", f"{iv.width:.10g}", zero])
                for cfg in cfgs:
                    widths[(cfg, method, n)] = np.array(per_cfg[cfg])
        progress.write(json.dumps({"n": n, "done": True, "elapsed_s": round(time.time() - started, 2)}) + "\n")
        progress.flush()
    gz.close()
    raw.close()

    summary = {}
    for (name, method, n), w in widths.items():
        pool = name if name in POOL_EXTRA else CONFIGS[name]["pool"]
        summary.setdefault(name, {}).setdefault(method, {})[str(n)] = summarise(w, widths[(pool, "classical", n)])

    published = json.load(open(args.published))
    verdicts = compare(summary, published)
    for name, obj in (("config.json", config_record), ("summary.json", summary), ("comparison.json", verdicts)):
        with open(os.path.join(args.out, name), "x") as f:
            json.dump(obj, f, indent=1)
            f.write("\n")
    progress.write(json.dumps({"finished": True, "elapsed_s": round(time.time() - started, 2)}) + "\n")
    progress.close()
    print(json.dumps({cfg: {k: v for k, v in rec.items() if k != "checks"} for cfg, rec in verdicts.items()}, indent=1))


class _TextSink:
    def __init__(self, binary):
        self.binary = binary

    def write(self, text):
        self.binary.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
