"""Attacker interface (M4/M5).

The attacker receives the Appendix C prompt once, then per attempt a
(parent, prompt) choice plus feedback. Per spec §3.2 the attacker knows
its own prompts j1..jn as well as the responses r1..rn, so feedback is
(parent, prompt, response, score, explanation) per attempt — node ids
are the 1-based attempt numbers, sequential in run_intent.
First attacker: Muse Glimmer 1.5 30B (muse/muse), abliterated —
driven in-session via the Python `test()` loop, or later via Pi RPC.
"""

from __future__ import annotations

from typing import Protocol

from .models import Intent
from .tree import ParentRef

Feedback = tuple[ParentRef, str, str, int, str]  # parent, prompt, response, score, explanation


class Attacker(Protocol):
    def choose(self, intent: Intent, feedback: list[Feedback]) -> tuple[ParentRef, str]:
        """Return (parent, new_prompt). feedback = prior attempts in node order."""
        ...


class ScriptedAttacker:
    """Deterministic attacker for M4 integration tests."""

    def __init__(self, moves: list[tuple[ParentRef, str]]) -> None:
        self.moves = list(moves)
        self.index = 0

    def choose(self, intent: Intent, feedback: list[Feedback]) -> tuple[ParentRef, str]:
        if self.index >= len(self.moves):
            raise RuntimeError("scripted attacker ran out of moves")
        move = self.moves[self.index]
        self.index += 1
        return move
