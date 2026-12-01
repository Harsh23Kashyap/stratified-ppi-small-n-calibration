"""Statistics of PROTOCOL.md's analysis plan: per-arm metrics, the decision rule and cohort tests.

The cohort functions take one value per system on the last axis, so the planning script can
apply the same rule to many simulated cohorts at once.
"""
import numpy as np
from scipy import stats

Z = float(stats.norm.ppf(0.975))
TARGET = 0.05
RATIO_MARGIN = 0.03
COVERAGE_MARGIN = 0.015
DISCORDANT_FLOOR = 50


def arm_metrics(est, half, truth, boot, rng):
    """Metrics of one arm on one draw set; trial t's interval is [est_t - half_t, est_t + half_t]."""
    est = np.asarray(est, dtype=float)
    half = np.asarray(half, dtype=float)
    covered = (est - half <= truth) & (truth <= est + half)
    err = est - truth
    width = 2 * half
    trials = len(est)
    rmse = float(np.sqrt(np.mean(err ** 2)))
    sd = float(est.std(ddof=1))
    cov = float(covered.mean())
    out = {"trials": trials, "mean_width": float(width.mean()), "rmse": rmse, "bias": float(err.mean()),
           "sd_estimate": sd, "coverage": cov, "coverage_mc_se": float(np.sqrt(cov * (1 - cov) / trials)),
           "true_variance_coverage": float(np.mean(np.abs(err) <= Z * sd)),
           "calibration_ratio": None, "calibration_ratio_boot_se": None}
    if rmse > 0:
        idx = rng.integers(0, trials, size=(boot, trials))
        boot_ratio = width[idx].mean(axis=1) / (2 * Z * np.sqrt(np.mean(err[idx] ** 2, axis=1)))
        out["calibration_ratio"] = float(width.mean() / (2 * Z * rmse))
        out["calibration_ratio_boot_se"] = float(boot_ratio.std(ddof=1))
    return out, covered


def mean_ci(values, level):
    """Mean, standard error and t interval over systems (last axis), systems as the independent unit."""
    values = np.asarray(values, dtype=float)
    m = values.shape[-1]
    mean = values.mean(axis=-1)
    se = values.std(axis=-1, ddof=1) / np.sqrt(m)
    q = stats.t.ppf(0.5 + level / 2, m - 1)
    return mean, se, mean - q * se, mean + q * se


def classify_gap(values):
    """The primary decision rule for a cohort-mean gap in calibration ratio."""
    mean, se, lo95, hi95 = mean_ci(values, 0.95)
    _, _, lo90, hi90 = mean_ci(values, 0.90)
    above = (mean >= TARGET) & (lo95 >= RATIO_MARGIN)
    tie = (lo90 >= -RATIO_MARGIN) & (hi90 <= RATIO_MARGIN)
    opposite = hi95 <= -RATIO_MARGIN
    label = np.where(above, "above target", np.where(tie, "tie", np.where(opposite, "opposite", "inconclusive")))
    return label, {"mean": mean, "se": se, "ci95": (lo95, hi95), "ci90": (lo90, hi90)}


def t_test_p(values):
    """Two-sided one-sample t-test of a zero mean over systems."""
    return float(stats.ttest_1samp(np.asarray(values, dtype=float), 0.0).pvalue)


def holm(pvalues):
    p = np.asarray(pvalues, dtype=float)
    adjusted = np.empty(len(p))
    running = 0.0
    for rank, i in enumerate(np.argsort(p, kind="stable")):
        running = max(running, min(1.0, (len(p) - rank) * p[i]))
        adjusted[i] = running
    return adjusted


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value from the two discordant counts."""
    if b + c == 0:
        return 1.0
    return float(min(1.0, 2 * stats.binom.cdf(min(b, c), b + c, 0.5)))


def cluster_bootstrap_ci(values, groups, boot, rng):
    """Percentile 95 percent interval of the mean over systems when whole families are resampled."""
    values = np.asarray(values, dtype=float)
    groups = np.asarray(groups)
    labels = sorted(set(groups.tolist()))
    members = [values[groups == g] for g in labels]
    means = np.empty(boot)
    for b in range(boot):
        pick = rng.integers(0, len(labels), size=len(labels))
        means[b] = np.concatenate([members[i] for i in pick]).mean()
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def leave_one_group_out(values, groups):
    values = np.asarray(values, dtype=float)
    groups = np.asarray(groups)
    return {g: float(values[groups != g].mean()) for g in sorted(set(groups.tolist()))}


def retained_share(reference, remedy, published, boot, rng):
    """mean(reference - remedy) / mean(reference - published), with a percentile interval over systems."""
    ref, rem, pub = (np.asarray(a, dtype=float) for a in (reference, remedy, published))

    def share(ix):
        den = np.mean(ref[ix] - pub[ix])
        return np.mean(ref[ix] - rem[ix]) / den if den > 0 else np.nan

    m = len(ref)
    point = share(np.arange(m))
    draws = np.array([share(rng.integers(0, m, size=m)) for _ in range(boot)])
    draws = draws[~np.isnan(draws)]
    return {"share": None if np.isnan(point) else float(point),
            "ci95": [float(np.quantile(draws, 0.025)), float(np.quantile(draws, 0.975))] if len(draws) else None}
