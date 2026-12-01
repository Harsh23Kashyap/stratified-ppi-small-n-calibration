"""Cohort statistics of PROTOCOL.md (Primary endpoint, Analysis plan, Secondary measures) from per-system values."""
import numpy as np
from scipy import stats

import common as C

TARGET = 0.05
TIE = 0.03
COVERAGE_RESTORED = 0.935
KEEP_SHARE = 2 / 3
DISCORDANT_FLOOR = 50
MAX_BELOW_FLOOR = 6
MIN_SYSTEMS = 15
FAMILY_RESAMPLES = 10000
SYSTEM_RESAMPLES = 10000
# The validator's own seeds; the protocol's streams (10, 1) and (10, 2, ...) are not reused.
FAMILY_SEED = 31
REMEDY_SEED = 32
FIELDS = ("mean_width", "rmse", "bias", "coverage", "ratio")


def t_interval(values, level=0.95):
    v = np.asarray(values, dtype=float)
    m = len(v)
    mean = float(v.mean())
    se = float(v.std(ddof=1) / np.sqrt(m))
    q = float(stats.t.ppf(1 - (1 - level) / 2, m - 1))
    return mean, se, [mean - q * se, mean + q * se]


def classify(values):
    """Primary classification of a mean gap over systems."""
    v = [x for x in values if x is not None and np.isfinite(x)]
    if len(v) < MIN_SYSTEMS:
        return "inconclusive", {"systems": len(v)}
    mean, se, ci95 = t_interval(v, 0.95)
    _, _, ci90 = t_interval(v, 0.90)
    if mean >= TARGET and ci95[0] >= TIE:
        label = "above target"
    elif -TIE <= ci90[0] and ci90[1] <= TIE:
        label = "tie"
    elif ci95[1] <= -TIE:
        label = "opposite"
    else:
        label = "inconclusive"
    return label, {"mean": mean, "se": se, "ci95": ci95, "ci90": ci90, "systems": len(v)}


def ratio(ps, arm, k, n):
    m = ps.get((arm, k, n))
    return None if m is None else m["ratio"]


def gap(ps, n):
    a, b = ratio(ps, "ppipp", 0, n), ratio(ps, "strat_prop", C.K_MAIN, n)
    return None if a is None or b is None else a - b


def gap_se(ps, n, key="ratio_se_boot"):
    a, b = ps[("ppipp", 0, n)], ps[("strat_prop", C.K_MAIN, n)]
    return float(np.hypot(a[key], b[key]))


def family_bootstrap(d_by_system, seed=FAMILY_SEED, resamples=FAMILY_RESAMPLES):
    """Percentile 95 percent intervals of D-bar from resampling the 7 families with replacement.

    PROTOCOL.md does not say how a resample is averaged, so both readings are returned:
    pooled (mean over every system in the drawn families) and family means (mean of the drawn
    families' own means).
    """
    fams = sorted(C.FAMILY_MEMBERS)
    sums = np.array([sum(d_by_system[s] for s in C.FAMILY_MEMBERS[f]) for f in fams])
    sizes = np.array([len(C.FAMILY_MEMBERS[f]) for f in fams])
    means = sums / sizes
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed)))
    idx = rng.integers(0, len(fams), size=(resamples, len(fams)))
    pooled = sums[idx].sum(axis=1) / sizes[idx].sum(axis=1)
    fmeans = means[idx].mean(axis=1)
    return {"pooled": [float(np.percentile(pooled, 2.5)), float(np.percentile(pooled, 97.5))],
            "family_means": [float(np.percentile(fmeans, 2.5)), float(np.percentile(fmeans, 97.5))]}


def leave_one_family_out(d_by_system):
    return {fam: float(np.mean([d_by_system[s] for s in C.COHORT if s not in members]))
            for fam, members in C.FAMILY_MEMBERS.items()}


def holm(pvals):
    order = np.argsort(pvals, kind="stable")
    m = len(pvals)
    adj = np.empty(m)
    running = 0.0
    for rank, j in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[j]))
        adj[j] = running
    return adj


def one_sample_t(values):
    mean, se, ci95 = t_interval(values, 0.95)
    t = mean / se if se > 0 else (np.inf if mean != 0 else 0.0)
    p = float(2 * stats.t.sf(abs(t), len(values) - 1))
    return mean, se, ci95, float(t), p


def mcnemar(b, c):
    total = b + c
    if total == 0:
        return 1.0
    return float(min(1.0, 2 * stats.binom.cdf(min(b, c), total, 0.5)))


def discordance(cov_pub, cov_other):
    b = int((cov_other & ~cov_pub).sum())
    c = int((~cov_other & cov_pub).sum())
    return {"other_only": b, "published_only": c, "discordant": b + c, "p_exact": mcnemar(b, c),
            "below_floor": (b + c) < DISCORDANT_FLOOR}


def share_with_interval(num_by_system, den_by_system, seed, resamples=SYSTEM_RESAMPLES):
    num = np.asarray(num_by_system, dtype=float)
    den = np.asarray(den_by_system, dtype=float)
    share = float(num.mean() / den.mean())
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed)))
    idx = rng.integers(0, len(num), size=(resamples, len(num)))
    boot = num[idx].mean(axis=1) / den[idx].mean(axis=1)
    return share, [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]


def remedy_rows(per_system, scheme):
    prefix = C.SCHEME_PREFIX[scheme]
    seed_base = REMEDY_SEED if scheme == "proportional" else REMEDY_SEED + 100
    rows = {}
    for n in (50, 75):
        arms = {"k_cap": (1, prefix, C.k_cap(n)), "welch": (2, prefix + "_welch", C.K_MAIN),
                "floor": (3, prefix + "_floor", C.K_MAIN)}
        for name, (code, arm, k) in arms.items():
            key = f"{prefix}|{name}|n={n}"
            vals = [per_system[s].get((arm, k, n)) for s in C.COHORT]
            defined = sum(1 for v in vals if v is not None)
            if defined < MIN_SYSTEMS:
                rows[key] = {"arm": (arm, k, n), "systems": defined}
                continue
            keep = [s for s, v in zip(C.COHORT, vals) if v is not None]
            vals = [per_system[s][(arm, k, n)] for s in keep]
            pub = [per_system[s][(prefix, C.K_MAIN, n)] for s in keep]
            cl = [per_system[s][("classical", 0, n)] for s in keep]
            pp = [per_system[s][("ppipp", 0, n)] for s in keep]
            cov_mean, cov_se, cov_ci = t_interval([v["coverage"] for v in vals], 0.95)
            rmse_share, rmse_ci = share_with_interval(
                [c["rmse"] - v["rmse"] for c, v in zip(cl, vals)], [c["rmse"] - p["rmse"] for c, p in zip(cl, pub)],
                seed=(seed_base, 1, code, k, n))
            width_share, width_ci = share_with_interval(
                [c["mean_width"] - v["mean_width"] for c, v in zip(cl, vals)],
                [c["mean_width"] - p["mean_width"] for c, p in zip(cl, pub)], seed=(seed_base, 2, code, k, n))
            restores = cov_mean >= COVERAGE_RESTORED
            keeps = rmse_share >= KEEP_SHARE
            rows[key] = {
                "arm": (arm, k, n), "systems": defined, "coverage_mean": cov_mean, "coverage_se": cov_se,
                "coverage_ci95": cov_ci, "restores_coverage": bool(restores), "rmse_share": rmse_share,
                "rmse_share_ci95": rmse_ci, "keeps_precision": bool(keeps), "deployable": bool(restores and keeps),
                "width_share": width_share, "width_share_ci95": width_ci,
                "width_ratio_to_ppipp": float(np.mean([v["mean_width"] / p["mean_width"] for v, p in zip(vals, pp)])),
            }
    return rows


def condition(values, met):
    mean, se, ci95 = t_interval(values, 0.95)
    return {"mean": mean, "se": se, "ci95": ci95, "systems": len(values), "met": bool(met(mean))}


def cohort_analysis(per_system, coverage_by_set):
    """per_system: {system: {(arm, K, n): metrics}}; coverage_by_set: {(system, scheme, K, n): coverage vectors}."""
    out = {}
    ps = {s: per_system[s] for s in C.COHORT}
    r10 = per_system[C.DEV_SYSTEM]

    out["gap_by_n"] = {}
    for n in C.N_GRID:
        d = {s: gap(ps[s], n) for s in C.COHORT}
        lab, inf = classify(list(d.values()))
        se_s = {s: gap_se(ps[s], n) for s in C.COHORT}
        mc_se = float(np.sqrt(np.sum(np.square(list(se_s.values()))))) / len(C.COHORT)
        out["gap_by_n"][n] = {"classification": lab, **inf, "per_system": d, "per_system_mc_se": se_s,
                              "mc_only_se": mc_se}
    p = dict(out["gap_by_n"][50])
    p["mc_only_ci95"] = [p["mean"] - 1.96 * p["mc_only_se"], p["mean"] + 1.96 * p["mc_only_se"]]
    p["family_bootstrap_ci95"] = family_bootstrap(p["per_system"])
    p["leave_one_family_out"] = leave_one_family_out(p["per_system"])
    p["rtr10_gap"] = gap(r10, 50)
    p["rtr10_mc_se"] = gap_se(r10, 50)
    p["mean_with_rtr10"] = float(np.mean(list(p["per_system"].values()) + [p["rtr10_gap"]]))
    out["primary"] = p

    def field(arm, k, n, name):
        return [ps[s][(arm, k, n)][name] for s in C.COHORT]

    gaps_all = {n: out["gap_by_n"][n]["mean"] for n in C.N_GRID}
    cond = {
        "a": condition(field("strat_prop", 10, 50, "ratio"), lambda m: m <= 0.90),
        "b": condition(field("strat_prop", 10, 50, "coverage"), lambda m: m <= 0.93),
        "c": {"mean": gaps_all[500], "ci95": out["gap_by_n"][500]["ci95"], "met": abs(gaps_all[500]) <= 0.03},
        "f": condition(field("strat_prop", 10, 50, "coverage"), lambda m: m >= 0.935),
        "g": {"per_n": {n: abs(g) <= 0.03 for n, g in gaps_all.items()},
              "met": all(abs(g) <= 0.03 for g in gaps_all.values())},
        "d": condition(field("strat_prop", 10, 50, "tv_coverage"), lambda m: m >= 0.94),
    }
    out["conditions"] = cond
    label = p["classification"]
    if cond["b"]["met"] and not cond["d"]["met"]:
        ans = "centering problem"
    elif label == "above target" and cond["a"]["met"] and cond["b"]["met"] and cond["c"]["met"] and cond["d"]["met"]:
        ans = "variance artifact"
    elif label == "tie" and cond["f"]["met"] and cond["g"]["met"]:
        ans = "real precision"
    else:
        ans = "inconclusive"
    out["answer"] = ans

    out["remedies"] = {**remedy_rows(per_system, "proportional"), **remedy_rows(per_system, "heuristic")}
    out["deployable_n50"] = sorted(k for k, v in out["remedies"].items()
                                   if k.startswith("strat_prop|") and k.endswith("n=50") and v.get("deployable"))

    disc = {}
    for s in list(C.COHORT) + [C.DEV_SYSTEM]:
        for (scheme, k, n) in C.strat_sets():
            vec = coverage_by_set[(s, scheme, k, n)]
            for other in ("_welch", "_floor", "_clip"):
                if vec[other] is not None:
                    disc[(s, scheme, k, n, other)] = discordance(vec[""], vec[other])
    out["discordance"] = disc

    tests = {
        "H1": ([ratio(ps[s], "strat_heur", 10, 50) - ratio(ps[s], "strat_prop", 10, 50) for s in C.COHORT], -1, None),
        "H2": ([ratio(ps[s], "strat_prop", 2, 100) - ratio(ps[s], "strat_prop", 20, 100) for s in C.COHORT], 1, None),
        "H3": ([ps[s][("strat_prop", 5, 50)]["coverage"] - ps[s][("strat_prop", 10, 50)]["coverage"]
                for s in C.COHORT], 1, None),
        "H4": ([ps[s][("strat_prop_welch", 10, 50)]["coverage"] - ps[s][("strat_prop", 10, 50)]["coverage"]
                for s in C.COHORT], 1, "_welch"),
        "H5": ([ps[s][("strat_prop_floor", 10, 50)]["coverage"] - ps[s][("strat_prop", 10, 50)]["coverage"]
                for s in C.COHORT], 1, "_floor"),
    }
    names = list(tests)
    raw = [one_sample_t(tests[h][0]) for h in names]
    adj = holm(np.array([r[4] for r in raw]))
    holm_out = {}
    for h, (mean, se, ci95, t, pval), pa in zip(names, raw, adj):
        sign = tests[h][1]
        below = None
        if tests[h][2] is not None:
            below = sum(1 for s in C.COHORT if disc[(s, "proportional", 10, 50, tests[h][2])]["below_floor"])
        supported = bool(pa < 0.05 and np.sign(mean) == sign and (below is None or below <= MAX_BELOW_FLOOR))
        holm_out[h] = {"predicted_sign": sign, "mean": mean, "se": se, "ci95": ci95, "t": t, "p": pval,
                       "p_holm": float(pa), "systems": len(tests[h][0]), "systems_below_floor": below,
                       "supported": supported}
    out["holm"] = holm_out

    by_arm = {}
    keys = sorted({key for s in C.COHORT for key, m in ps[s].items() if m is not None})
    for key in keys:
        ms = [ps[s][key] for s in C.COHORT if ps[s].get(key) is not None]
        row = {f: float(np.mean([m[f] for m in ms])) for f in FIELDS + ("tv_coverage",)}
        row["systems"] = len(ms)
        by_arm[key] = row
    out["by_arm"] = by_arm

    red = {}
    for n in C.N_GRID:
        for arm, k in (("ppipp", 0), ("strat_prop", 10), ("strat_heur", 10)):
            row = {}
            for ref_arm, ref_k, tag in (("classical", 0, "classical"), ("ppipp", 0, "ppipp")):
                if arm == "ppipp" and tag == "ppipp":
                    continue
                for f, name in (("mean_width", "width"), ("rmse", "rmse")):
                    per = [100 * (1 - ps[s][(arm, k, n)][f] / ps[s][(ref_arm, ref_k, n)][f]) for s in C.COHORT]
                    pooled = 100 * (1 - np.mean([ps[s][(arm, k, n)][f] for s in C.COHORT])
                                    / np.mean([ps[s][(ref_arm, ref_k, n)][f] for s in C.COHORT]))
                    row[f"{name}_vs_{tag}"] = {"mean_of_system_pct": float(np.mean(per)), "pct_of_means": float(pooled)}
            red[(arm, k, n)] = row
    out["reductions"] = red

    sweep = {k: float(np.mean(field("strat_prop", k, C.K_SWEEP_N, "ratio"))) for k in C.K_SWEEP}
    falls = sum(1 for s in C.COHORT
                if all(ratio(ps[s], "strat_prop", a1, C.K_SWEEP_N) > ratio(ps[s], "strat_prop", a2, C.K_SWEEP_N)
                       for a1, a2 in zip(C.K_SWEEP, C.K_SWEEP[1:])))
    out["k_sweep_n100"] = {"mean_ratio": sweep, "systems_falling_every_step": falls}

    short = {s: 0.95 - ps[s][("strat_heur", 10, 50)]["coverage"] for s in C.COHORT}
    ranked = sorted(C.COHORT, key=lambda s: (-short[s], s))
    out["heuristic_shortfall_n50"] = {
        "per_system": short, "ranks": {s: ranked.index(s) + 1 for s in C.FAMILY_MEMBERS["AutoAIS-reranked"]}}
    return out
