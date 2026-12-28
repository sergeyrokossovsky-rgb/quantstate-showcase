"""An exchange that publishes a random book, and a network that spoils exactly one message."""
from __future__ import annotations

import random
from dataclasses import replace
from decimal import Decimal
from typing import Callable, Dict, List, Tuple

from .book import Book, Level, State, Update
from .rules import Rule, kraken_checksum

TICK = Decimal("0.1")


class Exchange:
    """The truth: a book that changes by one to six levels at a time and never crosses."""

    def __init__(self, seed: int, levels: int = 40, crc: bool = False):
        self.r, self.crc, self.id = random.Random(seed), crc, 1000
        self.truth = Book(Rule(), levels, State.VALID)
        for i in range(levels):
            self.truth.bids[Decimal("100.0") - TICK * (i + 1)] = self._qty()
            self.truth.asks[Decimal("100.0") + TICK * i] = self._qty()

    def _qty(self) -> Decimal:
        return Decimal(self.r.randint(1, 99_999_999)) / Decimal(10 ** 8)

    def _sum(self):
        return kraken_checksum(self.truth, 1, 8) if self.crc else None

    def snapshot(self) -> dict:
        t = self.truth
        return {"bids": list(t.bids.items()), "asks": list(t.asks.items()), "last_id": self.id, "checksum": self._sum()}

    def step(self) -> Update:
        t, ch, n = self.truth, ([], []), self.r.randint(1, 6)
        while n > 0 or not (ch[0] or ch[1]):
            n -= 1
            s = self.r.randint(0, 1)
            side, other = (t.bids, t.asks) if s == 0 else (t.asks, t.bids)
            edge = max(side) if s == 0 else min(side)
            p = edge + TICK * self.r.randint(-12, 3) * (1 if s == 0 else -1)
            crossed = (p >= min(other)) if s == 0 else (p <= max(other))
            if crossed or (p == edge and len(side) < 15):
                continue
            q = Decimal(0) if p in side and self.r.random() < 0.45 and len(side) > 15 else self._qty()
            if q:
                side[p] = q
            else:
                side.pop(p, None)
            ch[s].append((p, q))
        t._cut()
        first, prev, self.id = self.id + 1, self.id, self.id + self.r.randint(1, 5)
        return Update(tuple(ch[0]), tuple(ch[1]), first, self.id, prev, self._sum())


def _digit(l: List[Level]) -> Tuple[Level, ...]:
    (p, q), *rest = l
    return ((p, q + Decimal("0.00000010")), *rest)


FAULTS: Dict[str, Callable[[List[Update], int], List[Update]]] = {
    "lost": lambda m, i: m[:i] + m[i + 1:],
    "swapped": lambda m, i: m[:i] + [m[i + 1], m[i]] + m[i + 2:],
    "damaged digit": lambda m, i: m[:i] + [replace(m[i], bids=_digit(list(m[i].bids))) if m[i].bids else replace(m[i], asks=_digit(list(m[i].asks)))] + m[i + 1:],
}


def with_fault(messages: List[Update], i: int, fault: str) -> List[Update]:
    return FAULTS[fault](messages, i)
