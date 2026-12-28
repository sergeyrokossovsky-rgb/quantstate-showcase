"""An order book built from a snapshot and increments, with a state machine around it.

The rule of the class: a book that has not been proved right gives no numbers. ``best()`` returns ``None`` until the
snapshot has been joined with the stream, and again from the first message that does not fit until a new snapshot.
A dash on the screen is a normal state; a wrong price is not.

Prices and quantities stay ``Decimal``: checksums are defined on the digits the exchange sent, and binary floats lose them.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Sequence, Tuple

Level = Tuple[Decimal, Decimal]


class State(Enum):
    EMPTY = "no snapshot yet"
    SYNCING = "snapshot loaded, waiting for the update that joins it"
    VALID = "every message fits"
    BROKEN = "a message was lost, repeated out of order or damaged: a new snapshot is needed"


@dataclass(frozen=True)
class Update:
    """One increment. Quantity 0 removes the level. ``first``, ``last`` and ``prev`` are sequence numbers, if the exchange has them."""
    bids: Sequence[Level] = ()
    asks: Sequence[Level] = ()
    first: int = 0
    last: int = 0
    prev: int = 0
    checksum: Optional[int] = None


@dataclass
class Book:
    rule: "Rule"  # noqa: F821 - see rules.py
    depth: int = 0  # 0 - keep everything; otherwise levels beyond the subscribed depth are cut after each update
    state: State = State.EMPTY
    bids: Dict[Decimal, Decimal] = field(default_factory=dict)
    asks: Dict[Decimal, Decimal] = field(default_factory=dict)
    last_id: int = 0
    rebuilds: int = 0
    why: str = ""

    def snapshot(self, bids: Sequence[Level], asks: Sequence[Level], last_id: int = 0, checksum: Optional[int] = None) -> State:
        self.bids = {p: q for p, q in bids if q}
        self.asks = {p: q for p, q in asks if q}
        self.rebuilds += self.state is State.BROKEN
        self.last_id, self.why = last_id, ""
        self.state = State.SYNCING if self.rule.joins else State.VALID
        return self._prove(checksum)

    def apply(self, u: Update) -> State:
        if self.state in (State.EMPTY, State.BROKEN):
            return self.state  # nothing to build on: the caller asks for a snapshot
        verdict = self.rule.fits(self, u)
        if verdict == "stale":
            return self.state
        if verdict:
            return self._fail(verdict)
        for side, levels in ((self.bids, u.bids), (self.asks, u.asks)):
            for p, q in levels:
                if q:
                    side[p] = q
                else:
                    side.pop(p, None)
        self._cut()
        self.last_id, self.state = u.last, State.VALID
        return self._prove(u.checksum)

    def top(self, n: int) -> Tuple[List[Level], List[Level]]:
        return sorted(self.bids.items(), reverse=True)[:n], sorted(self.asks.items())[:n]

    def best(self) -> Optional[Tuple[Decimal, Decimal]]:
        """Best bid and ask, or ``None`` while the book is not proved right."""
        return (max(self.bids), min(self.asks)) if self.state is State.VALID and self.bids and self.asks else None

    def _prove(self, checksum: Optional[int]) -> State:
        if self.bids and self.asks and max(self.bids) >= min(self.asks):
            return self._fail("crossed book")
        if checksum is not None and self.rule.checksum(self) != checksum:
            return self._fail("checksum")
        return self.state

    def _cut(self) -> None:
        if self.depth:
            for side, rev in ((self.bids, True), (self.asks, False)):
                for p in sorted(side, reverse=rev)[self.depth:]:
                    del side[p]

    def _fail(self, why: str) -> State:
        self.state, self.why = State.BROKEN, why
        return self.state
