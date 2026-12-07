"""Forward-test record: a forecast is written *before* its outcome exists, and can be graded only after.

The table is append-only for forecasts: a forecast for the same (model, key) cannot be rewritten, and an outcome is
accepted only if it was observed after the forecast was made. This makes a live record that cannot be tuned in hindsight.
Uses only the standard library (sqlite3); pass ``":memory:"`` for tests.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Dict, Optional

_SCHEMA = """
CREATE TABLE IF NOT EXISTS forecast (
    model_sha   TEXT NOT NULL,
    key         TEXT NOT NULL,          -- e.g. instrument + bar time the forecast is about
    made_at     TEXT NOT NULL,          -- ISO-8601 UTC, when the forecast was written
    p           REAL NOT NULL,
    outcome     INTEGER,                -- 0 / 1, NULL until graded
    graded_at   TEXT,
    PRIMARY KEY (model_sha, key)
)"""


class ForwardLog:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute(_SCHEMA)

    def record(self, model_sha: str, key: str, p: float, made_at: datetime) -> bool:
        """Store a forecast. Returns False (and keeps the original) if one already exists for this key."""
        if not 0.0 <= p <= 1.0:
            raise ValueError("p must be a probability")
        cur = self.db.execute(
            "INSERT OR IGNORE INTO forecast(model_sha, key, made_at, p) VALUES (?,?,?,?)",
            (model_sha, key, made_at.isoformat(), float(p)))
        self.db.commit()
        return cur.rowcount == 1

    def grade(self, model_sha: str, key: str, outcome: int, observed_at: datetime) -> bool:
        """Attach the outcome. Refused if there is no forecast, it is already graded, or the outcome predates it."""
        row = self.db.execute("SELECT made_at, outcome FROM forecast WHERE model_sha=? AND key=?",
                              (model_sha, key)).fetchone()
        if row is None or row[1] is not None:
            return False
        if observed_at <= datetime.fromisoformat(row[0]):
            raise ValueError("outcome observed before the forecast was made - look-ahead")
        self.db.execute("UPDATE forecast SET outcome=?, graded_at=? WHERE model_sha=? AND key=?",
                        (int(bool(outcome)), observed_at.isoformat(), model_sha, key))
        self.db.commit()
        return True

    def summary(self, model_sha: str) -> Dict[str, Optional[float]]:
        """Brier score, base rate and rank AUC over graded forecasts (ties count one half)."""
        rows = self.db.execute("SELECT p, outcome FROM forecast WHERE model_sha=? AND outcome IS NOT NULL",
                               (model_sha,)).fetchall()
        pending = self.db.execute("SELECT COUNT(*) FROM forecast WHERE model_sha=? AND outcome IS NULL",
                                  (model_sha,)).fetchone()[0]
        n = len(rows)
        out: Dict[str, Optional[float]] = {"n": n, "pending": pending, "brier": None, "base_rate": None, "auc": None}
        if not n:
            return out
        out["brier"] = sum((p - y) ** 2 for p, y in rows) / n
        out["base_rate"] = sum(y for _, y in rows) / n
        pos = [p for p, y in rows if y]
        neg = [p for p, y in rows if not y]
        if pos and neg:
            wins = sum((a > b) + 0.5 * (a == b) for a in pos for b in neg)
            out["auc"] = wins / (len(pos) * len(neg))
        return out
