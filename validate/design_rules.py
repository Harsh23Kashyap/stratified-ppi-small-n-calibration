"""Strata, weights and allocations rebuilt from PROTOCOL.md (Methods, Design) and the paper's eq. (63)."""
import numpy as np

from common import UNLABELED_TOTAL


def cut_points(scores, k):
    """K equal-mass strata at the quantiles of the population scores, linear interpolation."""
    return np.quantile(scores, np.arange(1, k) / k)


def assign(scores, cuts):
    """A score equal to a cut point goes to the upper stratum."""
    return np.searchsorted(cuts, scores, side="right")


def heuristic_sigma(stratum_scores):
    """Eq. (63) of the paper: np.mean(yhat * (1 - yhat)) + np.var(yhat), square-rooted."""
    s = stratum_scores
    return float(np.sqrt(np.mean(s * (1 - s)) + np.var(s)))


def strata(scores, k):
    cuts = cut_points(scores, k)
    labels = assign(scores, cuts)
    members = np.bincount(labels, minlength=k)
    weights = members / len(scores)
    sigma = [heuristic_sigma(scores[labels == j]) if members[j] else float("nan") for j in range(k)]
    return {"cuts": cuts, "labels": labels, "members": members, "weights": weights, "sigma": np.array(sigma)}


def largest_remainder(quotas, total):
    base = np.floor(quotas).astype(int)
    rest = int(total - base.sum())
    frac = quotas - base
    order = sorted(range(len(quotas)), key=lambda j: (-frac[j], j))
    for j in order[:rest]:
        base[j] += 1
    return base


def at_least_one(alloc):
    """Give every empty stratum one unit, taken one at a time from the stratum holding the most."""
    alloc = alloc.copy()
    while (alloc == 0).any():
        empty = int(np.flatnonzero(alloc == 0)[0])
        donor = int(np.argmax(alloc))
        alloc[donor] -= 1
        alloc[empty] += 1
    return alloc


def allocation(scheme, n, weights, sigma):
    if scheme == "proportional":
        quotas = n * weights
    elif scheme == "heuristic":
        ws = weights * sigma
        quotas = n * ws / ws.sum()
    else:
        raise ValueError(scheme)
    big_n = UNLABELED_TOTAL - n
    labeled = at_least_one(largest_remainder(quotas, n))
    unlabeled = at_least_one(largest_remainder(big_n * weights, big_n))
    return labeled, unlabeled
