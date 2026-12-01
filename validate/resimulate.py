"""Independent re-simulation of the design at n = 50 (PROTOCOL.md, Validation scope).

Own draws, own seeds and an own implementation of the published StratPPI interval (Algorithm 1
of the paper with Hessian 1, in the form PROTOCOL.md calls V-noclip) and of its two variance
remedies. Classical and PPI++ intervals call ppi_py 0.2.3, which is third-party code.
"""
import zlib

import numpy as np
from ppi_py import classical_mean_ci, ppi_mean_ci
from scipy import stats

import common as C
import design_rules as D
from recompute import Z as ZC, delta_se_log_ratio

RESIM_TRIALS = 2000
RESIM_N = 50
RESIM_SEED = 777
TOLERANCE_SE = 4.0
Z = float(stats.norm.ppf(1 - C.ALPHA / 2))


def strat_interval(ys, fs, us, weights, clip=False):
    """Vectorised over trials. ys, fs: per stratum (T, n_k) labels and scores; us: (T, N_k) scores."""
    t = ys[0].shape[0]
    est = np.zeros(t)
    v_pub = np.zeros(t)
    v_floor = np.zeros(t)
    welch_ok = all(y.shape[1] >= 2 for y in ys)
    welch_terms = []
    zero = np.zeros(t, dtype=int)
    for y, f, u, w in zip(ys, fs, us, weights):
        nk, big = y.shape[1], u.shape[1]
        cov = ((y - y.mean(1, keepdims=True)) * (f - f.mean(1, keepdims=True))).mean(1)
        var_all = np.concatenate([f, u], axis=1).var(1, ddof=1)
        lam = np.divide(cov, (1 + nk / big) * var_all, out=np.zeros(t), where=var_all > 0)
        if clip:
            lam = np.clip(lam, 0, 1)
        rect = y - lam[:, None] * f
        est += w * (lam * u.mean(1) + rect.mean(1))
        v_imp = lam ** 2 * u.var(1, ddof=0) / big
        v_rect = rect.var(1, ddof=0) / nk
        v_pub += w ** 2 * (v_imp + v_rect)
        p = (y.sum(1) + 1) / (nk + 2)
        v_floor += w ** 2 * (v_imp + np.maximum(rect.var(1, ddof=0), p * (1 - p)) / nk)
        if welch_ok:
            welch_terms.append((w ** 2 * lam ** 2 * u.var(1, ddof=1) / big, big - 1))
            welch_terms.append((w ** 2 * rect.var(1, ddof=1) / nk, nk - 1))
        zero += (y.min(1) == y.max(1)).astype(int)
    out = {"est": est, "half": Z * np.sqrt(v_pub), "floor_half": Z * np.sqrt(v_floor), "zero": zero}
    if welch_ok:
        total = sum(v for v, _ in welch_terms)
        denom = sum(v ** 2 / d for v, d in welch_terms)
        # When every variance term is zero (every stratum's labels agree and lambda is 0) the width is 0.
        df = np.divide(total ** 2, denom, out=np.ones(t), where=denom > 0)
        out["welch_half"] = np.where(total > 0, stats.t.ppf(1 - C.ALPHA / 2, df) * np.sqrt(total), 0.0)
    return out


def draw_strat(rng, y_pop, f_pop, labels, labeled, unlabeled, trials):
    ys, fs, us = [], [], []
    for j, (nk, big) in enumerate(zip(labeled, unlabeled)):
        members = np.flatnonzero(labels == j)
        il = members[rng.integers(0, len(members), size=(trials, nk))]
        iu = members[rng.integers(0, len(members), size=(trials, big))]
        ys.append(y_pop[il])
        fs.append(f_pop[il])
        us.append(f_pop[iu])
    return ys, fs, us


def summary(est, half, theta):
    covered = (est - half <= theta) & (theta <= est + half)
    c = float(covered.mean())
    width = 2 * half
    err2 = (est - theta) ** 2
    r = float(width.mean() / (2 * ZC * np.sqrt(err2.mean())))
    return {"coverage": c, "coverage_se": float(np.sqrt(c * (1 - c) / len(est))), "ratio": r,
            "ratio_se": r * delta_se_log_ratio(width, err2)}


def self_check(cases=200, seed=5):
    """One stratum with clipping must reproduce ppi_py's PPI++ interval."""
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed)))
    worst = 0.0
    for _ in range(cases):
        n = int(rng.integers(5, 200))
        big = int(rng.integers(20, 3000))
        f_l = rng.uniform(0, 1, n)
        y = (rng.uniform(0, 1, n) < f_l).astype(float)
        f_u = rng.uniform(0, 1, big)
        lo, hi = ppi_mean_ci(y, f_l, f_u, alpha=C.ALPHA)
        mine = strat_interval([y[None, :]], [f_l[None, :]], [f_u[None, :]], [1.0], clip=True)
        ref_est, ref_half = (lo[0] + hi[0]) / 2, (hi[0] - lo[0]) / 2
        worst = max(worst, abs(mine["est"][0] - ref_est), abs(mine["half"][0] - ref_half))
    return worst


def resimulate_system(name, y_pop, f_pop, trials=RESIM_TRIALS, n=RESIM_N):
    theta = float(y_pop.mean())
    key = zlib.crc32(name.encode("utf-8"))
    out = {}
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(RESIM_SEED, spawn_key=(key, 0))))
    big = C.UNLABELED_TOTAL - n
    il = rng.integers(0, len(y_pop), size=(trials, n))
    iu = rng.integers(0, len(y_pop), size=(trials, big))
    cl_e, cl_h, pp_e, pp_h = (np.empty(trials) for _ in range(4))
    for t in range(trials):
        y, f, u = y_pop[il[t]], f_pop[il[t]], f_pop[iu[t]]
        lo, hi = classical_mean_ci(y, alpha=C.ALPHA)
        cl_e[t], cl_h[t] = (lo + hi) / 2, (hi - lo) / 2
        lo, hi = ppi_mean_ci(y, f, u, alpha=C.ALPHA)
        pp_e[t], pp_h[t] = (lo[0] + hi[0]) / 2, (hi[0] - lo[0]) / 2
    out[("classical", 0, n)] = summary(cl_e, cl_h, theta)
    out[("ppipp", 0, n)] = summary(pp_e, pp_h, theta)
    for code, (scheme, k) in enumerate((("proportional", 10), ("heuristic", 10), ("proportional", C.k_cap(n))), 1):
        st = D.strata(f_pop, k)
        lab, unl = D.allocation(scheme, n, st["weights"], st["sigma"])
        r = np.random.Generator(np.random.PCG64(np.random.SeedSequence(RESIM_SEED, spawn_key=(key, code))))
        ys, fs, us = draw_strat(r, y_pop, f_pop, st["labels"], lab, unl, trials)
        pub = strat_interval(ys, fs, us, st["weights"])
        prefix = C.SCHEME_PREFIX[scheme]
        out[(prefix, k, n)] = summary(pub["est"], pub["half"], theta)
        if (scheme, k) == ("proportional", 10):
            clip = strat_interval(ys, fs, us, st["weights"], clip=True)
            out[(prefix + "_clip", k, n)] = summary(clip["est"], clip["half"], theta)
            out[(prefix + "_floor", k, n)] = summary(pub["est"], pub["floor_half"], theta)
            if "welch_half" in pub:
                out[(prefix + "_welch", k, n)] = summary(pub["est"], pub["welch_half"], theta)
    return out


def compare(resim, run_metrics):
    """Each re-simulated coverage and ratio must sit within 4 combined Monte Carlo s.e. of the run's."""
    rows, worst = [], 0.0
    for key, mine in resim.items():
        run = run_metrics.get(key)
        if run is None:
            rows.append({"arm": list(key), "ok": False, "detail": "missing in run"})
            continue
        se_c = float(np.hypot(mine["coverage_se"], run["coverage_se"]))
        se_r = float(np.hypot(mine["ratio_se"], run["ratio_se_delta"]))
        zc = abs(mine["coverage"] - run["coverage"]) / se_c if se_c > 0 else (0.0 if mine["coverage"] == run["coverage"] else np.inf)
        zr = abs(mine["ratio"] - run["ratio"]) / se_r if se_r > 0 else np.inf
        worst = max(worst, zc, zr)
        rows.append({"arm": list(key), "resim_coverage": mine["coverage"], "run_coverage": run["coverage"],
                     "z_coverage": float(zc), "resim_ratio": mine["ratio"], "run_ratio": run["ratio"],
                     "z_ratio": float(zr), "ok": bool(zc <= TOLERANCE_SE and zr <= TOLERANCE_SE)})
    return rows, worst
