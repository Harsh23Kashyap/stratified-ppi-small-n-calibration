import numpy as np
import pytest
from scipy.stats import norm
from scipy.stats import t as student_t

from stratppi_aqa import estimators, remedies

ALPHA = 0.05


def strata_data(rng, alloc, unlabeled=300):
    ys, fs, fus = [], [], []
    for n in alloc:
        f = rng.beta(2, 1, size=n)
        ys.append((rng.random(n) < f).astype(float))
        fs.append(f)
        fus.append(rng.beta(2, 1, size=unlabeled))
    return ys, fs, fus


@pytest.mark.parametrize("seed", range(10))
def test_remedies_keep_the_published_estimate_and_never_narrow(seed):
    rng = np.random.default_rng(seed)
    ys, fs, fus = strata_data(rng, rng.integers(2, 12, size=6))
    w = rng.dirichlet(np.ones(6))
    pub, _ = estimators.stratppi(ys, fs, fus, w, ALPHA, clip=False)
    rem = remedies.remedy_intervals(ys, fs, fus, w, ALPHA)
    assert rem["floor"].estimate == pub.estimate
    assert rem["welch"].estimate == pub.estimate
    assert rem["floor"].width >= pub.width
    assert rem["welch"].width >= pub.width


def test_welch_interval_by_hand():
    rng = np.random.default_rng(3)
    ys, fs, fus = strata_data(rng, [4, 7], unlabeled=50)
    w = np.array([0.3, 0.7])
    parts = []
    for wk, y, f, fu in zip(w, ys, fs, fus):
        lam = estimators.stratum_terms(y, f, fu, ddof=0, clip=False)[2]
        parts += [(wk ** 2 * np.var(y - lam * f, ddof=1) / len(y), len(y) - 1),
                  (wk ** 2 * lam ** 2 * np.var(fu, ddof=1) / len(fu), len(fu) - 1)]
    total = sum(v for v, _ in parts)
    df = total ** 2 / sum(v ** 2 / d for v, d in parts)
    got = remedies.remedy_intervals(ys, fs, fus, w, ALPHA)["welch"]
    assert got.width / 2 == pytest.approx(student_t.ppf(0.975, df) * np.sqrt(total), rel=1e-12)
    ddof1 = sum(wk ** 2 * estimators.stratum_terms(y, f, fu, ddof=1, clip=False)[1] for wk, y, f, fu in zip(w, ys, fs, fus))
    assert total == pytest.approx(ddof1, rel=1e-12)


def test_welch_is_not_defined_with_a_single_label():
    rng = np.random.default_rng(4)
    ys, fs, fus = strata_data(rng, [1, 5, 5])
    rem = remedies.remedy_intervals(ys, fs, fus, [0.2, 0.4, 0.4], ALPHA)
    assert rem["welch"] is None
    assert rem["floor"].width > 0


def test_floor_on_agreeing_labels():
    y = np.ones(5)
    f = np.array([0.91, 0.95, 0.97, 0.99, 0.999])
    fu = np.linspace(0.9, 1.0, 300)
    pub, _ = estimators.stratppi([y], [f], [fu], [1.0], ALPHA, clip=False)
    rem = remedies.remedy_intervals([y], [f], [fu], [1.0], ALPHA)
    assert pub.width == 0.0
    p = 6 / 7
    assert rem["floor"].width / 2 == pytest.approx(norm.ppf(0.975) * np.sqrt(p * (1 - p) / 5), rel=1e-12)
    assert rem["welch"].width == 0.0


def test_floor_equals_published_when_it_does_not_bind():
    y = np.array([0.0, 1.0, 0.0, 1.0])
    f = np.array([0.0, 1.0, 0.0, 1.0])
    fu = np.full(300, 0.5)
    pub, lam = estimators.stratppi([y], [f], [fu], [1.0], ALPHA, clip=False)
    assert lam[0] > 1
    rem = remedies.remedy_intervals([y], [f], [fu], [1.0], ALPHA)
    assert rem["floor"].lower == pub.lower and rem["floor"].upper == pub.upper
