import numpy as np
import pytest
from scipy import stats

from stratppi_aqa import analysis


def test_arm_metrics_on_a_small_case():
    est = np.array([0.5, 0.75])
    half = np.array([0.125, 0.125])
    m, covered = analysis.arm_metrics(est, half, 0.625, boot=50, rng=np.random.default_rng(0))
    assert list(covered) == [True, True]
    assert m["coverage"] == 1.0
    assert m["mean_width"] == 0.25
    rmse = np.sqrt(np.mean((est - 0.625) ** 2))
    assert m["rmse"] == pytest.approx(rmse)
    assert m["calibration_ratio"] == pytest.approx(0.25 / (2 * analysis.Z * rmse))
    m2, covered2 = analysis.arm_metrics(est, half, 0.25, boot=50, rng=np.random.default_rng(0))
    assert m2["coverage"] == 0.0 and not covered2.any()


def test_mean_ci_matches_scipy():
    v = np.random.default_rng(1).normal(0.1, 0.05, size=18)
    mean, se, lo, hi = analysis.mean_ci(v, 0.95)
    ref = stats.t.interval(0.95, 17, loc=v.mean(), scale=stats.sem(v))
    assert (lo, hi) == pytest.approx(ref)
    assert se == pytest.approx(stats.sem(v))


@pytest.mark.parametrize("center,spread,expected", [
    (0.10, 0.01, "above target"), (0.0, 0.005, "tie"), (0.04, 0.005, "inconclusive"),
    (0.06, 0.10, "inconclusive"), (-0.10, 0.01, "opposite"),
])
def test_decision_rule(center, spread, expected):
    v = center + spread * np.random.default_rng(2).standard_normal(18)
    label, _ = analysis.classify_gap(v)
    assert str(label) == expected


def test_decision_rule_on_many_cohorts_matches_one_at_a_time():
    sims = np.random.default_rng(3).normal(0.05, 0.04, size=(200, 18))
    labels, _ = analysis.classify_gap(sims)
    assert [str(analysis.classify_gap(row)[0]) for row in sims] == list(labels)


def test_holm():
    assert list(analysis.holm([0.01, 0.04, 0.03, 0.2])) == pytest.approx([0.04, 0.09, 0.09, 0.2])


def test_mcnemar_exact():
    assert analysis.mcnemar_exact(10, 0) == pytest.approx(2 * 0.5 ** 10)
    assert analysis.mcnemar_exact(5, 5) == 1.0
    assert analysis.mcnemar_exact(0, 0) == 1.0


def test_cluster_bootstrap_and_leave_one_out():
    values = np.array([0.1, 0.2, 0.3, 0.4])
    groups = np.array(["a", "a", "b", "c"])
    lo, hi = analysis.cluster_bootstrap_ci(values, groups, 500, np.random.default_rng(4))
    assert 0.1 - 1e-12 <= lo <= hi <= 0.4 + 1e-12
    assert (lo, hi) == analysis.cluster_bootstrap_ci(values, groups, 500, np.random.default_rng(4))
    assert analysis.leave_one_group_out(values, groups) == pytest.approx({"a": 0.35, "b": 0.7 / 3, "c": 0.2})


def test_retained_share():
    rng = np.random.default_rng(5)
    got = analysis.retained_share([1.0, 1.0, 1.0], [0.75, 0.75, 0.75], [0.5, 0.5, 0.5], 100, rng)
    assert got["share"] == pytest.approx(0.5)
    assert analysis.retained_share([1.0, 1.0], [0.9, 0.9], [1.0, 1.0], 10, rng)["share"] is None
