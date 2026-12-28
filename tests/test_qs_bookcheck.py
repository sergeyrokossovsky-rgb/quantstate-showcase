import sys
from decimal import Decimal as D
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from qs_bookcheck import BinanceFutures, Book, Exchange, KrakenV2, PrevId, State, Update, with_fault  # noqa: E402

N = 60


def _run(rule, seed, crc=False, fault=None, at=20):
    """The same stream twice: the exchange keeps the truth after each message, the client gets a spoiled copy."""
    x = Exchange(seed, crc=crc)
    snap, ms, truth = x.snapshot(), [], []
    for _ in range(N):
        ms.append(x.step())
        truth.append((dict(x.truth.bids), dict(x.truth.asks)))
    b = Book(rule, 40)
    b.snapshot(**snap)
    return b, truth, with_fault(ms, at, fault) if fault else ms


def test_documented_example_of_the_exchange():
    bids = [("45283.5", "0.10000000"), ("45283.4", "1.54582015"), ("45282.1", "0.10000000"), ("45281.0", "0.10000000"), ("45280.3", "1.54592586"),
            ("45279.0", "0.07990000"), ("45277.6", "0.03310103"), ("45277.5", "0.30000000"), ("45277.3", "1.54602737"), ("45276.6", "0.15445238")]
    asks = [("45285.2", "0.00100000"), ("45286.4", "1.54571953"), ("45286.6", "1.54571109"), ("45289.6", "1.54560911"), ("45290.2", "0.15890660"),
            ("45291.8", "1.54553491"), ("45294.7", "0.04454749"), ("45296.1", "0.35380000"), ("45297.5", "0.09945542"), ("45299.5", "0.18772827")]
    b = Book(KrakenV2(1, 8), 10)
    dec = lambda l: [(D(p), D(q)) for p, q in l]
    assert b.snapshot(dec(bids), dec(asks), checksum=3310070434) is State.VALID
    assert b.snapshot(dec(bids), dec(asks), checksum=3310070435) is State.BROKEN and b.best() is None


@pytest.mark.parametrize("rule,crc", [(BinanceFutures(), False), (PrevId(), False), (KrakenV2(1, 8), True)])
def test_a_clean_stream_stays_equal_to_the_exchange(rule, crc):
    for seed in range(20):
        b, truth, ms = _run(rule, seed, crc)
        # Binance: the snapshot has to be joined, so the first message must cover it
        if rule.joins:
            assert b.best() is None
            ms[0] = Update(ms[0].bids, ms[0].asks, ms[0].first - 1, ms[0].last, ms[0].prev)
        for m, t in zip(ms, truth):
            assert b.apply(m) is State.VALID, b.why
            assert (b.bids, b.asks) == t


@pytest.mark.parametrize("fault", ["lost", "swapped"])
def test_sequence_numbers_catch_a_gap_at_the_first_wrong_message(fault):
    for seed in range(40):
        b, truth, ms = _run(PrevId(), seed, fault=fault)
        for i, m in enumerate(ms[:21]):
            b.apply(m)
        assert b.state is State.BROKEN and b.why.startswith("gap") and b.best() is None
        assert b.apply(ms[21]) is State.BROKEN  # nothing but a snapshot brings it back


def test_the_checksum_never_lets_a_wrong_price_near_the_market_through():
    caught = 0
    for fault in ("lost", "swapped", "damaged digit"):
        for seed in range(60):
            b, truth, ms = _run(KrakenV2(1, 8), seed, True, fault)
            shift = 1 if fault == "lost" else 0
            for i, m in enumerate(ms):
                b.apply(m)
                if b.state is State.BROKEN:
                    caught += 1
                    break
                if fault == "swapped" and i == 20:
                    continue  # between two swapped messages the client is ahead of the exchange
                bids, asks = truth[i + (shift if i >= 20 else 0)]
                want = sorted(bids.items(), reverse=True)[:10], sorted(asks.items())[:10]
                assert b.top(10) == want, (fault, seed, i)
    assert caught > 100  # the rest changed only levels below the tenth and never came near the market


def test_a_broken_book_recovers_only_through_a_snapshot():
    x = Exchange(7)
    b = Book(PrevId(), 40)
    assert b.apply(x.step()) is State.EMPTY and b.best() is None
    b.snapshot(**x.snapshot())
    x.step()  # this one is lost on the way
    assert b.apply(x.step()) is State.BROKEN
    b.snapshot(**x.snapshot())
    assert b.apply(x.step()) is State.VALID and b.rebuilds == 1 and (b.bids, b.asks) == (x.truth.bids, x.truth.asks)


def test_binance_joins_the_snapshot_or_says_it_is_too_old():
    b = Book(BinanceFutures())
    b.snapshot([(D("99.9"), D(1))], [(D("100.0"), D(1))], last_id=500)
    assert b.apply(Update(first=400, last=450, prev=399)) is State.SYNCING  # already inside the snapshot
    assert b.apply(Update([(D("99.8"), D(2))], (), first=490, last=510, prev=489)) is State.VALID
    assert b.apply(Update(first=512, last=520, prev=511)) is State.BROKEN and "expected 510" in b.why
    b.snapshot([(D("99.9"), D(1))], [(D("100.0"), D(1))], last_id=500)
    assert b.apply(Update(first=505, last=510, prev=504)) is State.BROKEN and "older than the stream" in b.why


def test_a_crossed_book_is_never_shown():
    b = Book(PrevId())
    b.snapshot([(D("99.9"), D(1))], [(D("100.0"), D(1))], last_id=1)
    assert b.apply(Update([(D("100.1"), D(1))], (), last=2, prev=1)) is State.BROKEN and b.why == "crossed book" and b.best() is None
