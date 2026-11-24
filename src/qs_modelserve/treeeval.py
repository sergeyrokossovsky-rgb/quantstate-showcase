"""Pure-Python evaluator for gradient-boosted tree models saved in LightGBM's text format.

Why: a small API server should not need the training library (and its native dependencies) to score a frozen model.
The model is a text file; the evaluator below reproduces the library's decision rule exactly, and the file is pinned
by SHA-256 so that what runs in production is byte-for-byte what was validated in research.

Decision rule per split (same as LightGBM ``Tree::NumericalDecision``):

* ``decision_type`` bit 0 — categorical split (not supported here: loading such a model raises);
* bit 1 — ``default_left``: where a *missing* value goes;
* bits 2–3 — missing type: 0 = none, 1 = zero, 2 = NaN;
* a NaN feature on a split whose missing type is not NaN is treated as 0.0;
* a missing value (|x| <= 1e-35 for type "zero", NaN for type "NaN") follows the default direction;
* otherwise ``x <= threshold`` goes left.

Supported objectives: ``binary`` (sigmoid of the summed leaves) and ``regression`` (identity).
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Union

_ZERO = 1e-35
_MISSING_NONE, _MISSING_ZERO, _MISSING_NAN = 0, 1, 2


def sha256_of(data: Union[bytes, str, Path]) -> str:
    """SHA-256 of bytes, of text (UTF-8) or of a file given as ``Path``."""
    if isinstance(data, Path):
        data = data.read_bytes()
    elif isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


class _Tree:
    __slots__ = ("feat", "thr", "default_left", "missing", "left", "right", "leaf")

    def __init__(self, kv: Mapping[str, str]):
        self.leaf = [float(v) for v in kv["leaf_value"].split()]
        if int(kv["num_leaves"]) <= 1:
            self.feat: List[int] = []
            return
        self.feat = [int(v) for v in kv["split_feature"].split()]
        self.thr = [float(v) for v in kv["threshold"].split()]
        dt = [int(v) for v in kv["decision_type"].split()]
        if any(d & 1 for d in dt):
            raise ValueError("categorical splits are not supported")
        self.default_left = [bool(d & 2) for d in dt]
        self.missing = [(d >> 2) & 3 for d in dt]
        self.left = [int(v) for v in kv["left_child"].split()]
        self.right = [int(v) for v in kv["right_child"].split()]

    def value(self, x: Sequence[Optional[float]]) -> float:
        if not self.feat:
            return self.leaf[0]
        node = 0
        while node >= 0:                                   # negative child index = leaf (~index)
            v = x[self.feat[node]]
            v = math.nan if v is None else float(v)
            m = self.missing[node]
            if math.isnan(v) and m != _MISSING_NAN:
                v = 0.0
            if (m == _MISSING_ZERO and abs(v) <= _ZERO) or (m == _MISSING_NAN and math.isnan(v)):
                node = self.left[node] if self.default_left[node] else self.right[node]
            elif v <= self.thr[node]:
                node = self.left[node]
            else:
                node = self.right[node]
        return self.leaf[~node]


class TreeModel:
    """A frozen model. ``expected_sha256`` pins the exact file; a mismatch refuses to load."""

    def __init__(self, text: str, expected_sha256: Optional[str] = None):
        self.sha256 = sha256_of(text)
        if expected_sha256 and self.sha256 != expected_sha256.lower():
            raise ValueError(f"model hash mismatch: {self.sha256} != {expected_sha256}")
        head, sep, rest = text.partition("\nTree=")
        if not sep:
            raise ValueError("no trees in model text")
        hdr = dict(line.split("=", 1) for line in head.splitlines() if "=" in line)
        objective = hdr.get("objective", "")
        self.kind = objective.split()[0] if objective else ""
        if self.kind not in ("binary", "regression"):
            raise ValueError(f"unsupported objective: {objective!r}")
        self.sigmoid = 1.0
        for tok in objective.split():
            if tok.startswith("sigmoid:"):
                self.sigmoid = float(tok.split(":", 1)[1])
        self.feature_names: List[str] = hdr["feature_names"].split()
        body = ("Tree=" + rest).split("end of trees")[0]
        self.trees: List[_Tree] = []
        for block in body.split("Tree=")[1:]:
            kv = dict(line.split("=", 1) for line in block.splitlines()[1:] if "=" in line)
            self.trees.append(_Tree(kv))

    @classmethod
    def load(cls, path: Union[str, Path], expected_sha256: Optional[str] = None) -> "TreeModel":
        return cls(Path(path).read_bytes().decode("utf-8"), expected_sha256)

    def raw_score(self, x: Sequence[Optional[float]]) -> float:
        if len(x) != len(self.feature_names):
            raise ValueError(f"expected {len(self.feature_names)} features, got {len(x)}")
        return sum(t.value(x) for t in self.trees)

    def predict(self, x: Sequence[Optional[float]]) -> float:
        z = self.raw_score(x)
        if self.kind == "regression":
            return z
        z *= self.sigmoid
        return 1.0 / (1.0 + math.exp(-z)) if z > -700 else 0.0

    def predict_dict(self, features: Mapping[str, Optional[float]]) -> float:
        """Missing names are passed as missing values (NaN), never silently as zero."""
        return self.predict([features.get(k) for k in self.feature_names])
