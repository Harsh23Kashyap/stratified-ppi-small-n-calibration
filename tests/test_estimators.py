import numpy as np
import pytest
from ppi_py import classical_mean_ci, ppi_mean_ci
from ppi_py.ppi import _calc_lam_glm

from stratppi_aqa import designs, estimators, strata

ALPHA = 0.05


def binary_data(rng, n, big_n, p=0.65):
    f_all = rng.beta(2, 1, size=n + big_n)
    y = (rng.random(n) < np.clip(f_all[:n] * p / 0.66, 0, 1)).astype(float)
    return y, f_all[:n], f_all[n:]


@pytest.mark.parametrize("seed", range(20))
def test_stratum_terms_match_ppi_py(seed):
    rng = np.random.default_rng(seed)
    n = int(rng.integers(2, 60))
    y, f, fu = binary_data(rng, n, int(rng.integers(5, 400)))
    est, var, lam = estimators.stratum_terms(y, f, fu)
    lo, hi = ppi_mean_ci(y, f, fu, alpha=ALPHA)
    z = estimators.z_value(ALPHA)
    assert est == pytest.approx(float(np.squeeze(lo + hi)) / 2, abs=1e-12)
    assert z * np.sqrt(var) == pytest.approx(float(np.squeeze(hi - lo)) / 2, rel=1e-10, abs=1e-14)
    grads, grads_hat, grads_hat_u = y - est, f - est, fu - est
    ref = _calc_lam_glm(grads, grads_hat, grads_hat_u, np.eye(1), clip=True)
    assert lam == pytest.approx(float(ref), abs=1e-12)


def test_single_stratum_is_ppi_plus_plus():
    rng = np.random.default_rng(7)
    y, f, fu = binary_data(rng, 80, 2000)
    one, _ = estimators.stratppi([y], [f], [fu], [1.0], ALPHA)
    ref = estimators.ppi_plus_plus(y, f, fu, ALPHA)
    assert one.lower == pytest.approx(ref.lower, abs=1e-12)
    assert one.upper == pytest.approx(ref.upper, abs=1e-12)


def test_classical_matches_ppi_py():
    rng = np.random.default_rng(3)
    y = (rng.random(57) < 0.6).astype(float)
    got = estimators.classical(y, ALPHA)
    lo, hi = classical_mean_ci(y, alpha=ALPHA)
    assert (got.lower, got.upper) == pytest.approx((float(lo), float(hi)), abs=1e-15)
    assert got.width == pytest.approx(2 * estimators.z_value(ALPHA) * y.std() / np.sqrt(57), rel=1e-12)


def test_agreeing_labels_give_zero_rectifier_variance():
    y = np.ones(5)
    f = np.array([0.91, 0.95, 0.97, 0.99, 0.999])
    fu = np.linspace(0.9, 1.0, 300)
    est, var, lam = estimators.stratum_terms(y, f, fu)
    assert lam == 0.0
    assert var == 0.0
    assert est == 1.0


def test_divisor_variant():
    rng = np.random.default_rng(11)
    y, f, fu = binary_data(rng, 6, 300)
    _, v0, lam0 = estimators.stratum_terms(y, f, fu, ddof=0)
    _, v1, lam1 = estimators.stratum_terms(y, f, fu, ddof=1)
    assert lam0 == lam1
    expected = lam0 ** 2 * np.var(fu, ddof=1) / 300 + np.var(y - lam0 * f, ddof=1) / 6
    assert v1 == pytest.approx(expected, rel=1e-12)
    with pytest.raises(ValueError):
        estimators.stratum_terms(y[:1], f[:1], fu, ddof=1)


def test_allocation_rules():
    rho = np.array([0.021, 0.03, 0.05, 0.08, 0.1, 0.12, 0.14, 0.2, 0.222, 0.037])
    rho = rho / rho.sum()
    for n in (50, 75, 100, 525):
        alloc = strata.integer_allocation(n, rho, minimum=1)
        assert alloc.sum() == n and alloc.min() >= 1
        assert np.all(np.abs(alloc - n * rho) < 1 + 1e-9) or n * rho.min() < 1
    alloc2 = strata.integer_allocation(50, rho, minimum=2)
    assert alloc2.sum() == 50 and alloc2.min() >= 2
    cap = np.full(10, 100)
    capped = strata.integer_allocation(700, rho, capacity=cap, minimum=1)
    assert capped.sum() == 700 and capped.max() <= 100
    assert list(strata.integer_allocation(50, np.full(10, 0.1))) == [5] * 10


def test_equal_mass_strata_and_ties():
    scores = np.arange(1000) / 1000
    cuts = strata.quantile_cuts(scores, 10)
    counts = np.bincount(strata.assign(scores, cuts), minlength=10)
    assert list(counts) == [100] * 10
    assert strata.assign(np.array([cuts[0]]), cuts)[0] == 1


def test_paper_design_partitions_the_pool():
    rng = np.random.default_rng(5)
    f = rng.random(3000)
    y = np.full(3000, np.nan)
    labeled = rng.choice(3000, 1000, replace=False)
    y[labeled] = (rng.random(1000) < f[labeled]).astype(float)
    d = designs.PaperDesign(y, f, 10)
    assert d.weights.sum() == pytest.approx(1.0)
    alloc = d.allocation(50, "heuristic", minimum=1)
    ys, fs, fus = d.stratified_sample(rng, alloc)
    assert [len(v) for v in ys] == list(alloc)
    assert sum(len(v) for v in fus) == 3000 - 50
    for j in range(10):
        assert len(ys[j]) + len(fus[j]) == int(np.sum(d.stratum == j))
    cl, pp = d.srs_trial(rng, 75, ALPHA)
    assert cl.width > 0 and pp.width > 0
