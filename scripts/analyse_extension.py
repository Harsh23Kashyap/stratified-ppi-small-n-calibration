"""Analyse a finished extension run (PROTOCOL.md, Analysis plan) from its raw trials and the slices.

Writes per_system.json (every arm's metrics on every system) and cohort.json (the primary
endpoint, the supporting conditions, the remedies, the Holm family and the descriptive tables).
"""
import argparse
import csv
import gzip
import json
import os
import sys
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from stratppi_aqa import analysis, data, runguard  # noqa: E402

SEED = 4291
BOOT = 1000
COHORT_BOOT = 10000
SMOKE_BOOT = 20
SMOKE_COHORT_BOOT = 200
MIN_VALID = 15
REQUIRED = ["PROTOCOL.md", "scripts/analyse_extension.py", "environment/uv.lock"] + [
    f"src/stratppi_aqa/{m}.py" for m in ("__init__", "analysis", "data", "runguard")]
SCHEME_ARM = {"proportional": "strat_prop", "heuristic": "strat_heur"}
VARIANTS = (("", "pub_est", "pub_half"), ("_clip", "clip_est", "clip_half"),
            ("_welch", "pub_est", "welch_half"), ("_floor", "pub_est", "floor_half"))
ARM_CODES = {a: i for i, a in enumerate(["classical", "ppi++"] + [s + v[0] for s in ("strat_prop", "strat_heur") for v in VARIANTS])}


def key(arm, k, n):
    return f"{arm}|K={k}|n={n}"


def rng_for(*k):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(SEED, spawn_key=k)))


def resolve(path):
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def groups(path, n_key_fields):
    """Yield (key fields, column arrays) for each contiguous draw set of a trials file."""
    with gzip.open(path, "rt", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        current, rows = None, []
        for row in reader:
            k = tuple(row[:n_key_fields])
            if k != current and rows:
                yield current, header, rows
                rows = []
            current = k
            rows.append(row)
        if rows:
            yield current, header, rows


def column(header, rows, name):
    i = header.index(name)
    return np.array([float(r[i]) if r[i] != "" else np.nan for r in rows])


def check_trials(rows, header, trials, label):
    t = [int(r[header.index("trial")]) for r in rows]
    if t != list(range(trials)):
        sys.exit(f"{label}: trial indices are not 0..{trials - 1} in order")


def per_system_metrics(run, config, truth, boot):
    out = {s: {"role": rec["role"], "family": rec["family"], "truth": truth[s], "arms": {}, "paired": {}}
           for s, rec in config["systems"].items()}
    trials = config["trials"]
    seen = set()
    for (system, n), header, rows in groups(os.path.join(run, "srs_trials.csv.gz"), 2):
        check_trials(rows, header, trials, f"{system} SRS n={n}")
        seen.add(("srs", system, int(n)))
        for arm, prefix in (("classical", "classical"), ("ppi++", "ppipp")):
            m, _ = analysis.arm_metrics(column(header, rows, f"{prefix}_est"), column(header, rows, f"{prefix}_half"), truth[system],
                                        boot, rng_for(9, zlib.crc32(system.encode()), ARM_CODES[arm], 0, int(n)))
            out[system]["arms"][key(arm, "-", n)] = m
    for (system, scheme, k, n), header, rows in groups(os.path.join(run, "strat_trials.csv.gz"), 4):
        label = f"{system} {scheme} K={k} n={n}"
        check_trials(rows, header, trials, label)
        seen.add((scheme, system, int(k), int(n)))
        alloc = config["systems"][system]["allocations"][f"{scheme}|K={k}|n={n}"]["labeled"]
        present = ~np.isnan(column(header, rows, "welch_half"))
        if (min(alloc) >= 2 and not present.all()) or (min(alloc) < 2 and present.any()):
            sys.exit(f"{label}: the Welch column does not match the allocation")
        pub_est, pub_half = column(header, rows, "pub_est"), column(header, rows, "pub_half")
        base = SCHEME_ARM[scheme]
        covered = {}
        for suffix, est_col, half_col in VARIANTS:
            arm = base + suffix
            hw = column(header, rows, half_col)
            if np.all(np.isnan(hw)):
                continue
            m, cov = analysis.arm_metrics(column(header, rows, est_col), hw, truth[system], boot,
                                          rng_for(9, zlib.crc32(system.encode()), ARM_CODES[arm], int(k), int(n)))
            m["mean_zero_strata"] = float(column(header, rows, "zero_strata").mean())
            out[system]["arms"][key(arm, k, n)] = m
            covered[suffix] = cov
        if np.any(column(header, rows, "floor_half") < pub_half):
            sys.exit(f"{label}: a floor interval is narrower than the published one")
        for suffix in ("_clip", "_welch", "_floor"):
            if suffix in covered:
                b = int(np.sum(covered[suffix] & ~covered[""]))
                c = int(np.sum(~covered[suffix] & covered[""]))
                out[system]["paired"][f"{base}{suffix} vs {base}|K={k}|n={n}"] = {
                    "remedy_only": b, "published_only": c, "p_mcnemar": analysis.mcnemar_exact(b, c),
                    "below_floor": b + c < analysis.DISCORDANT_FLOOR}
    expected = {("srs", s, n) for s in config["systems"] for n in config["n_grid"]}
    expected |= {(sch, s, k, n) for s in config["systems"] for sch, k, n in config["stratified_sets"]
                 if k not in config["systems"][s]["invalid_K"]}
    if seen != expected:
        sys.exit(f"draw sets missing or extra: {sorted(map(str, expected ^ seen))[:10]}")
    return out


def summary(values):
    v = np.asarray(list(values), dtype=float)
    mean, se, lo, hi = analysis.mean_ci(v, 0.95)
    return {"mean": float(mean), "se": float(se), "ci95": [float(lo), float(hi)], "systems": len(v)}


def cohort_report(per, config, cohort_boot):
    names = sorted(s for s, rec in per.items() if rec["role"] == "cohort")
    dev = [s for s, rec in per.items() if rec["role"] == "development"]

    def get(arm, k, n, metric, systems=names):
        out = {}
        for s in systems:
            m = per[s]["arms"].get(key(arm, k, n))
            if m is not None and m.get(metric) is not None:
                out[s] = m[metric]
        return out

    def gap(n, systems=names):
        a, b = get("ppi++", "-", n, "calibration_ratio", systems), get("strat_prop", 10, n, "calibration_ratio", systems)
        sa, sb = get("ppi++", "-", n, "calibration_ratio_boot_se", systems), get("strat_prop", 10, n, "calibration_ratio_boot_se", systems)
        valid = [s for s in systems if s in a and s in b]
        return valid, {s: a[s] - b[s] for s in valid}, {s: float(np.hypot(sa[s], sb[s])) for s in valid}

    def classified(n):
        valid, d, se = gap(n)
        if len(valid) < 2:
            return {"n": n, "classification": "inconclusive", "valid_systems": len(valid), "per_system": d}
        label, st = analysis.classify_gap(np.array([d[s] for s in valid]))
        label = str(label) if len(valid) >= MIN_VALID else "inconclusive"
        return {"n": n, "classification": label, "valid_systems": len(valid), "mean": float(st["mean"]), "se": float(st["se"]),
                "ci95": [float(x) for x in st["ci95"]], "ci90": [float(x) for x in st["ci90"]],
                "mc_only_se": float(np.sqrt(np.sum(np.square(list(se.values())))) / len(valid)), "per_system": d, "per_system_mc_se": se}

    primary = classified(50)
    valid, d, _ = gap(50)
    if "mean" in primary:
        fam = np.array([per[s]["family"] for s in valid])
        vals = np.array([d[s] for s in valid])
        primary["family_bootstrap_ci95"] = list(analysis.cluster_bootstrap_ci(vals, fam, cohort_boot, rng_for(10, 1)))
        primary["leave_one_family_out"] = analysis.leave_one_group_out(vals, fam)
        primary["mc_only_ci95"] = [primary["mean"] - analysis.Z * primary["mc_only_se"], primary["mean"] + analysis.Z * primary["mc_only_se"]]
    if dev:
        _, dd, dse = gap(50, dev)
        primary["development_system"] = {s: {"gap": dd[s], "mc_se": dse[s]} for s in dd}
        primary["mean_with_development_system"] = float(np.mean(list(d.values()) + list(dd.values())))
    by_n = {str(n): classified(n) for n in config["n_grid"]}

    ratio50 = summary(get("strat_prop", 10, 50, "calibration_ratio").values())
    cov50 = summary(get("strat_prop", 10, 50, "coverage").values())
    tv50 = summary(get("strat_prop", 10, 50, "true_variance_coverage").values())
    small = {str(n): abs(by_n[str(n)].get("mean", np.inf)) <= analysis.RATIO_MARGIN for n in config["n_grid"]}
    cond = {
        "a_ratio_at_most_0.90": {**ratio50, "met": ratio50["mean"] <= 0.90},
        "b_coverage_at_most_0.93": {**cov50, "met": cov50["mean"] <= 0.93},
        "c_gap_within_0.03_at_n500": {"mean": by_n["500"].get("mean"), "ci95": by_n["500"].get("ci95"), "met": small["500"]},
        "d_true_variance_coverage_at_least_0.94": {**tv50, "met": tv50["mean"] >= 0.94},
        "f_coverage_within_1.5_points": {**cov50, "met": cov50["mean"] >= 0.95 - analysis.COVERAGE_MARGIN},
        "g_gap_within_0.03_at_every_n": {"per_n": small, "met": all(small.values())},
    }
    met = {k[0]: v["met"] for k, v in cond.items()}
    if met["b"] and not met["d"]:
        answer = "centering problem"
    elif primary["classification"] == "above target" and met["a"] and met["b"] and met["c"] and met["d"]:
        answer = "variance artifact"
    elif primary["classification"] == "tie" and met["f"] and met["g"]:
        answer = "real precision"
    else:
        answer = "inconclusive"

    remedies = {}
    for base in ("strat_prop", "strat_heur"):
        for n in (50, 75):
            kc = min(10, n // 10)
            cls_rmse, cls_w = get("classical", "-", n, "rmse"), get("classical", "-", n, "mean_width")
            pub_rmse, pub_w = get(base, 10, n, "rmse"), get(base, 10, n, "mean_width")
            ppi_w = get("ppi++", "-", n, "mean_width")
            for name, arm, k in (("k_cap", base, kc), ("welch", base + "_welch", 10), ("floor", base + "_floor", 10)):
                cov, rmse, w = get(arm, k, n, "coverage"), get(arm, k, n, "rmse"), get(arm, k, n, "mean_width")
                common = [s for s in names if s in cov and s in cls_rmse and s in pub_rmse and s in ppi_w]
                if len(common) < 2:
                    remedies[f"{base}|{name}|n={n}"] = {"arm": key(arm, k, n), "systems": len(common), "note": "not computed on enough systems"}
                    continue
                rng = rng_for(10, 2, ARM_CODES[arm], k, n)
                g = analysis.retained_share([cls_rmse[s] for s in common], [rmse[s] for s in common], [pub_rmse[s] for s in common], cohort_boot, rng)
                h = analysis.retained_share([cls_w[s] for s in common], [w[s] for s in common], [pub_w[s] for s in common], cohort_boot, rng)
                c = summary(cov[s] for s in common)
                restores = c["mean"] >= 0.95 - analysis.COVERAGE_MARGIN
                keeps = g["share"] is not None and g["share"] >= 2 / 3
                remedies[f"{base}|{name}|n={n}"] = {
                    "arm": key(arm, k, n), "coverage": c, "rmse_gain_retained": g, "width_gain_retained": h,
                    "width_relative_to_ppi++": float(np.mean([w[s] / ppi_w[s] for s in common])),
                    "restores_coverage": restores, "keeps_two_thirds_of_rmse_gain": keeps, "deployable": restores and keeps}
    deployable = [k for k, v in remedies.items() if k.startswith("strat_prop|") and k.endswith("n=50") and v.get("deployable")]

    def diff(a, b):
        return {s: a[s] - b[s] for s in names if s in a and s in b}

    family_tests = [
        ("H1", "calibration ratio, heuristic minus proportional, n = 50, K = 10", -1,
         diff(get("strat_heur", 10, 50, "calibration_ratio"), get("strat_prop", 10, 50, "calibration_ratio")), None),
        ("H2", "calibration ratio, K = 2 minus K = 20, proportional, n = 100", 1,
         diff(get("strat_prop", 2, 100, "calibration_ratio"), get("strat_prop", 20, 100, "calibration_ratio")), None),
        ("H3", "coverage, K cap (K = 5) minus published (K = 10), proportional, n = 50", 1,
         diff(get("strat_prop", 5, 50, "coverage"), get("strat_prop", 10, 50, "coverage")), None),
        ("H4", "coverage, Welch remedy minus published, proportional, n = 50, K = 10, paired", 1,
         diff(get("strat_prop_welch", 10, 50, "coverage"), get("strat_prop", 10, 50, "coverage")), "strat_prop_welch vs strat_prop|K=10|n=50"),
        ("H5", "coverage, floor remedy minus published, proportional, n = 50, K = 10, paired", 1,
         diff(get("strat_prop_floor", 10, 50, "coverage"), get("strat_prop", 10, 50, "coverage")), "strat_prop_floor vs strat_prop|K=10|n=50"),
    ]
    pvals = [analysis.t_test_p(list(v.values())) if len(v) >= 2 else 1.0 for _, _, _, v, _ in family_tests]
    adjusted = analysis.holm(pvals)
    holm_rows = []
    for (hid, text, sign, v, paired), p, padj in zip(family_tests, pvals, adjusted):
        row = {"id": hid, "test": text, "predicted_sign": sign, **summary(v.values()), "p": p, "p_holm": float(padj)}
        row["supported"] = bool(padj < 0.05 and np.sign(row["mean"]) == sign)
        if paired:
            below = sum(1 for s in names if per[s]["paired"].get(paired, {}).get("below_floor", True))
            row["systems_below_discordant_floor"] = below
            if below > len(names) // 3:
                row["supported"] = False
                row["status"] = "inconclusive: more than a third of the systems are below the discordant-pair floor"
        holm_rows.append(row)

    arm_keys = sorted({k for s in names for k in per[s]["arms"]})
    metrics = ("mean_width", "rmse", "bias", "coverage", "calibration_ratio", "true_variance_coverage", "mean_zero_strata")
    by_arm = {}
    for k in arm_keys:
        arm, kk, nn = k.split("|")
        row = {}
        for metric in metrics:
            v = get(arm, kk[2:], nn[2:], metric)
            if v:
                row[metric] = float(np.mean(list(v.values())))
        row["systems"] = len(get(arm, kk[2:], nn[2:], "coverage"))
        by_arm[k] = row
    reductions = {}
    for n in config["n_grid"]:
        cw, cr = get("classical", "-", n, "mean_width"), get("classical", "-", n, "rmse")
        pw, pr = get("ppi++", "-", n, "mean_width"), get("ppi++", "-", n, "rmse")
        for arm, k in (("ppi++", "-"), ("strat_prop", 10), ("strat_heur", 10)):
            w, r = get(arm, k, n, "mean_width"), get(arm, k, n, "rmse")
            common = [s for s in names if s in w and s in cw]
            row = {"width_reduction_vs_classical": float(np.mean([100 * (1 - w[s] / cw[s]) for s in common])),
                   "rmse_reduction_vs_classical": float(np.mean([100 * (1 - r[s] / cr[s]) for s in common]))}
            if arm != "ppi++":
                row["width_reduction_vs_ppi++"] = float(np.mean([100 * (1 - w[s] / pw[s]) for s in common]))
                row["rmse_reduction_vs_ppi++"] = float(np.mean([100 * (1 - r[s] / pr[s]) for s in common]))
            reductions[key(arm, k, n)] = row
    sweep = {k: get("strat_prop", k, 100, "calibration_ratio") for k in (2, 5, 10, 20)}
    falling = sum(1 for s in names if all(s in sweep[k] for k in sweep) and sweep[2][s] > sweep[5][s] > sweep[10][s] > sweep[20][s])
    shortfall = {s: 0.95 - v for s, v in get("strat_heur", 10, 50, "coverage").items()}
    ranked = sorted(shortfall, key=lambda s: -shortfall[s])

    return {
        "protocol_run": config["mode"] == "protocol", "mode": config["mode"], "trials": config["trials"],
        "cohort": names, "development": dev, "primary": primary, "gap_by_n": by_n, "conditions": cond, "answer": answer,
        "remedies": remedies, "deployable_remedies_n50": deployable, "holm_family": holm_rows,
        "descriptive": {"by_arm": by_arm, "reductions": reductions,
                        "k_sweep_n100": {"mean_ratio": {str(k): float(np.mean(list(v.values()))) for k, v in sweep.items()},
                                         "systems_falling_at_every_step": falling},
                        "heuristic_shortfall_n50": {"per_system": shortfall,
                                                    "rank_of_autoais_reranked": {s: ranked.index(s) + 1 for s in ranked if "auto_ais" in s}}},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seal", default="results/freeze.json")
    args = ap.parse_args()
    seal = runguard.require_seal(ROOT, args.seal, REQUIRED)
    run = resolve(args.run)
    with open(os.path.join(run, "config.json")) as f:
        config = json.load(f)
    with open(os.path.join(run, "progress.jsonl")) as f:
        last = [json.loads(line) for line in f if line.strip()][-1]
    if not last.get("finished"):
        sys.exit("the run did not finish; analyse a finished run directory")
    if config["seal"]["seal_sha256"] != seal["seal_sha256"]:
        sys.exit("the run was made under a different seal")
    truth = {}
    for s, rec in config["systems"].items():
        path = resolve(rec["slice"])
        if runguard.sha256(path) != rec["slice_sha256"]:
            sys.exit(f"slice of {s} changed since the run")
        y, _ = data.load_slice(path)
        truth[s] = float(np.mean(y[~np.isnan(y)]))
        if truth[s] != rec["truth"]:
            sys.exit(f"target of {s} differs from the run's config")
    smoke = config["mode"] != "protocol"
    per = per_system_metrics(run, config, truth, SMOKE_BOOT if smoke else BOOT)
    report = cohort_report(per, config, SMOKE_COHORT_BOOT if smoke else COHORT_BOOT)
    report["run"] = args.run
    report["seal"] = seal
    out = resolve(args.out)
    runguard.new_dir(out)
    for name, obj in (("per_system.json", per), ("cohort.json", report)):
        with open(os.path.join(out, name), "x") as f:
            json.dump(obj, f, indent=1)
            f.write("\n")
    print(json.dumps({"mode": report["mode"], "primary": report["primary"]["classification"], "answer": report["answer"]}))


if __name__ == "__main__":
    main()
