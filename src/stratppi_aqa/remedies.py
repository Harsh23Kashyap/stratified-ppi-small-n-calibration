"""Two variance remedies for the published StratPPI interval (PROTOCOL.md, Methods).

Both keep the published point estimate and lambda_k (divisor n_k, unclipped) and change only the
variance. `welch` uses divisor n_k - 1 and N_k - 1 in the two terms and a Welch-Satterthwaite t
quantile; it needs at least 2 labels in every stratum. `floor` raises a stratum's rectifier
variance to p(1 - p) at the uniform-prior rate p = (s + 1) / (n_k + 2), s the stratum's count of
positive labels, whenever the plug-in value is smaller.
"""
import numpy as np
from scipy.stats import norm
from scipy.stats import t as student_t

from .estimators import Interval, stratum_terms


def remedy_intervals(labeled_y, labeled_f, unlabeled_f, weights, alpha):
    """Return {"welch": Interval or None, "floor": Interval}; welch is None if any stratum has one label."""
    weights = np.asarray(weights, dtype=float)
    estimate = 0.0
    floor_variance = 0.0
    welch_parts = []
    single_label = False
    for w, y, f, fu in zip(weights, labeled_y, labeled_f, unlabeled_f):
        y = np.asarray(y, dtype=float)
        f = np.asarray(f, dtype=float)
        fu = np.asarray(fu, dtype=float)
        est_k, _, lam = stratum_terms(y, f, fu, ddof=0, clip=False)
        estimate += w * est_k
        n, big_n = len(y), len(fu)
        resid = y - lam * f
        p = (y.sum() + 1) / (n + 2)
        floor_variance += w ** 2 * (lam ** 2 * np.var(fu) / big_n + max(float(np.var(resid)), p * (1 - p)) / n)
        if n < 2:
            single_label = True
            continue
        if big_n < 2:
            raise ValueError("the Welch remedy needs at least 2 unlabeled scores per stratum")
        welch_parts.append((w ** 2 * float(np.var(resid, ddof=1)) / n, n - 1))
        welch_parts.append((w ** 2 * lam ** 2 * float(np.var(fu, ddof=1)) / big_n, big_n - 1))

    half = float(norm.ppf(1 - alpha / 2)) * np.sqrt(floor_variance)
    out = {"floor": Interval(estimate, estimate - half, estimate + half), "welch": None}
    if not single_label:
        total = sum(v for v, _ in welch_parts)
        if total > 0:
            df = total ** 2 / sum(v ** 2 / d for v, d in welch_parts if v > 0)
            half = float(student_t.ppf(1 - alpha / 2, df)) * np.sqrt(total)
        else:
            half = 0.0
        out["welch"] = Interval(estimate, estimate - half, estimate + half)
    return out
