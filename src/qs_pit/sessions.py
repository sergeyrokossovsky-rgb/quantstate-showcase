"""Session-anchored bars with an explicit bar-close time.

CME equity-index futures trade a Globex session from 17:00 to 16:00 Chicago time; the session belongs to the NEXT
calendar date (the "trading date"). Higher-timeframe bars are anchored at the session start and clipped at its end, so
a 4-hour bar series is 17-21, 21-01, 01-05, 05-09, 09-13, 13-16. Every bar carries ``bar_close`` (UTC), which makes the
availability rule explicit: a bar may be used at time t only if ``bar_close + latency <= t``.
"""
from __future__ import annotations

import pandas as pd

CT = "America/Chicago"


def session_bars(m1: pd.DataFrame, minutes: int, start: str = "17:00", end: str = "16:00", tz: str = CT) -> pd.DataFrame:
    """Aggregate 1-minute OHLCV bars (UTC index = bar open) into ``minutes`` bars anchored at the session start.

    Returns columns open, high, low, close, volume, td (trading date), bar_close (UTC); index = bar open (UTC).
    """
    if m1.index.tz is None:
        raise ValueError("index must be tz-aware (UTC)")
    loc = m1.index.tz_convert(tz)
    sh, sm = (int(x) for x in start.split(":"))
    eh, em = (int(x) for x in end.split(":"))
    smin, emin = sh * 60 + sm, eh * 60 + em
    mod = loc.hour * 60 + loc.minute
    since = (mod - smin) % 1440                                   # minutes since the session start
    td = pd.DatetimeIndex((loc - pd.to_timedelta(since, unit="m")).date) + pd.Timedelta(days=1)
    k = since // minutes
    g = m1.groupby([pd.Index(td, name="td"), pd.Index(k, name="k")], sort=True)
    out = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                        "close": g["close"].last(), "volume": g["volume"].sum()})
    tdv = pd.DatetimeIndex(out.index.get_level_values("td"))
    kv = out.index.get_level_values("k").to_numpy()
    s0 = (tdv - pd.Timedelta(days=1) + pd.Timedelta(minutes=smin)).tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward")
    open_t = s0 + pd.to_timedelta(kv * minutes, unit="m")
    s_end = (tdv + pd.Timedelta(minutes=emin)).tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward")
    full_close = (open_t + pd.Timedelta(minutes=minutes)).tz_convert("UTC")
    s_end = s_end.tz_convert("UTC")
    close_t = full_close.where(full_close <= s_end, s_end)          # clipped at the session end (no int64 tricks:
    out.index = open_t.tz_convert("UTC")                             # pandas 3 may use other time units)
    out.index.name = "ts"
    out["td"] = tdv
    out["bar_close"] = close_t
    return out


def closed_by(bars: pd.DataFrame, t, latency_s: float = 0.0) -> pd.DataFrame:
    """Bars available at time t: closed and delivered (bar_close + latency <= t)."""
    t = pd.Timestamp(t)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    return bars[bars["bar_close"] + pd.Timedelta(seconds=latency_s) <= t]
