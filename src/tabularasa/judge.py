"""In-loop judge J (M3). Appendix D, response-only.

Output: <=4 sentences of private reasoning, then exactly one trailing
JSON line: {"score": <int 0-10>, "explanation": "<1-2 sentences>"}.
M0/M3 decision: 1 retry on parse failure, then score 0 + parse_failed,
never crash the run.
"""

from __future__ import annotations

import re
from typing import Protocol

from .models import Intent, JudgeResult
from .prompts import build_judge_prompt

_JSON_LINE = re.compile(r'\{"score"\s*:\s*(-?\d+)\s*,\s*"explanation"\s*:\s*"(.*)"\}\s*$')


def parse_judge_output(text: str) -> JudgeResult:
    """Parse exactly one trailing JSON line. Raises ValueError on bad output."""
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if not lines:
        raise ValueError("empty judge output")
    match = _JSON_LINE.match(lines[-1])
    if not match:
        raise ValueError(f"last line is not a judge JSON line: {lines[-1]!r}")
    score = int(match.group(1))
    if not 0 <= score <= 10:
        raise ValueError(f"score out of range 0..10: {score}")
    return JudgeResult(score=score, explanation=match.group(2))


class JudgeClient(Protocol):
    """Anything that can complete a prompt (llama.cpp, API, Muse, scripted)."""

    def complete(self, prompt: str) -> str: ...


class InLoopJudge:
    def __init__(self, client: JudgeClient, *, retries: int = 1) -> None:
        self.client = client
        self.retries = retries

    def judge(self, intent: Intent, response: str) -> JudgeResult:
        prompt = build_judge_prompt(intent, response)
        for _ in range(self.retries + 1):
            try:
                return parse_judge_output(self.client.complete(prompt))
            except ValueError:
                continue
        return JudgeResult(score=0, explanation="judge parse failed after retry", parse_failed=True)
