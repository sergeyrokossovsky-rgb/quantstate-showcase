"""Block nulls, intersection-union p-values and Holm correction."""
from __future__ import annotations

from typing import Callable, Dict, Iterable, List, Sequence

import numpy as np


def stationary_bootstrap_index(n: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """Politis-Romano stationary bootstrap of positions 0..n-1 (circular). mean_block <= 1 -> a permutation
    (every position exactly once), which is the right null for "order does not matter"."""
    if n <= 0:
        return np.empty(0, dtype=int)
    if mean_block <= 1:
        return rng.permutation(n)
    p = 1.0 / mean_block
    idx = np.empty(n, dtype=int)
    idx[0] = rng.integers(n)
    for i in range(1, n):
        idx[i] = rng.integers(n) if rng.random() < p else (idx[i - 1] + 1) % n
    return idx


def resample_within_groups(values: np.ndarray, groups: np.ndarray, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """Resample rows of ``values`` inside each group (e.g. a trading session), never across groups, so the null keeps
    each session's volatility and size while destroying the order of moves inside it."""
    values = np.asarray(values)
    out = values.copy()
    groups = np.asarray(groups)
    for g in np.unique(groups):
        pos = np.flatnonzero(groups == g)
        out[pos] = values[pos[stationary_bootstrap_index(len(pos), mean_block, rng)]]
    return out


def null_distribution(effect: Callable[[np.ndarray], float], returns: np.ndarray, groups: np.ndarray,
                      mean_block: float, k: int, seed: int = 0) -> np.ndarray:
    """Run the whole pipeline (``effect`` recomputes the label AND the outcome from returns) on k resampled paths."""
    rng = np.random.default_rng(seed)
    return np.array([effect(resample_within_groups(returns, groups, mean_block, rng)) for _ in range(k)])


def empirical_p(observed: float, null: Sequence[float]) -> float:
    """One-sided p-value with the +1 correction: (1 + #{null >= observed}) / (k + 1)."""
    null = np.asarray(null, dtype=float)
    return float((1 + np.sum(null >= observed)) / (len(null) + 1))


def iut_pvalue(observed: float, nulls_by_block: Dict[float, Sequence[float]]) -> Dict[str, object]:
    """Intersection-union test: the effect is accepted only if it beats every null; p = max over block lengths."""
    ps = {L: empirical_p(observed, v) for L, v in nulls_by_block.items()}
    return {"p_iut": max(ps.values()), "p_by_block": ps,
            "excess_over_null": {L: observed - float(np.mean(v)) for L, v in nulls_by_block.items()}}


def holm(pvalues: Iterable[float]) -> List[float]:
    """Holm step-down adjusted p-values (same order as the input), monotone and capped at 1."""
    p = np.asarray(list(pvalues), dtype=float)
    m = len(p)
    order = np.argsort(p, kind="stable")
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj.tolist()
