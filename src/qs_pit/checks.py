"""Truncation and future-perturbation tests for point-in-time features.

A feature is a function ``fn(df) -> pd.Series`` (same index as ``df``). It is point-in-time (PIT) if its value at t
depends only on rows with index <= t.
"""
from __future__ import annotations

from typing import Callable, Dict, Iterable, List, Optional

import numpy as np
import pandas as pd

Feature = Callable[[pd.DataFrame], pd.Series]


def _same(a: float, b: float, atol: float, rtol: float) -> bool:
    if (a is None or (isinstance(a, float) and np.isnan(a))) and (b is None or (isinstance(b, float) and np.isnan(b))):
        return True
    return bool(np.isclose(a, b, atol=atol, rtol=rtol))


def truncation_test(fn: Feature, df: pd.DataFrame, moments: Iterable, atol: float = 0.0, rtol: float = 0.0,
                    max_details: int = 5) -> Dict[str, object]:
    """Recompute ``fn`` on ``df`` truncated at each moment t and compare the value at t with the full-history run.

    Any difference means the full-history value used rows after t (look-ahead). Note the converse is not guaranteed:
    a feature that peeks into the future may still agree at a moment where the future happens to be harmless, which
    is why several moments (and ``perturbation_test``) are used.
    """
    full = fn(df)
    bad: List[dict] = []
    moments = list(moments)
    for t in moments:
        part = fn(df.loc[:t])
        a, b = full.loc[t], part.loc[t]
        if not _same(a, b, atol, rtol):
            bad.append({"t": t, "full": a, "truncated": b})
    return {"moments": len(moments), "violations": len(bad), "ok": not bad, "details": bad[:max_details]}


def perturbation_test(fn: Feature, df: pd.DataFrame, moments: Iterable, columns: Optional[List[str]] = None,
                      scale: float = 10.0, seed: int = 0, atol: float = 0.0, rtol: float = 0.0) -> Dict[str, object]:
    """Add large random noise to every row after t (in ``columns``) and check that the value at t is unchanged."""
    rng = np.random.default_rng(seed)
    cols = columns or [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    base = fn(df)
    bad: List[dict] = []
    moments = list(moments)
    for t in moments:
        noisy = df.copy()
        after = noisy.index > t
        noisy.loc[after, cols] = noisy.loc[after, cols] + rng.normal(0.0, scale, (int(after.sum()), len(cols)))
        v = fn(noisy).loc[t]
        if not _same(base.loc[t], v, atol, rtol):
            bad.append({"t": t, "clean": base.loc[t], "perturbed": v})
    return {"moments": len(moments), "violations": len(bad), "ok": not bad, "details": bad[:5]}


def planted_leaks(col: str = "close", window: int = 20) -> Dict[str, Feature]:
    """Four classic look-ahead mistakes, used to prove that the tests above catch them.

    next_value     - shift(-1): tomorrow's value as today's feature
    centered_mean  - rolling(center=True): half of the window is in the future
    full_zscore    - standardised with the mean / std of the whole sample, future included
    future_max     - the maximum of the next ``window`` rows (a typical label leaking into features)
    """
    return {
        "next_value": lambda d: d[col].shift(-1),
        "centered_mean": lambda d: d[col].rolling(window, center=True, min_periods=1).mean(),
        "full_zscore": lambda d: (d[col] - d[col].mean()) / d[col].std(),
        "future_max": lambda d: d[col][::-1].rolling(window, min_periods=1).max()[::-1],
    }
