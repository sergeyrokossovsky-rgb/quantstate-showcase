# Engineering log - incidents and research traps

Short write-ups of real problems: how each was found and the rule it added. Specific trading parameters are omitted.

## 1. The 12-hour shift
**Symptom.** Order-book events from the recorder lined up with price moves "too well" on some days and not at all on others.

**Cause.** On some rows, the conversion between exchange time and UTC was off by exactly 12 hours (AM / PM).

**Fix.**
- Each row is corrected by rounding its offset to the nearest 12 hours.
- Then every recorded bar is cross-checked against vendor bars: 99.6-100 % exact close match.

**Rule.** Before any analysis, check what each timestamp column means against an independent source.

## 2. The look-ahead that was worth 11-14 ticks
**Symptom.** An oscillator-based filter improved a live logic by 11-14 ticks per trade in research.

**Cause.** The higher-timeframe bars were labelled and closed on the right. At the minute of entry, the "last closed bar" already contained that minute.

**Fix.**
- Left-closed, left-labelled resampling.
- The value is used only after the bar has closed.
- The feature is recomputed on data truncated at *t* - the effect disappeared.

**Rule.** Every resample and rolling feature is checked by truncation.

## 3. Limit orders that expired on 1-minute charts
**Symptom.** A client's robot logged entries that never reached the broker book for more than a minute.

**Cause.** Managed entry orders in NinjaTrader expire at the close of the bar of the series they were placed on. The owner runs 5-minute charts; the client ran a 1-minute chart.

**Fix.**
- All entry orders are now live until cancelled. The engine cancels them itself (time-to-live, distance abandon, limit timeout, time exit).
- Any cancel the engine did not request is detected immediately and resets state; before, the engine waited about 3 minutes for a timeout.
- The chart time frame is logged at start.

**Rule.** A platform default that depends on the user's chart is a production risk. Make it explicit.

## 4. A migration that failed without a sound
**Symptom.** Two new market-state cards in the admin panel stopped updating right after a deploy.

**Cause.** The first deploy created the table without a column that the second version writes. The insert failed on every minute, and the exception was swallowed.

**Fix.**
- An explicit migration plus a back-fill.
- A printed error with the bar time.
- A "data is stale" badge driven by the age of the last row.
- A test that starts from the old schema.

**Rule.** Every background job logs failures loudly, and every UI value shows its age.

## 5. A data-lag guard that cried wolf
**Symptom.** Dozens of false three-second lag alarms per night.

**Cause.** A few non-trade events carried a local-clock stamp about 18 s ahead of exchange time. They pulled the minimum-based baseline negative.

**Fix.**
- Measure trades only.
- Clamp the baseline at zero.
- Require the lag on consecutive trades and hold it for a few seconds.
- Add hysteresis on recovery.

**Rule.** Robust statistics on the right population, not on everything that has a timestamp.

## 6. A time exit lost at the session boundary
**Risk found in review.** An overnight position should close at the US open. At that moment the configuration switches to the day-session profile, which has a different exit time.

**Fix.**
- The deadline is computed in exchange time (DST-safe) and stamped on the position at entry.
- New entries are refused in the quiet period right after the exit time.

**Rule.** A property of a trade belongs to the trade, not to the configuration that happens to be active.

## 7. Selection artefacts that look like edge
**Trap.** Removing any subset of trades from a losing strategy improves its average. A filter that "removes the worst trades" can look like a PASS even if it is random.

**Fix.** Every removal filter is compared with removing the same number of trades at random (permutation control), on paired days.

**Rule.** "Better than before" is not evidence; "better than a random rule of the same size" is.

## 8. A biased intraday metric
**Trap.** The within-day correlation between a feature and the outcome was mechanically biased: both depend on the time already elapsed in the day.

**Fix.** Cross-day correlation computed separately for each time slot.

**Rule.** Make sure the metric is not measuring the clock.

## 9. A model boundary that faked a new signal
**Symptom.** A session-aware index (separate overnight and day models) dropped to zero for 30 minutes before the day-session open and then jumped back. A filter downstream read the dip as "the index went quiet", re-armed and raised a "new" signal, although the market move simply continued.

**Cause.** The overnight label required a move to finish before the day session opens. In the last half-hour of the night such a move is impossible by construction, so the model correctly predicted zero - for a question nobody was asking at that time.

**Fix.**
- The day model takes over earlier: the switch time is a setting, and the default was chosen after a visual review.
- At the switch, the history shows no case where an active overnight signal falls below the day threshold.

**Rule.** When two models hand over, check the hand-over on history: the score must not create events that only exist because of the label definition.

## 10. Paying for live data - the oracle test first
**Question.** Would a live options feed (intraday volume by strike) produce better price levels than yesterday's open interest? The subscription plus exchange licensing would be a recurring cost.

**Test.** Live data cannot know more than the full-day result. So the levels were built from the **same-day** volume - known only after the close, a deliberate look-ahead - and treated as the best a live feed could ever do. Touch-and-reaction outcomes were compared with yesterday's open interest and with random round-number prices, with a protocol fixed before the run.

**Result.** Even the look-ahead levels were no better than random prices. The subscription was not bought.

**Rule.** Before paying for faster or richer data, test a perfect-foresight version of it. If the oracle does not help, the real feed cannot.

## 11. Counting signals instead of trades
**Symptom.** A market-state filter looked worth about +3 ticks per signal for a breakout logic.

**Cause.** The logic emits dozens of repeated signals during one strong move. A single good move was counted 20-30 times.

**Fix.** Re-run with the engine's real constraint - one position at a time. The effect went to slightly negative.

**Rule.** Evaluate at the level the engine actually trades: positions, not signals.

## 12. A label that was an echo
**Symptom.** Trades where the opposing liquidity was "pulled" looked much better than trades where it was consumed - a tempting entry signal.

**Cause.** The label was measured over the 60 seconds **after** the signal. An order-by-order replay showed the liquidity rarely disappears before price leaves the level; mostly it is partly cancelled after the move has already happened. The label described the outcome, not a cause.

**Rule.** For any "event → outcome" pattern, check the order of events at the finest resolution available before treating it as a signal.

## 13. Knowing what a signal is - from the code that emits it
**Symptom.** Several studies treated a journal of entry signals as one strategy family.

**Cause.** The journal mixed two families; 99.8 % of rows belonged to the other one (a breakout entry rather than a fade). Conclusions were right as statistics and wrong in meaning.

**Fix.**
- Signal semantics are now verified against the emitting source code and replayed market data before analysis.
- Earlier conclusions were re-labelled in the knowledge register; one candidate was closed.

**Rule.** Before analysing a dataset of signals, confirm from the code what each row is.

## 14. A shadow model without the ML library
**Problem.** Frozen tree models had to run on a small API server that does not ship the training library.

**Solution.**
- A short pure-Python evaluator for the saved model text; exact parity with the library on 10 000 random rows.
- The feature pipeline was ported and checked bit-for-bit against research features on 500 random historical points.
- Model files are pinned by SHA-256 and refused at start on mismatch; predictions are written before outcomes are known (forward test).

**Rule.** A model in production is a file with a hash and a parity test, not a notebook.

## 15. A 94 % win rate is a risk signature
**Case.** A public track record with 94 % winning trades on index futures.

**Analysis.** Average loss about five times the average win, adverse excursion many times the final profit, fractional average entry prices (position built while price moved against it), losers held for days. Re-testing the first entry alone with a fixed stop and target showed no edge.

**Rule.** Separate the entry from the position sizing. A high win rate produced by averaging down is not an edge.

## 16. An indicator that compiled and stayed empty
**Symptom.** New chart indicators compiled without a single error but drew nothing on the owner's platform.

**Cause.** The developer-only code was wrapped in a conditional-compilation symbol. The symbol was defined in the IDE project file, but the trading platform compiles the sources with its own compiler, which never reads that file. The whole body of the indicators was silently compiled out.

**Fix.**
- Developer-only blocks now use the inverse switch: they are excluded only when the release build explicitly defines its symbol, which the build script always does.
- Each indicator shows a status line (waiting for data / data age / error) instead of an empty panel.

**Rule.** A build switch must be verified in the environment that actually compiles the code, not in the one where it was written.

## 17. An index that depended on the client's chart
**Symptom.** The same market-state index inside the engine showed different values on different PCs at the same minute.

**Cause.** It was computed from the chart's own series. Its history depended on what the user had loaded: time frame, session template, number of days.

**Fix.**
- The engine adds its own 1-minute series with a fixed extended-hours session template and a fixed history length, independent of the chart.
- The series, its session template and the loaded history are written to the start-up log, so a support case starts from facts.

**Rule.** The same lesson as entry 3: anything a decision depends on must not depend on how the client set up the chart.

## 18. A lookup that read the next session
**Symptom.** The truncation test of a market-state snapshot failed on a handful of moments, all at the first bar of a session: cut the history at that moment and one field changed.

**Cause.** A per-session table was looked up with a positional index. For a session that had no row yet, the lookup returned "-1", which in Python means "the last row" - a session from the future.

**Fix.**
- Explicit lookups that return "missing" instead of a position, and a regression test that cuts history exactly at session starts.
- Field-by-field comparison of snapshots across two environments (different library versions) is now part of every release of the research code.

**Rule.** Every "previous value" lookup is a potential look-ahead; test it at the boundaries, not only in the middle of the data.

## 19. A compiler cache on a read-only share
**Symptom.** Research jobs on the GPU PC sometimes hung at start-up for many minutes before doing anything.

**Cause.** The JIT compiler tried to keep its cache next to the source files, which the GPU PC reads from a read-only network share. The cache lookup waited instead of failing.

**Fix.** The job runner sets a local cache directory for every job; a switch disables the on-disk cache entirely. Start-up time went back to about 2 seconds over consecutive runs.

**Rule.** A worker that reads code from a share must never write next to it - caches, logs and temp files go to local disk.

## 20. The knowledge base already knew
**Case.** A pre-registered study of market-state labels ended negative: the effects were reproduced by the nulls. Only afterwards did a check against the research knowledge base show two earlier studies of the same question, both rejected for the same reason.

**What else it showed.** Cross-checking the C# port of the structure engine against Python found a bug in the **reference**: when a swing high and a swing low were confirmed on the same bar and one of them was later replaced, the other disappeared too. Only the chart was affected; the fix came with a regression test.

**Rules.**
- Every new protocol cites the knowledge-base records it overlaps with before any data is touched; the research-lead agent does this automatically.
- A port is not only a copy: a disagreement between two implementations is investigated on both sides.

## 21. Backfill that never overwrites the truth
**Symptom.** The live index history had gaps of several hours whenever the trading PC was restarted or lost its data connection, and the charts built on it showed "stale" exactly when someone looked.

**Cause.** Minute bars were built only from the live tick stream. Nothing re-sent the minutes the PC never saw.

**Fix.**
- On going live, and when a lost price feed comes back, the indicator sends the closed 1-minute bars of its own history for the last 24 hours, marked as backfill.
- The server stores them only in empty minutes. A live bar (it carries aggressor volume and feed lag, a history bar does not) is never replaced; a later live bar does replace a backfill one. Every bar now records its source.
- Indices are recomputed only for minutes that still have none, so a retried batch does nothing twice. The live 5-minute model is not recomputed for the past: it is defined as a live decision.
- The first run filled about four hours of missed minutes in three batches.

**Rule.** Backfill is a repair, not a second source of truth: it may fill holes, never rewrite what was observed live, and it must be safe to repeat.

## 22. A plan list that could charge the wrong plan
**Symptom.** A test purchase of the new micro plan from an existing customer account showed the right price at the top of the checkout page and a different plan in the drop-down below it.

**Cause.** For returning and private-plan customers the list of plans was replaced by their own continued plan. The plan they had just chosen was not in the list, so the form would have submitted the old one.

**Fix.**
- The plan the customer chose is always in the list, and the micro plan is always offered.
- A second guard on the server refuses to sell the analytics package to an account whose paid algorithm plan already includes it.
- Both were found by walking purchases to the payment page on the live system before launch, and are covered by tests.

**Rule.** Every selector must contain the value that brought the user to the page; test purchases go all the way to the payment page, with real accounts of every type.

## 23. The answer that lost its last lines
**Symptom.** Long answers of the assistant in the terminal ended mid-sentence, only sometimes and never in tests.

**Cause.** Parts of a streamed answer were passed to the interface through a queue. When the stream ended, the complete text was drawn at once, and then the queue delivered the last two or three earlier parts, which overwrote it with a shorter version.

**Fix.**
- A finished answer sets a flag, and late parts are dropped.
- The check now runs a real conversation against a local model server and requires the text on the screen to be equal to the text received.

**Rule.** When something streams and something else completes it, the order of arrival is part of the contract. Compare what the user sees with what was sent, not only what was sent with what was received.

## 24. A window that could not be visible
**Symptom.** The release check reported that the freshly installed program had no window. By hand it always had one.

**Cause.** Checks on the build machine run as a service. Windows gives services a session without a desktop, and there no window is ever "visible", although it exists, is drawn and answers.

**Fix.** The check asks for what can be true in that session: the window exists, has the right title and answers a message within a second.

**Rule.** A check that cannot pass is as useless as a check that cannot fail. Run it once against a known good case before trusting its verdict.

## 25. A robot needs states, not only buttons
**Symptom.** A user pressed one item in the list of a start window and the program closed with "The Control already has a parent". The robot tester had pressed every item of the same list without an error.

**Cause.** The list reused one control. The first drawing was fine, the second one put a control that already belonged to the old tree into a new one. The robot had always met the window in its first state.

**Fix.**
- Controls of that window are created for each drawing, and an error in the interface no longer closes the program: it is caught, recorded and reported.
- The robot walks through the start window in every state: first run, second run, signed out, trial ended, update waiting.

**Rule.** Coverage of an interface is states times actions. A list of pressed buttons says nothing about the states they were pressed in.
