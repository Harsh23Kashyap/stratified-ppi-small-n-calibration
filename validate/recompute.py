"""Per-system metrics recomputed from the stored trials and targets (PROTOCOL.md, Analysis plan, Method).

PROTOCOL.md writes the calibration ratio as mean width / (2 x 1.96 x RMSE) and the true-variance
interval as estimate +/- 1.96 sd, and does not fix the divisor of the sd. Both constants (the
literal 1.96 and the normal quantile z = 1.959964 that the intervals themselves use) and both
divisors are computed; `view` picks one reading, and the validator checks that every decision is
the same under all four.
"""
import numpy as np
from scipy.stats import norm

import common as C

Z = float(norm.ppf(1 - C.ALPHA / 2))
CONSTANTS = {"z": Z, "1.96": 1.96}
BOOT_RESAMPLES = 1000
# The validator's own seed for its bootstrap over trials; the protocol's stream (9, ...) is not reused.
BOOT_SEED = 20261201


def boot_index(trials=C.TRIALS, resamples=BOOT_RESAMPLES, seed=BOOT_SEED):
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed)))
    return rng.integers(0, trials, size=(resamples, trials), dtype=np.int32)


def delta_se_log_ratio(width, err2):
    """Delta-method s.e. of log(mean(width)) - 0.5 log(mean(err2)); multiply by the ratio for its s.e."""
    t = len(width)
    mw, m2 = width.mean(), err2.mean()
    if mw == 0 or m2 == 0:
        return float("nan")
    cov = np.cov(np.vstack([width, err2]), ddof=1)
    var_log = cov[0, 0] / (t * mw ** 2) + 0.25 * cov[1, 1] / (t * m2 ** 2) - cov[0, 1] / (t * mw * m2)
    return float(np.sqrt(max(var_log, 0.0)))


def metrics(est, half, theta, bidx=None):
    t = len(est)
    lower, upper = est - half, est + half
    covered = (lower <= theta) & (theta <= upper)
    near = int(((np.abs(lower - theta) < 1e-12) | (np.abs(upper - theta) < 1e-12)).sum())
    c = float(covered.mean())
    width = 2 * half
    err = est - theta
    err2 = err ** 2
    rmse = float(np.sqrt(err2.mean()))
    out = {
        "trials": t, "covered": int(covered.sum()), "coverage": c, "coverage_se": float(np.sqrt(c * (1 - c) / t)),
        "mean_width": float(width.mean()), "rmse": rmse, "bias": float(err.mean()),
        "sd": {0: float(est.std(ddof=0)), 1: float(est.std(ddof=1))}, "boundary_trials": near,
        # ratio_unit: mean width / (2 RMSE); the ratio under a constant c is ratio_unit / c.
        "ratio_unit": float(width.mean() / (2 * rmse)) if rmse > 0 else float("nan"),
        "log_ratio_se_delta": delta_se_log_ratio(width, err2),
    }
    out["tv_covered"] = {(name, d): int((np.abs(err) <= c_ * out["sd"][d]).sum())
                         for name, c_ in CONSTANTS.items() for d in (0, 1)}
    if bidx is not None:
        bw = width[bidx].mean(axis=1)
        be = err2[bidx].mean(axis=1)
        out["ratio_unit_se_boot"] = float((bw / (2 * np.sqrt(be))).std(ddof=1))
    return out


def view_one(m, const="z", ddof=1):
    """One reading of the metrics, with the field names the cohort statistics use."""
    if m is None:
        return None
    c = CONSTANTS[const]
    r = m["ratio_unit"] / c
    v = {k: m[k] for k in ("trials", "covered", "coverage", "coverage_se", "mean_width", "rmse", "bias", "boundary_trials")}
    v.update({"sd": m["sd"][ddof], "sd_other": m["sd"][1 - ddof], "ratio": r, "ratio_se_delta": r * m["log_ratio_se_delta"],
              "tv_covered": m["tv_covered"][(const, ddof)], "tv_coverage": m["tv_covered"][(const, ddof)] / m["trials"]})
    if "ratio_unit_se_boot" in m:
        v["ratio_se_boot"] = m["ratio_unit_se_boot"] / c
    if "zero_strata_mean" in m:
        v["zero_strata_mean"] = m["zero_strata_mean"]
    return v


def view(per_system, const="z", ddof=1):
    return {s: {k: view_one(m, const, ddof) for k, m in arms.items()} for s, arms in per_system.items()}


def system_metrics(srs_groups, strat_groups, truth, systems, bidx=None):
    """{system: {(arm, K, n): metrics}}; K is 0 for the two arms on simple random draws."""
    res = {}
    for s in systems:
        theta = truth[s]
        per = {}
        for n in C.N_GRID:
            g = srs_groups[(s, str(n))]
            for arm in C.SRS_ARMS:
                per[(arm, 0, n)] = metrics(g[f"{arm}_est"], g[f"{arm}_half"], theta, bidx)
        for scheme, k, n in C.strat_sets():
            g = strat_groups[(s, scheme, str(k), str(n))]
            prefix = C.SCHEME_PREFIX[scheme]
            zero = float(g["zero_strata"].mean())
            for suffix, (ecol, hcol) in C.STRAT_ARM_COLUMNS.items():
                half = g[hcol]
                if not np.isfinite(half).all():
                    per[(prefix + suffix, k, n)] = None
                    continue
                m = metrics(g[ecol], half, theta, bidx)
                m["zero_strata_mean"] = zero
                per[(prefix + suffix, k, n)] = m
        res[s] = per
    return res


def coverage_vectors(group, theta):
    """Per-trial coverage of the four stratified intervals of one draw set, for paired comparisons."""
    out = {}
    for suffix, (ecol, hcol) in C.STRAT_ARM_COLUMNS.items():
        est, half = group[ecol], group[hcol]
        if not np.isfinite(half).all():
            out[suffix] = None
            continue
        out[suffix] = ((est - half) <= theta) & (theta <= (est + half))
    return out
