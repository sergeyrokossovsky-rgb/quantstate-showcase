<a href="https://quantstate.pro"><img src="docs/images/lab.webp" width="100%" alt="QuantState. From the raw order book to the trader's desk"></a>

# QuantState

A company that builds software for reading the market: a trading terminal, an algorithm for CME futures, analytics, and the research and cloud behind them. Founded, designed and written by one person, **Sergei Rokossovskii**, owner of **QuantState LLC** (Wyoming, USA) · [quantstate.pro](https://quantstate.pro)

This repository is the public view of the company's engineering: what each system does, at what scale, by which rules, and nine self-contained modules written to the production standard. The production code, trading logic, parameters, models and data are private.

**Contents:** [Terminal](#quantstate-terminal) · [Futures tools](#microflow-analytics-and-b2v2) · [Scale](#scale-december-2026) · [System map](#system-map) · [The parts](#the-parts) · [Research record](#research-record) · [Runnable code](#what-is-in-this-repository-runnable-code) · [News](#latest-work---december-2026)

---

## QuantState Terminal

The newest product and the one to look at first. A desktop terminal for crypto and futures, written from scratch and released in December 2026 for Windows and Mac, with an app for Android and iPhone. It shows where the large orders stand, who is trading right now, how far the day can go and what the options market expects, and it trades from the same chart.

[**Website**](https://terminal.quantstate.pro/?f=github) · [**Download**](https://terminal.quantstate.pro/download?f=github) · [**Watch it work, 74 seconds**](https://terminal.quantstate.pro/demo?f=github) · [**Repository with program files and the SDK**](https://github.com/sergeyrokossovsky-rgb/quantstate-terminal) · [**How it is built**](docs/TERMINAL.md)

<a href="https://terminal.quantstate.pro/demo?f=github"><img src="docs/images/tour.webp" width="100%" alt="The terminal at work"></a>

<table>
<tr>
<td width="33%"><img src="docs/images/flow.webp" alt="Clusters, order book and tape"><br><b>Order flow</b> of nine exchanges: clusters, a map of resting orders, one book and one tape, single orders of Bitstamp and Bitfinex</td>
<td width="33%"><img src="docs/images/options.webp" alt="Options"><br><b>Options</b> of Deribit and Binance: dealer gamma, walls, the flip, max pain, the smile, 13 strategies</td>
<td width="33%"><img src="docs/images/code.webp" alt="A strategy on the chart"><br><b>Own code</b> in Python, C#, C++ and Pine with the same trades in all four</td>
</tr>
<tr>
<td><img src="docs/images/ai.webp" alt="Assistant"><br><b>An assistant</b> that sees the open window; each number of its answer is checked against the data</td>
<td><img src="docs/images/mistakes.webp" alt="Journal"><br><b>Trading and a journal:</b> orders from the chart, limits that hold, 24 checks that price every costly habit</td>
<td><img src="docs/images/phones.webp" alt="Phone app"><br><b>A phone app</b> with charts, an order map, options and alerts, and by design without orders</td>
</tr>
</table>

**Worth a look for an engineer**
- An order book that gives no price until it is proved right by the exchange's own rules: 1,220,195 comparisons in one run, no differences. The method is public here as [`src/qs_bookcheck`](src/qs_bookcheck).
- Orders leave from a separate process that holds the keys and the limits. 102,000 random actions against a model of an exchange that loses answers: the account never differed.
- The same strategy in four languages must give identical trades to the last digit, and that is a test, not a promise.
- A robot with a real mouse presses every button of every window: 28,953 presses in the last full run.

---

## MicroFlow, Analytics and B2V2

Tools for CME index futures on NinjaTrader 8. They share one account, one licensing core and one cloud with the terminal.

| | |
|---|---|
| [**MicroFlow**](https://quantstate.pro/microflow.html) | A trading algorithm for ES, NQ, RTY and their micro contracts. It reacts to every trade and every change of the order book, runs several independent entry logics and gives a stack of risk gates the right to say no ([docs/TRADING_ENGINE.md](docs/TRADING_ENGINE.md)) |
| [**QuantState Analytics**](https://quantstate.pro/analytics.html) | The range of the day, readiness for a large move, market structure, option levels, absorption and the map of resting orders, drawn on the trader's own chart |
| [**B2V2**](https://quantstate.pro/b2v2.html) | A daily swing strategy with a perpetual licence for one computer |
| [**QS Pulse**](https://quantstate.pro/pulse.html) | A public forecast of the S&P 500 session range, fixed before the open and graded after the close, misses included ([docs/PULSE.md](docs/PULSE.md)) |

---

## Scale (December 2026)

| | |
|---|---|
| **Trading engine** | 117 C# source files, ≈ 50 000 lines - one NinjaTrader 8 strategy assembled from about 100 modules |
| **Platform code in total** | ≈ 80 000 lines of C# (engine, order-book library, indicators, installer / boot loader, market recorder) · ≈ 50 000 lines of Python on the server · ≈ 30 000 lines of Python research code · ≈ 28 000 lines of HTML / JS (admin panel, client portal, 63-page bilingual website) |
| **QuantState Terminal** | ≈ 48 000 lines of C# in 160 files plus ≈ 9 000 lines of tests · 9 venues · 388 functions · 8 interface languages · Windows, macOS, Android, iPhone ([docs/TERMINAL.md](docs/TERMINAL.md)) |
| **Cloud API** | 353 HTTP endpoints, 111 database tables, 17 market-intelligence modules (two of them frozen ML models in a live forward test), 14 Telegram-bot modules |
| **Remote configuration** | 637 typed, validated parameters per instrument, delivered over the air into running robots; separate day-session / overnight profiles |
| **Automated tests** | 860+ server-side tests in 144 files, 500 for the terminal and its cloud, plus the tests of this sample |
| **Recorded data** | ≈ 3.8 bn market events (order book + tape) · 79 GB of live engine journals (72 GB of them order-book "wall" events) · 34 GB raw research event store · 22 GB CME options open-interest history · 1-minute history 2019-2026 for ES, NQ, RTY, YM |
| **Specs and audits** | ≈ 360 written specifications, audit reports and research protocols - every change starts as a document |
| **Release cadence** | 42 releases in the current 71.0.x line alone, each in a Developer and a Commercial build, delivered through signed one-click installers and over-the-air updates |

---

## System map

```mermaid
flowchart LR
  subgraph Exchange["CME Globex"]
    MD["Futures: ES · NQ · RTY · micros"]
  end
  subgraph PC["Trading PC · NinjaTrader 8"]
    ENG["Trading engine<br/>~100 modules · 49k LOC C#"]
    DM["Depth Map<br/>order-book liquidity product"]
    FL["Feed-lag + state indicators"]
    RW["Market recorder<br/>L2/L3 book + tape"]
  end
  subgraph Cloud["Cloud · Docker · FastAPI · Cloudflare"]
    API["Robot API<br/>licence · OTA profiles · telemetry"]
    LIVE["Live index service<br/>minute bars → volatility / range / state"]
    INTEL["Market-intelligence jobs<br/>macro · earnings · options OI · daily scores"]
    ADM["Admin panel · client portal<br/>Stripe billing · invoices · partners"]
    TG["Telegram bots<br/>PNG market cards · trade alerts"]
    TC["Terminal cloud<br/>accounts · signed releases · alerts"]
  end
  subgraph Term["QuantState Terminal · Windows / macOS / phone"]
    TW["Order flow · options · models<br/>own code · assistant"]
    TX["Executor process"]
  end
  CEX["Crypto venues"] --> TW
  CEX <--> TX
  TW <--> TX
  TW <--> TC
  MD -. "NinjaTrader 8 bridge" .-> TW
  subgraph Lab["Research lab (offline)"]
    REC["Book reconstruction<br/>event store (parquet)"]
    HYP["Pre-registered studies<br/>DEV / VAL / TEST"]
  end
  MD --> ENG & DM & FL & RW
  ENG <-- "HTTPS · token" --> API
  FL -- "minute bars" --> LIVE
  LIVE --> API
  INTEL --> API & TG
  API --> ADM
  RW -- "named pipe → files" --> REC --> HYP
  HYP -- "only what passes" --> ENG
```

---

## The parts

### 1. QuantState Terminal → [docs/TERMINAL.md](docs/TERMINAL.md)
A desktop order-flow terminal for crypto and futures: nine venues with verified books, a separate executor process, models tested out of sample, the user's own code in four languages, signed releases with automatic rollback.

### 2. Trading engine (C#, NinjaTrader 8) → [docs/TRADING_ENGINE.md](docs/TRADING_ENGINE.md)
**Event-driven:** it reacts to every trade and every change of the order book, not only to bar closes.

**Pipeline:**
- normalised market data (tick, depth, 1 / 5 / 15-minute series);
- liquidity-level registry and event detectors: walls, refills / icebergs, absorption, sweeps;
- several independent entry logics, each with a **shadow** and a **combat** mode;
- a stack of gates with veto power:
  - session profiles and weekly schedule;
  - market-state filters and news windows;
  - data-lag guard;
  - risk ledger and portfolio risk;
- execution control: order lifecycle, routing to micro contracts, cancel confirmation, late-fill policy, broker reconciliation;
- exit management: stops, targets, break-even, staged trailing, time exits;
- journals of every decision, including the decisions it did **not** take.

### 3. Data platform → [docs/DATA_PLATFORM.md](docs/DATA_PLATFORM.md)
- **Continuous recording:** a dedicated recorder writes the full order book and tape of the trading session through a named pipe.
- **Engine journals:** the engine itself writes structured journals of signals, fills, price paths, shadow trades and rejected candidates.
- **Licensed history and public sources:**
  - licensed vendor history;
  - CME options open interest;
  - macro calendars (Fed, BLS);
  - SEC EDGAR / XBRL fundamentals.
- **Storage:** all of it goes into point-in-time stores, with timestamp audits.

### 4. Research lab → [docs/RESEARCH.md](docs/RESEARCH.md)
- **Pre-registered studies:** rules and acceptance criteria are written down before the data is touched.
- **Chronological DEV / VAL / TEST splits;** the TEST set is opened once.
- **Realistic costs:** commission, slippage on market and stop exits, a limit order counts as filled only on a trade-through.
- **Statistics:** day-block bootstrap and paired "variant − baseline" comparisons.
- **Negative results are recorded and acted on**, exactly like positive ones.

### 5. Cloud platform → [docs/CLOUD_PLATFORM.md](docs/CLOUD_PLATFORM.md)
- licensing with hardware binding and assembly-hash verification;
- over-the-air configuration and software updates;
- telemetry of every decision and trade;
- a live-index service that turns minute bars into volatility, range and market-state indices;
- market-intelligence jobs;
- an admin panel with session-profile editing and period reports (Excel / CSV);
- a client portal, Stripe subscriptions, PDF invoices, a partner / promo-code ledger;
- Telegram bots.

### 6. Release engineering → [docs/RELEASE_ENGINEERING.md](docs/RELEASE_ENGINEERING.md)
- **Two builds from one code base:** Developer (full diagnostics and research taps) and Commercial (slim, obfuscated, without models on disk).
- **Assembly hashes** are registered on the server before a release can go live.
- **One-click installers** with SHA-256 manifests, staged over-the-air updates and integrity checks of the deployed sources.

### 7. QS Pulse - a forecast graded in public → [docs/PULSE.md](docs/PULSE.md)
Every trading day at 9:35 ET an 80% band for the S&P 500 session range is fixed and graded after the close, misses included. Out-of-sample 2025-26: 81.3 % of 439 sessions inside the band, 28 % lower volatility-forecast error than the VIX-implied forecast. Cards go to X and Facebook after approval.

### 8. Agent platform → [docs/AGENT_PLATFORM.md](docs/AGENT_PLATFORM.md)
19 software agents with code-enforced rights, hash-bound approvals, a tamper-evident audit chain and budget caps; research runs through a pre-registered, independently validated pipeline.

### 9. Technical intelligence → [docs/TECHNICAL_INTELLIGENCE.md](docs/TECHNICAL_INTELLIGENCE.md)
A point-in-time market-structure engine, a blind expert-review benchmark, permutation nulls - and an honest negative result.

### 10. Engineering log → [docs/ENGINEERING_LOG.md](docs/ENGINEERING_LOG.md)
Real production incidents and research traps, how they were found and what rule each one added - for example:
- a 12-hour timestamp shift;
- a look-ahead bias that made a filter look 11-14 ticks better than it was;
- limit orders silently expiring on 1-minute charts;
- a database migration that failed without a sound;
- a perfect-foresight test that saved a data subscription;
- a signal journal that was a different strategy family than assumed.

---

## Engineering principles
- **Point-in-time data only.** No feature may see the future. Splits are chronological; the test set is opened once.
- **Baselines and acceptance criteria before experiments.** A model that does not beat its baseline does not ship, however good the charts look.
- **Shadow mode first.** A new filter or logic journals what it *would* have done next to every real decision, often for weeks, before it is allowed to act.
- **Safety layers have veto power** over signal layers: risk limits, broker-side stops, naked-position checks, the data-lag guard.
- **Every live component degrades gracefully.** If the server or a data feed is unavailable, the robot falls back to fixed rules instead of stopping or guessing.
- **Everything observable.** Structured logs, per-minute performance counters, telemetry, period reports and alerts.
- **Fact-based audits.** External reviews (human and AI) are checked point by point against data, never accepted or rejected wholesale.

---

## Research record

| Question | Answer on held-out data |
|---|---|
| Can the **scale** of the next hour (volatility, range) be predicted? | **Yes.** Forecast error (QLIKE) is 0.55 / 0.57 / 0.69 of the implied-volatility baseline for ES / NQ / RTY on 2025-26 data that was never used for fitting. |
| Can the **start of a large move** (timing, no direction) be anticipated? | **Yes, as a probability.** ROC AUC 0.71-0.84 across the Asian, European and US sessions on held-out years. |
| Does that timing index make a fade-type entry profitable as a filter? | **Not proven.** On the historical proxy it did not pass. It runs in shadow mode inside the engine until live evidence decides. |
| Does "the day has covered its expected range" mean "it will reverse"? | **No.** Remaining expansion is predictable; a reversal is not. Exhaustion ≠ reversal. |
| Would a live options feed give better price levels than yesterday's open interest? | **No.** Even levels built from same-day volume (deliberate look-ahead) were no better than random prices. Not bought. |
| Is a quiet market better for fade entries? | **Better, not enough.** Fades in a quiet market lose far less than in an active one, but still do not cover costs on 2022-26. Used only as a protective gate in a demo test. |
| Do market-structure states (balance, choppy) predict the next move? | **No independent information.** The raw effects are reproduced by the same labelling machine run on session-resampled prices; 0 of 9 pre-registered hypotheses passed. |
| Does price action add anything beyond simple range geometry? | **No.** Where it seemed to help, the position of price in its recent range explained the gain completely. |
| Do frozen models behave the same in production as in research? | **Yes, exactly.** Server-side evaluation reproduces research predictions with zero difference; models are pinned by SHA-256 and forward-tested in shadow. |

Details and the protocol are in [docs/RESEARCH.md](docs/RESEARCH.md).

---

## What is in this repository (runnable code)

| Module | What it shows | Tests |
|---|---|---|
| [`src/qs_range`](src/qs_range) | **Daily range and volatility forecasting:**<br/>• HAR-X and quantile regression with non-crossing quantiles;<br/>• implied-volatility baseline;<br/>• QLIKE, pinball loss, coverage, Diebold-Mariano, Brier skill, ECE;<br/>• exceedance probabilities consistent with the quantiles.<br/>`intraday.py` - next-hour volatility and range from minute bars. | `test_qs_range.py`, `test_qs_intraday.py` |
| [`src/qs_pulse`](src/qs_pulse) | **Public forecast record:**<br/>• rule-based NYSE calendar (holidays, observed days, early closes);<br/>• grading of a published band (inside / above / below) and coverage;<br/>• trade-record metrics in ticks per contract after costs, Sharpe only from 20 days. | `test_qs_pulse.py` |
| [`src/qs_feedlag`](src/qs_feedlag) + [`ninjascript/FeedLagMonitor.cs`](ninjascript/FeedLagMonitor.cs) | **Is the market data late, and why?**<br/>• NinjaTrader 8 indicator: trade-time vs clock baseline, price vs bid/ask, hysteresis;<br/>• episode classifier: shared (network / PC) vs local (one instrument). | `test_qs_feedlag.py` |
| [`src/qs_gate`](src/qs_gate) | **"State opens a window, the trigger acts inside it":**<br/>• threshold-armed permission window with re-arming and fill-based allowance;<br/>• DST-safe exit deadline stamped on the position at entry. | `test_qs_gate.py` |
| [`src/qs_modelserve`](src/qs_modelserve) | **A frozen model in production, without the ML library:**<br/>• pure-Python evaluator of gradient-boosted trees saved in LightGBM text format, including missing-value rules;<br/>• SHA-256 pinning - a different file is refused;<br/>• forward-test record: a forecast is written before its outcome and cannot be rewritten or graded with earlier data. | `test_qs_modelserve.py` (parity with the library runs when `lightgbm` is installed) |
| [`src/qs_pit`](src/qs_pit) | **Point-in-time checks:**<br/>• truncation test (cut history at t, the value at t must not change);<br/>• future-perturbation test;<br/>• four planted look-ahead leaks that the tests must catch;<br/>• session-anchored bars with an explicit bar-close time. | `test_qs_pit.py` |
| [`src/qs_nulls`](src/qs_nulls) | **Is an effect more than its mechanism?**<br/>• stationary bootstrap / permutation inside each session;<br/>• null distributions that recompute label and outcome;<br/>• intersection-union p-value over block lengths, Holm correction;<br/>• positive and negative controls. | `test_qs_nulls.py` |
| [`src/qs_bookcheck`](src/qs_bookcheck) | **Is this order book right?**<br/>• joining a snapshot with the stream and finding gaps (Binance, OKX rules);<br/>• CRC32 over the ten best levels (Kraken), checked against the documented example;<br/>• a state machine that gives no price while the book is not proved;<br/>• a simulated exchange with lost, swapped and damaged messages. | `test_qs_bookcheck.py` |
| [`src/qs_cards`](src/qs_cards) | Market-state card: Jinja2 → PNG via headless Chromium, with a plain-text fallback. | `test_qs_cards.py` |

```bash
pip install -r requirements.txt
pytest -q                     # 45 tests, offline, synthetic data
python examples/run_demo.py   # forecasting scorecard with an honest PASS / FAIL verdict
```

---

## Latest work - December 2026

- **QuantState Terminal is out.** A desktop terminal written from scratch: order flow of nine crypto venues with verified books, options, a scanner of the whole market, own code in four languages, an assistant whose every number is checked, trading through a separate executor process, and a phone app that by design cannot send an order. Before a release a robot with a real mouse presses every button: 28 953 presses in the last run. See [docs/TERMINAL.md](docs/TERMINAL.md) and the [public repository](https://github.com/sergeyrokossovsky-rgb/quantstate-terminal) with downloads and the MIT-licensed SDK.
- **New public module [`src/qs_bookcheck`](src/qs_bookcheck):** the rules by which an order book is proved right (sequence numbers, previous-message numbers, CRC32), a book that gives no price while it is not proved, and a simulated exchange with planted faults.
- **Three more engineering-log entries** (23-25): an answer that lost its last lines, a window that could not be visible, and why a robot tester needs states.
- **One licensing core, four products.** The algorithm now comes in two plan classes: Full, and Micro (micro contracts only, at most five robot contracts at a time). The plan class travels inside the signed licence and is enforced by the engine across every chart of the NinjaTrader process, so it cannot be changed on the client side. The analytics tools became a product of their own (licensed by the account e-mail and a bound computer, no robot required), and a daily swing strategy ships as a standalone strategy with a perpetual one-computer licence. Subscriptions and one-time purchases run through the same Stripe integration; a refund revokes the perpetual licence automatically.
- **Live data without holes.** The cloud's market-state indices are built from minute bars streamed by the trading PC. When that PC or its feed is off, the indicator now backfills the missed minutes from the platform's own history on reconnect; the server accepts them only into empty minutes and recomputes the indices for exactly those minutes ([log, entry 21](docs/ENGINEERING_LOG.md#21-backfill-that-never-overwrites-the-truth)).
- **A forecast check customers can see.** The product page shows the next-hour range forecast against the realised range, rebuilt from live server data three times a week; the hit rate printed on the chart is computed by the script, not typed in.
- **Two new engineering-log entries** (21-22): a backfill that never overwrites live data, and a plan list that could have charged the wrong plan.
- **An agent platform runs the company.** 19 software agents (research lead, independent validator, data steward, risk monitor, release engineer, compliance guard, support, sales, content, supervisor and others) with rights enforced in code, hash-bound owner approvals, a tamper-evident audit chain and hard budget caps. Research runs as a pipeline: pre-registration, approval, GPU run, independent validation, knowledge-base update. See [docs/AGENT_PLATFORM.md](docs/AGENT_PLATFORM.md).
- **Technical intelligence, measured honestly.** A point-in-time market-structure engine (swing points, breaks of structure, balance, change-point detection) with a blind expert-review benchmark. Its headline result is negative and is published as such: the structure states carry no information beyond the mechanism that produces them. It is kept as a map for people and agents, not as a signal. See [docs/TECHNICAL_INTELLIGENCE.md](docs/TECHNICAL_INTELLIGENCE.md).
- **Structure on the chart.** A NinjaTrader 8 indicator computes the structure locally on the user's own data; its C# engine matches the Python reference on 576 cases with 0 differences.
- **Two new public modules:** [`src/qs_pit`](src/qs_pit) (truncation / perturbation tests, planted leaks, session-anchored bars) and [`src/qs_nulls`](src/qs_nulls) (within-session block nulls, intersection-union p-values, Holm).
- **Engineering-log entries** 18-20: a lookup that read the next session, a compiler cache on a read-only share, and a knowledge base that already knew the answer.

---

## Latest release - 71.0.42 (24 November 2026)

What changed in the engine, the cloud and the owner's tools in this release (described at the level of design; logic and thresholds stay private):
- **Market intelligence on the chart (owner's build).** Three NinjaTrader 8 indicators show the cloud's market-state layer next to price: zones of the expected day range, how much of it is already covered, and a readiness-for-a-large-move index with a second, independent ML estimate. They need no extra libraries, poll the server on a schedule aligned to bar closes, and show the age of every value.
- **Frozen models served in shadow.** Two gradient-boosted tree models (day type; start of a large move) run on the API server with a pure-Python evaluator, pinned by SHA-256, with bit-for-bit feature parity against research. Every forecast is stored before its outcome is known - a live forward test, not a back-test. The public version of the evaluator is in [`src/qs_modelserve`](src/qs_modelserve).
- **Quiet-market protective gate.** An optional gate can refuse new entries while the market is "hot". A refused trade is not lost from view: it is managed virtually and journalled as a shadow trade, so the cost and benefit of the gate are measured on live data. It is switched per session profile from the admin panel and starts on a demo account.
- **Readiness index on its own history.** The engine now builds the index from its own extended-hours minute series, so the value no longer depends on the client's chart settings ([log, entry 17](docs/ENGINEERING_LOG.md#17-an-index-that-depended-on-the-clients-chart)).
- **Execution and journals.** Exit management matches its orders by side and tag; the grace period for attaching a protective stop follows the measured broker acceptance time; market-state indices are now stamped on the order-book event journal and on every gate decision.
- **Research behind it** - eight new write-ups in the [engineering log](docs/ENGINEERING_LOG.md#10-paying-for-live-data---the-oracle-test-first) (entries 10-17) and three new rows in the research record below.

---

## Not included (proprietary)
- trading logics and their parameters;
- order-book registry and detectors;
- index and ML models and their coefficients;
- licensing internals, customer and billing data;
- infrastructure addresses and credentials;
- licensed market data.

## Contact
Sergei Rokossovskii · Founder, QuantState LLC · [quantstate.pro](https://quantstate.pro) · support@quantstate.pro
