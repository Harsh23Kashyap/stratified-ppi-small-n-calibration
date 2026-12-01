"""Equal-mass strata on the autorater score and integer label allocations."""
import numpy as np


def quantile_cuts(scores, k):
    return np.quantile(scores, np.arange(1, k) / k)


def assign(scores, cuts):
    """Stratum index in 0..len(cuts); a score equal to a cut point goes to the upper stratum."""
    return np.searchsorted(cuts, scores, side="right")


def heuristic_sigma(scores, strata, k):
    """Appendix B, eq. (63): sigma_k^2 = mean(f(1 - f)) + var(f) over the stratum's scores, NumPy's default divisor."""
    out = np.empty(k)
    for j in range(k):
        s = scores[strata == j]
        out[j] = np.sqrt(np.mean(s * (1 - s)) + np.var(s))
    return out


def shares(weights, sigma=None):
    """Proportional shares w_k, or the heuristic w_k sigma_k / sum_j w_j sigma_j."""
    rho = np.asarray(weights, dtype=float) if sigma is None else np.asarray(weights) * np.asarray(sigma)
    return rho / rho.sum()


def integer_allocation(n, rho, capacity=None, minimum=1):
    """Largest-remainder rounding of n * rho, then a per-stratum minimum, then an upper cap.

    A stratum below the minimum takes one unit at a time from the stratum holding the most
    (lowest index on ties). Units above a stratum's capacity move one at a time to the stratum
    with the largest unmet share n * rho_j - n_j among strata that still have room.
    """
    rho = np.asarray(rho, dtype=float)
    k = len(rho)
    if n < minimum * k:
        raise ValueError(f"n = {n} cannot give {minimum} labels to each of {k} strata")
    target = n * rho
    alloc = np.floor(target).astype(int)
    remainder = n - alloc.sum()
    order = np.argsort(-(target - alloc), kind="stable")
    alloc[order[:remainder]] += 1
    while (alloc < minimum).any():
        low = int(np.argmin(alloc))
        high = int(np.argmax(alloc))
        alloc[low] += 1
        alloc[high] -= 1
    if capacity is not None:
        capacity = np.asarray(capacity, dtype=int)
        if capacity.sum() < n:
            raise ValueError("total capacity is below n")
        while (alloc > capacity).any():
            over = int(np.argmax(alloc - capacity))
            room = alloc < capacity
            unmet = np.where(room, target - alloc, -np.inf)
            alloc[over] -= 1
            alloc[int(np.argmax(unmet))] += 1
    assert alloc.sum() == n
    return alloc
