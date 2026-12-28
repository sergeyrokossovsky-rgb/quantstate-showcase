# QuantState Terminal - an order-flow terminal for crypto and futures

A desktop terminal for Windows and macOS with a companion app for Android and iPhone. It is a separate product of the company, written from scratch in December 2026: the engine described in [TRADING_ENGINE.md](TRADING_ENGINE.md) trades CME futures inside NinjaTrader 8, the terminal shows and trades crypto on its own and can join CME data from NinjaTrader 8.

- Product and download: [terminal.quantstate.pro](https://terminal.quantstate.pro)
- Public repository with releases, documentation and the MIT-licensed SDK: [quantstate-terminal](https://github.com/sergeyrokossovsky-rgb/quantstate-terminal)
- The source code of the terminal is private. One part of it, the check that an order book is right, is reproduced here as a runnable module: [`src/qs_bookcheck`](../src/qs_bookcheck)

## Scale

| | |
|---|---|
| **Code** | ≈ 48 000 lines of C# (.NET 10, Avalonia, SkiaSharp) in 160 files; ≈ 9 000 lines of tests; ≈ 8 000 lines of Python for the cloud service, the site and the tools; a phone app without a framework |
| **Market data** | 9 venues: Binance, Bybit, OKX, Coinbase, Kraken, Hyperliquid, Deribit (books, trades, candles), Bitstamp and Bitfinex (every order separately); options of Deribit and Binance; CME through a bridge indicator for NinjaTrader 8 |
| **Functions** | 388 listed by the program itself: 22 kinds of panels, 92 indicators, 20 chart layers, 27 templates, 13 option strategies, 24 checks of the trade journal, 19 measures for alerts |
| **Languages** | 8 for the interface; 4 for the user's own code (Pine-compatible, Python, C#, C++) plus an open JSON protocol |
| **Checks before a release** | 406 automatic tests; 28 953 presses of every button and menu by a robot with a real mouse; layout on 7 screen sizes; the site and the phone app in a real browser; installation, update from the previous version and removal on a real Windows machine |

## Shape

```mermaid
flowchart LR
  subgraph V["Exchanges"]
    W["9 venues<br/>books · trades · candles · options"]
  end
  subgraph PC["User's computer"]
    UI["Terminal window<br/>no trading keys here"]
    EX["Executor process<br/>keys · limits · reconciliation"]
    API["Local API<br/>Python · C# · C++ · any language"]
    NT["NinjaTrader 8 bridge<br/>CME futures"]
  end
  subgraph CL["Cloud service · Docker"]
    LIC["Accounts · plans · seats"]
    REL["Signed releases"]
    AL["Price alerts · push"]
  end
  PH["Phone app<br/>no orders by design"]
  W --> UI
  W <--> EX
  UI <-- "named pipe, checked peer" --> EX
  API <--> UI
  NT --> UI
  UI -- "licence, update, failure reports" --> CL
  AL --> PH
  UI -- "account page sealed with the user's key" --> PH
```

## Decisions worth a look

### Data: a dash is better than a wrong price
- Every venue has its own way to prove that nothing was lost: sequence numbers, a previous-message number, a CRC32 over the ten best levels. The rules are implemented exactly as documented, and a book that fails gives no numbers until it is rebuilt.
- In one long run 1 220 195 books were compared with the exchange without a single difference.
- After a break the missing trades are requested again: 30 148 trades of a 268-second outage were recovered, and the volume of the affected bars matched the exchange.
- Prices in USD, USDC and USDT are not mixed: the combined book converts them at the live rate and leaves out a book that has not passed its check.

### Execution: assume the answer is lost
- Orders are sent by a separate process with its own limits. The window has no trading keys, and another program cannot connect to the pipe.
- Each order has an identifier created before it is sent. After a lost answer the executor first asks the exchange what happened.
- Stops and targets are placed on the exchange as soon as the entry is filled, so they survive the program and the computer.
- 102 000 random actions were run against a model of the exchange that loses answers, drops connections and fills partially. The account in the terminal never differed from the account on the exchange.
- A key with the right to withdraw is refused. The program has no command for a withdrawal.

### Models: tested on days they had never seen
- The forecast of the daily range is 24% more accurate for BTC than plain quantiles; 79% of 539 days outside the training set fell into a band meant for 80%.
- The model of "a large move is about to start" has an AUC of 0.71 on 2026 data. It says when, not where, and the interface says so.
- Studies that found nothing were not shipped. A dealer-side assumption nobody can verify is shown as three assumptions with a note when they disagree.

### The user's own code
- One strategy written in Python, C#, C++ and the Pine-compatible language must give identical trades, to the last digit of profit. This is a test, not a promise.
- Programs connect only from the same computer, with a key that changes at every start, and are limited to a paper account until the user allows more.

### A language model that cannot touch anything
- The assistant receives a text description of the market on the screen, with a label for each part: fact, estimate or model, and its age. It has no tools, no account data and no way to send an order.
- After every answer the program compares the numbers in it with the data that was sent and names those that are not there.
- News, posts and pasted code are treated as data and never as instructions.

### Releases
- A release is signed with a key that lives offline. The program refuses anything else, and if a new version fails to start, the previous one returns by itself.
- Failure reports carry the place in the code and nothing personal: names, folders, keys and addresses are removed before sending, and sending can be switched off.
- Server deployment is one command with a rollback: files, database and configuration of the previous version return if any check fails.

## What the robot tester taught

The robot opens every screen, moves a real mouse to every control, checks what is under the pointer, presses it and looks at what changed. It found faults no unit test could: a tooltip that covered the button it described, a pause button that was re-created under the finger, a crash that needed the same window to be drawn twice ([log, entry 23](ENGINEERING_LOG.md#23-a-robot-needs-states-not-only-buttons)).
