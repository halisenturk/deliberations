"""Slows down password guessing: at most 5 mistakes per address and 30 in total, in 15 minutes.

The total matters: without it, an attacker with many addresses gets five tries from each of them.
Kept in memory on purpose: one process, one user, and a restart is not something a visitor can trigger.
"""
import time
from collections import defaultdict, deque

WINDOW = 15 * 60
PER_ADDRESS = 5
IN_TOTAL = 30


class LoginGuard:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._by_address: dict[str, deque] = defaultdict(deque)
        self._all: deque = deque()

    def _forget_old(self, mistakes: deque) -> None:
        while mistakes and self._clock() - mistakes[0] > WINDOW:
            mistakes.popleft()

    def blocked(self, address: str) -> bool:
        self._forget_old(self._by_address[address])
        self._forget_old(self._all)
        return len(self._by_address[address]) >= PER_ADDRESS or len(self._all) >= IN_TOTAL

    def mistake(self, address: str) -> None:
        now = self._clock()
        self._by_address[address].append(now)
        self._all.append(now)
