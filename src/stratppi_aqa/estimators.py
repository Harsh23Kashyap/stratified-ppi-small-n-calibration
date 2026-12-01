"""Classical, PPI++ and StratPPI intervals for a mean.

Classical and PPI++ call ppi_py 0.2.3 unchanged. StratPPI is Algorithm 1 of the paper for the
1-d mean (Hessian 1): ppi_py's PPI++ arithmetic inside each stratum, combined with the stratum
weights as in Theorem 2 and Corollary 2.
"""
from dataclasses import dataclass

import numpy as np
from ppi_py import classical_mean_ci, ppi_mean_ci
from scipy.stats import norm


@dataclass(frozen=True)
class Interval:
    estimate: float
    lower: float
    upper: float

    @property
    def width(self):
        return self.upper - self.lower


def z_value(alpha):
    return float(norm.ppf(1 - alpha / 2))


def classical(y, alpha):
    lo, hi = classical_mean_ci(np.asarray(y, dtype=float), alpha=alpha)
    lo, hi = float(np.squeeze(lo)), float(np.squeeze(hi))
    return Interval((lo + hi) / 2, lo, hi)


def ppi_plus_plus(y, f, f_unlabeled, alpha):
    lo, hi = ppi_mean_ci(np.asarray(y, dtype=float), np.asarray(f, dtype=float), np.asarray(f_unlabeled, dtype=float), alpha=alpha)
    lo, hi = float(np.squeeze(lo)), float(np.squeeze(hi))
    return Interval((lo + hi) / 2, lo, hi)


def stratum_terms(y, f, f_unlabeled, ddof=0, clip=True):
    """Point estimate, plug-in variance and lambda of the PPI++ mean inside one stratum.

    lambda = Cov_n(Y, f) / ((1 + n/N) Var(f over labeled and unlabeled scores)), as ppi_py's
    _calc_lam_glm computes it (covariance divisor n, score variance divisor n + N - 1).
    `ddof` sets the divisor of the two variance terms of the interval: 0 matches ppi_py.
    """
    y = np.asarray(y, dtype=float)
    f = np.asarray(f, dtype=float)
    fu = np.asarray(f_unlabeled, dtype=float)
    n, big_n = len(y), len(fu)
    if n == 0 or big_n == 0:
        raise ValueError("each stratum needs at least one labeled and one unlabeled row")
    scores = np.concatenate([f, fu])
    score_var = float(np.var(scores, ddof=1)) if len(scores) > 1 else 0.0
    cov = float(np.mean((y - y.mean()) * (f - f.mean())))
    lam = cov / ((1 + n / big_n) * score_var) if score_var > 0 else 0.0
    if clip:
        lam = min(max(lam, 0.0), 1.0)
    estimate = lam * fu.mean() + np.mean(y - lam * f)
    if ddof and (n <= ddof or big_n <= ddof):
        raise ValueError(f"divisor n - {ddof} needs more than {ddof} rows per stratum")
    variance = lam ** 2 * np.var(fu, ddof=ddof) / big_n + np.var(y - lam * f, ddof=ddof) / n
    return float(estimate), float(variance), float(lam)


def stratppi(labeled_y, labeled_f, unlabeled_f, weights, alpha, ddof=0, clip=True):
    """StratPPI interval from per-stratum lists of labeled labels, labeled scores and unlabeled scores."""
    weights = np.asarray(weights, dtype=float)
    estimate, variance = 0.0, 0.0
    lambdas = []
    for w, y, f, fu in zip(weights, labeled_y, labeled_f, unlabeled_f):
        est_k, var_k, lam_k = stratum_terms(y, f, fu, ddof=ddof, clip=clip)
        estimate += w * est_k
        variance += w ** 2 * var_k
        lambdas.append(lam_k)
    half = z_value(alpha) * np.sqrt(variance)
    return Interval(estimate, estimate - half, estimate + half), np.array(lambdas)
