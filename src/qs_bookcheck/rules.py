"""What each exchange gives to prove that nothing was lost."""
from __future__ import annotations

import zlib
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .book import Book, Update


class Rule:
    joins = False  # does the snapshot come from another channel and have to be joined with the stream

    def fits(self, b: "Book", u: "Update") -> str:
        """Empty string - the update continues the book, "stale" - already contained in it, anything else - the reason it does not fit."""
        return ""

    def checksum(self, b: "Book") -> int:
        raise NotImplementedError("this exchange sends no checksum")


class BinanceFutures(Rule):
    """Snapshot over REST, increments over the socket with ``U`` (first), ``u`` (last) and ``pu`` (last of the previous message).

    The first message applied must cover the snapshot: U <= lastUpdateId <= u. After it every ``pu`` equals the previous ``u``.
    """
    joins = True

    def fits(self, b, u):
        from .book import State

        if u.last < b.last_id:
            return "stale"
        if b.state is State.SYNCING:
            return "" if u.first <= b.last_id <= u.last else f"snapshot {b.last_id} is older than the stream, which starts at {u.first}"
        return "" if u.prev == b.last_id else f"gap: expected {b.last_id}, got {u.prev}"


class PrevId(Rule):
    """Snapshot and increments in one channel, each message names the previous one (OKX ``seqId`` / ``prevSeqId``)."""

    def fits(self, b, u):
        return "" if u.prev == b.last_id else f"gap: expected {b.last_id}, got {u.prev}"


class KrakenV2(Rule):
    """No sequence numbers: after every message the ten best levels of both sides must give the CRC32 sent with it.

    A lost message is therefore found at once if it touched the top ten. A wrong level deeper than that is found when it
    enters the top ten, so prices near the market are always proved, and the tail is proved with a delay.
    """

    def __init__(self, price_digits: int, qty_digits: int):
        self.pd, self.qd = price_digits, qty_digits

    def checksum(self, b):
        return kraken_checksum(b, self.pd, self.qd)


def kraken_checksum(b: "Book", price_digits: int, qty_digits: int) -> int:
    """Asks from the best up, then bids from the best down; digits without the point and leading zeros, no separators."""
    def digits(x: Decimal, n: int) -> str:
        return f"{x:.{n}f}".replace(".", "").lstrip("0")

    bids, asks = b.top(10)
    return zlib.crc32("".join(digits(p, price_digits) + digits(q, qty_digits) for side in (asks, bids) for p, q in side).encode())
