# Technical intelligence - market structure, measured honestly

A research programme (December 2026) to describe the market the way a discretionary trader reads a chart - swing points, higher highs and lows, breaks of structure, balance - and to find out which parts of that description carry information. The specific methods, parameters and thresholds are private; the engineering and the results are below.

## Foundation: nothing may see the future
- **Event model.** Every swing point, break or state has an event time, a confirmation time and an "available at" time (bar close plus measured data latency). A study may only use what was available at its decision time.
- **Truncation and perturbation tests** on every module: the history is cut at a random moment, or everything after it is scrambled, and the value at that moment must not change. Dozens to hundreds of moments per timeframe and scenario, with 0 violations required. The public version is [`src/qs_pit`](../src/qs_pit).
- **Planted leaks.** Known look-ahead mistakes are planted on purpose; the tests must catch all of them, so the detector itself is tested.
- **Continuous futures history.** The 1-minute series of 2019-2026 is rebuilt with a volume-based roll rule and a synchronous price adjustment, checked roll by roll.
- **Determinism.** The same snapshot computed on two machines with different library versions must match field by field. It did not at first: a new library version rounded flat windows differently, and a fixed rule now makes both agree exactly. A related look-ahead found by the truncation test is described in [log, entry 18](ENGINEERING_LOG.md#18-a-lookup-that-read-the-next-session).

## What was built
- Six swing-point methods, compared on repaint rate, confirmation delay, stability and agreement with a **blind expert review** (the reviewer marks swing points on unlabeled sessions; matching is one-to-one with time and price tolerances, scored by F1 with bootstrap intervals, and repeated days measure the reviewer's own consistency).
- A structure engine (higher highs / lows, breaks, change of character, reversal attempts, balance, sweeps) that works on top of any swing method.
- A market-state snapshot with separate axes - structure, price action, volatility (relative and long-history), change-point detection (a robust Bayesian online change-point model with a separate shock score), agreement across timeframes, data quality and readiness - each with a versioned contract and invariants checked in code.
- A chart agent and a NinjaTrader 8 indicator that draw the structure. The indicator's C# engine was checked against the Python reference on 576 cases from six years of data: **0 differences** in states, swings, events, levels and ATR.

## What the data said
| Question | Answer |
|---|---|
| Is the snapshot free of look-ahead? | **Yes.** 0 violations in the truncation tests on all timeframes; all planted leaks caught. |
| Do "balance" and "choppy" states predict what the price does next? | **No independent information.** Raw effects exist, but the same labelling machine run on session-resampled prices reproduces them (permutation and block-bootstrap nulls, intersection-union over block lengths, Holm over the hypothesis family). None of nine pre-registered hypotheses passed. |
| Does price-action add anything beyond simple range geometry? | **No.** Where it seemed to help, plain geometry (where the price sits in its recent range) explained the gain completely. |
| Then what is it for? | A map, not a signal: a consistent, point-in-time description of the market for people and agents. Research effort moves to magnitude and timing of moves, where earlier studies did find an edge. |

The method behind the second row is in [`src/qs_nulls`](../src/qs_nulls): resample inside each session, recompute the label **and** the outcome, compare with the observed effect.
