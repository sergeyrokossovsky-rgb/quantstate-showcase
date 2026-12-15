import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from qs_pit import closed_by, perturbation_test, planted_leaks, session_bars, truncation_test  # noqa: E402


def _prices(n=400, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2024-01-02", periods=n, freq="D")
    return pd.DataFrame({"close": 100 + np.cumsum(rng.normal(0, 1, n))}, index=idx)


def test_clean_features_pass_both_tests():
    df = _prices()
    moments = df.index[50:350:25]
    for fn in (lambda d: d["close"].rolling(20).mean(), lambda d: d["close"].ewm(span=10).mean(),
               lambda d: d["close"].expanding().max()):
        assert truncation_test(fn, df, moments, atol=1e-9)["ok"]
        assert perturbation_test(fn, df, moments, atol=1e-9)["ok"]


def test_every_planted_leak_is_caught():
    df = _prices()
    moments = df.index[50:350:25]
    caught = {name: not (truncation_test(fn, df, moments, atol=1e-9)["ok"] and perturbation_test(fn, df, moments, atol=1e-9)["ok"])
              for name, fn in planted_leaks().items()}
    assert caught == {"next_value": True, "centered_mean": True, "full_zscore": True, "future_max": True}


def test_session_bars_anchor_clip_and_availability():
    # two Globex sessions of 1-minute bars, 17:00-16:00 CT
    idx = []
    for d in ("2024-03-04", "2024-03-05"):
        s = (pd.Timestamp(d) - pd.Timedelta(days=1) + pd.Timedelta(hours=17)).tz_localize("America/Chicago").tz_convert("UTC")
        idx.append(pd.date_range(s, periods=23 * 60, freq="1min"))
    idx = idx[0].append(idx[1])
    m1 = pd.DataFrame({"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 1.0}, index=idx)
    b4 = session_bars(m1, 240)
    first = b4[b4["td"] == pd.Timestamp("2024-03-04")]
    assert len(first) == 6                                                      # 17-21, 21-01, 01-05, 05-09, 09-13, 13-16
    ct_close = first["bar_close"].dt.tz_convert("America/Chicago")
    assert [t.strftime("%H:%M") for t in ct_close] == ["21:00", "01:00", "05:00", "09:00", "13:00", "16:00"]
    t = pd.Timestamp("2024-03-04 07:30").tz_localize("America/Chicago")
    avail = closed_by(b4, t)
    assert avail["bar_close"].max() <= t.tz_convert("UTC") and len(avail) == 3   # the 05-09 bar is still open
