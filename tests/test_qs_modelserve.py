import math
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from qs_modelserve import ForwardLog, TreeModel, sha256_of  # noqa: E402

# Hand-written model in LightGBM text format: two trees, feature names a b c.
#   tree 0: a <= 1.5 ? (b <= 0.25 ? 0.5 : 0.1) : -0.25
#           split on a: default_left, missing = NaN   -> decision_type 2 | (2 << 2) = 10
#           split on b: default right, missing = zero -> decision_type 0 | (1 << 2) = 4
#   tree 1: a single leaf, -0.2
MODEL = """tree
version=v4
num_class=1
num_tree_per_iteration=1
label_index=0
max_feature_idx=2
objective=binary sigmoid:1
feature_names=a b c
feature_infos=[0:3] [0:1] [0:1]

Tree=0
num_leaves=3
num_cat=0
split_feature=0 1
split_gain=1 1
threshold=1.5 0.25
decision_type=10 4
left_child=1 -1
right_child=-2 -3
leaf_value=0.5 -0.25 0.1
shrinkage=1

Tree=1
num_leaves=1
num_cat=0
leaf_value=-0.2
shrinkage=1

end of trees
"""


def sig(z):
    return 1 / (1 + math.exp(-z))


def test_decision_rule_including_missing_values():
    m = TreeModel(MODEL)
    assert m.feature_names == ["a", "b", "c"]
    assert m.predict([1.0, 0.1, 0]) == pytest.approx(sig(0.5 - 0.2))
    assert m.predict([2.0, 0.1, 0]) == pytest.approx(sig(-0.25 - 0.2))
    assert m.predict([1.0, 0.3, 0]) == pytest.approx(sig(0.1 - 0.2))
    # a is NaN, missing type NaN, default left -> goes to the b split
    assert m.predict([None, 0.1, 0]) == pytest.approx(sig(0.5 - 0.2))
    # b == 0 with missing type "zero" is a MISSING value: it follows the default (right), not "0 <= 0.25"
    assert m.predict([1.0, 0.0, 0]) == pytest.approx(sig(0.1 - 0.2))
    # b NaN on a "zero" split is first turned into 0.0, then treated as missing
    assert m.predict([1.0, float("nan"), 0]) == pytest.approx(sig(0.1 - 0.2))


def test_dict_input_missing_name_is_missing_not_zero():
    m = TreeModel(MODEL)
    assert m.predict_dict({"a": None, "b": 0.1}) == pytest.approx(m.predict([None, 0.1, None]))


def test_hash_pinning_and_refusals():
    good = sha256_of(MODEL)
    assert TreeModel(MODEL, expected_sha256=good).sha256 == good
    with pytest.raises(ValueError, match="hash mismatch"):
        TreeModel(MODEL, expected_sha256="0" * 64)
    with pytest.raises(ValueError, match="categorical"):
        TreeModel(MODEL.replace("decision_type=10 4", "decision_type=11 4"))
    with pytest.raises(ValueError, match="expected 3 features"):
        TreeModel(MODEL).predict([1.0, 2.0])
    with pytest.raises(ValueError, match="unsupported objective"):
        TreeModel(MODEL.replace("objective=binary sigmoid:1", "objective=multiclass num_class:3"))


def test_regression_objective_is_identity():
    m = TreeModel(MODEL.replace("objective=binary sigmoid:1", "objective=regression"))
    assert m.predict([1.0, 0.1, 0]) == pytest.approx(0.3)


def test_parity_with_the_library_when_available():
    lgb = pytest.importorskip("lightgbm")
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(7)
    X = rng.normal(size=(3000, 6))
    X[rng.random(X.shape) < 0.08] = np.nan                 # missing values
    X[:, 5] = np.where(rng.random(3000) < 0.3, 0.0, X[:, 5])  # exact zeros
    y = ((np.nan_to_num(X[:, 0]) + 0.5 * np.nan_to_num(X[:, 1]) ** 2 + rng.normal(0, 1, 3000)) > 0.5).astype(int)
    booster = lgb.train({"objective": "binary", "num_leaves": 15, "learning_rate": 0.1, "verbose": -1,
                         "zero_as_missing": False, "seed": 1}, lgb.Dataset(X, y), num_boost_round=60)
    m = TreeModel(booster.model_to_string())
    ref = booster.predict(X)
    ours = [m.predict([None if math.isnan(v) else v for v in row]) for row in X]
    assert max(abs(a - b) for a, b in zip(ours, ref)) < 1e-12


T0 = datetime(2026, 11, 24, 15, 30, tzinfo=timezone.utc)


def test_forward_log_cannot_be_tuned_in_hindsight():
    log = ForwardLog()
    assert log.record("sha", "ES|15:30", 0.7, T0)
    assert not log.record("sha", "ES|15:30", 0.1, T0 + timedelta(minutes=1))       # no rewrite
    with pytest.raises(ValueError, match="look-ahead"):
        log.grade("sha", "ES|15:30", 1, T0 - timedelta(seconds=1))
    assert log.grade("sha", "ES|15:30", 1, T0 + timedelta(minutes=5))
    assert not log.grade("sha", "ES|15:30", 0, T0 + timedelta(minutes=6))         # graded once
    assert not log.grade("sha", "unknown", 1, T0 + timedelta(minutes=6))


def test_forward_log_summary():
    log = ForwardLog()
    data = [(0.9, 1), (0.8, 1), (0.3, 0), (0.6, 0), (0.2, 0)]
    for i, (p, y) in enumerate(data):
        log.record("m", f"k{i}", p, T0)
        log.grade("m", f"k{i}", y, T0 + timedelta(hours=1))
    log.record("m", "pending", 0.5, T0)
    s = log.summary("m")
    assert s["n"] == 5 and s["pending"] == 1
    assert s["brier"] == pytest.approx(sum((p - y) ** 2 for p, y in data) / 5)
    assert s["auc"] == pytest.approx(1.0)
    assert s["base_rate"] == pytest.approx(0.4)
