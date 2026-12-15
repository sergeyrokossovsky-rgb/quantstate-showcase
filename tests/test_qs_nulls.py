import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from qs_nulls import empirical_p, holm, iut_pvalue, null_distribution, resample_within_groups, stationary_bootstrap_index  # noqa: E402


def test_permutation_and_blocks():
    rng = np.random.default_rng(0)
    assert sorted(stationary_bootstrap_index(50, 1, rng)) == list(range(50))
    idx = stationary_bootstrap_index(2000, 10, rng)
    runs = np.mean(np.diff(idx) == 1)
    assert 0.8 < runs < 0.95                                                   # mean block ~10 -> ~90 % continuations


def test_resampling_never_crosses_sessions():
    rng = np.random.default_rng(1)
    groups = np.repeat(np.arange(5), 40)
    vals = groups * 1000 + np.arange(200)
    out = resample_within_groups(vals, groups, 5, rng)
    assert np.all(out // 1000 == groups)


def _effect_momentum(ret, w=5, h=5):
    """Label = last w returns summed > 0; outcome = sum of the next h returns; effect = mean outcome after the label."""
    c = np.cumsum(ret)
    past = c[w:-h] - c[:-w - h]
    fut = c[w + h:] - c[w:-h]
    lab = past > 0
    return float(fut[lab].mean() - fut[~lab].mean())


def test_positive_and_negative_controls():
    rng = np.random.default_rng(2)
    groups = np.repeat(np.arange(60), 100)
    noise = rng.normal(0, 1, groups.size)
    # positive control: autocorrelated returns -> momentum is real and must beat the permutation null
    ar = np.empty_like(noise)
    ar[0] = noise[0]
    for i in range(1, ar.size):
        ar[i] = 0.5 * ar[i - 1] + noise[i]
    obs = _effect_momentum(ar)
    p = empirical_p(obs, null_distribution(_effect_momentum, ar, groups, 1, 99, seed=3))
    assert p <= 0.02                                                           # beats the null that keeps each session's drift
    # negative control: i.i.d. returns -> no structure beyond the mechanism
    obs0 = _effect_momentum(noise)
    res = iut_pvalue(obs0, {1: null_distribution(_effect_momentum, noise, groups, 1, 99, seed=4),
                            5: null_distribution(_effect_momentum, noise, groups, 5, 99, seed=5)})
    assert res["p_iut"] > 0.05


def test_holm():
    assert holm([0.01, 0.04, 0.03, 0.2]) == [0.04, 0.09, 0.09, 0.2]
    adj = holm(np.random.default_rng(0).uniform(size=9))
    assert all(0 <= a <= 1 for a in adj)
