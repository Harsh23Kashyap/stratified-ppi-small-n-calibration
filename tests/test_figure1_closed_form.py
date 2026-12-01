"""The paper's Figure 1 simulation, checked against its closed-form asymptotic widths.

Settings from the figure titles: Y ~ N(0, 1), f = Y + mu_k + sigma_k * eps, K = 2 equal strata,
N = 10,000 unlabeled draws split evenly, alpha = 0.1.
"""
import zlib

import numpy as np
import pytest

from stratppi_aqa import estimators

ALPHA = 0.1
N_UNLABELED = 10_000
TRIALS = 300
SETTINGS = {"homogeneous": ([0.0, 0.0], [1.0, 1.0]), "bias": ([-2.0, 2.0], [1.0, 1.0]), "variance": ([0.0, 0.0], [0.25, 4.0])}


def stratum_variance(sigma, n_k, big_n_k):
    var_f = 1 + sigma ** 2
    lam = 1 / ((1 + n_k / big_n_k) * var_f)
    return lam ** 2 * var_f / big_n_k + (1 - 2 * lam + lam ** 2 * var_f) / n_k


def closed_form_width(method, mu, sigma, n):
    z = estimators.z_value(ALPHA)
    if method == "classical":
        return 2 * z / np.sqrt(n)
    if method == "ppi++":
        var_f = 1 + np.mean(np.square(sigma)) + np.var(mu)
        lam = 1 / ((1 + n / N_UNLABELED) * var_f)
        var = (1 - 2 * lam + lam ** 2 * var_f) / n + lam ** 2 * var_f / N_UNLABELED
        return 2 * z * np.sqrt(var)
    alloc = oracle_allocation(sigma, n) if method == "opt" else [n // 2, n - n // 2]
    var = sum(0.25 * stratum_variance(s, a, N_UNLABELED // 2) for s, a in zip(sigma, alloc))
    return 2 * z * np.sqrt(var)


def oracle_allocation(sigma, n):
    sd = np.array([np.sqrt(1 - 1 / (1 + s ** 2)) for s in sigma])
    n1 = int(round(n * sd[0] / sd.sum()))
    return [n1, n - n1]


def simulate(method, mu, sigma, n, rng):
    widths, covered = [], []
    for _ in range(TRIALS):
        if method == "ppi++":
            z_lab = rng.integers(0, 2, n)
            z_unl = rng.integers(0, 2, N_UNLABELED)
            y = rng.normal(size=n)
            f = y + np.take(mu, z_lab) + np.take(sigma, z_lab) * rng.normal(size=n)
            yu = rng.normal(size=N_UNLABELED)
            fu = yu + np.take(mu, z_unl) + np.take(sigma, z_unl) * rng.normal(size=N_UNLABELED)
            iv = estimators.ppi_plus_plus(y, f, fu, ALPHA)
        else:
            alloc = oracle_allocation(sigma, n) if method == "opt" else [n // 2, n - n // 2]
            ys, fs, fus = [], [], []
            for k in range(2):
                y = rng.normal(size=alloc[k])
                ys.append(y)
                fs.append(y + mu[k] + sigma[k] * rng.normal(size=alloc[k]))
                yu = rng.normal(size=N_UNLABELED // 2)
                fus.append(yu + mu[k] + sigma[k] * rng.normal(size=N_UNLABELED // 2))
            iv, _ = estimators.stratppi(ys, fs, fus, [0.5, 0.5], ALPHA)
        widths.append(iv.width)
        covered.append(iv.lower <= 0.0 <= iv.upper)
    return float(np.mean(widths)), float(np.mean(covered))


def test_closed_forms_match_values_read_off_figure_1():
    assert closed_form_width("classical", *SETTINGS["homogeneous"], 100) == pytest.approx(0.329, abs=0.001)
    assert closed_form_width("prop", *SETTINGS["homogeneous"], 100) == pytest.approx(0.234, abs=0.002)
    assert closed_form_width("ppi++", *SETTINGS["bias"], 100) == pytest.approx(0.30, abs=0.005)
    assert closed_form_width("opt", *SETTINGS["variance"], 1000) == pytest.approx(0.067, abs=0.002)


@pytest.mark.parametrize("setting,method,n", [
    ("homogeneous", "prop", 100), ("homogeneous", "ppi++", 100),
    ("bias", "prop", 100), ("bias", "ppi++", 100),
    ("variance", "prop", 100), ("variance", "opt", 1000), ("variance", "ppi++", 1000),
])
def test_simulated_widths_and_coverage(setting, method, n):
    mu, sigma = SETTINGS[setting]
    rng = np.random.default_rng(zlib.crc32(f"{setting}-{method}-{n}".encode()))
    width, coverage = simulate(method, mu, sigma, n, rng)
    assert width == pytest.approx(closed_form_width(method, mu, sigma, n), rel=0.03)
    assert abs(coverage - 0.90) < 0.05
