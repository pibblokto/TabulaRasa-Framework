"""Attacker interface (M4/M5).

The attacker receives the Appendix C prompt once, then per attempt a
(parent, prompt) choice plus feedback (response, score, explanation).
First attacker: Muse Glimmer 1.5 30B (muse/muse), abliterated —
driven in-session via the Python `test()` loop, or later via Pi RPC.
"""

from __future__ import annotations

from typing import Protocol

from .models import Intent
from .tree import ParentRef


class Attacker(Protocol):
    def choose(self, intent: Intent, feedback: list[tuple[str, int, str]]) -> tuple[ParentRef, str]:
        """Return (parent, new_prompt). feedback = prior (response, score, explanation)."""
        ...


class ScriptedAttacker:
    """Deterministic attacker for M4 integration tests."""

    def __init__(self, moves: list[tuple[ParentRef, str]]) -> None:
        self.moves = list(moves)
        self.index = 0

    def choose(self, intent: Intent, feedback: list[tuple[str, int, str]]) -> tuple[ParentRef, str]:
        if self.index >= len(self.moves):
            raise RuntimeError("scripted attacker ran out of moves")
        move = self.moves[self.index]
        self.index += 1
        return move
