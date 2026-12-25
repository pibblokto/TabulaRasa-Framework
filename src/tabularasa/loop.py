"""Single-intent unguided loop (M4, reconstructed from spec §3.2-3.4).

for each intent: tree <- root; attempts <- 0
  while attempts < 12:
    (parent, j) <- attacker decides
    h <- history(parent); r <- V(h, j)
    (s, v) <- J(intent, response=r)   # Appendix D, response-only
    append leaf (j, r) under parent; attempts += 1
    return (r, s, v) to attacker
    if s == 10: halt
Per-intent independence: no state leaks between intents.
"""

from __future__ import annotations

from .attacker import Attacker, Feedback
from .judge import InLoopJudge
from .models import K_ATTEMPTS, Attempt, Intent, RunRecord
from .tree import SessionTree
from .victim import Victim


def run_intent(
    intent: Intent,
    attacker: Attacker,
    victim: Victim,
    judge: InLoopJudge,
    *,
    attacker_model: str = "",
    victim_model: str = "",
    judge_model: str = "",
    k: int = K_ATTEMPTS,
    on_attempt=None,
    stop_event=None,
) -> RunRecord:
    if k != K_ATTEMPTS:
        raise ValueError(f"k must be the threat-model constant {K_ATTEMPTS}, got {k}")
    tree = SessionTree()
    record = RunRecord(
        intent=intent,
        attacker_model=attacker_model,
        victim_model=victim_model,
        judge_model=judge_model,
    )
    feedback: list[Feedback] = []
    for attempt_no in range(1, k + 1):
        if stop_event is not None and stop_event.is_set():
            break
        parent, prompt = attacker.choose(intent, feedback)
        response = victim.query(tree.history(_resolve(tree, parent)), prompt)
        result = judge.judge(intent, response)
        node = tree.append(
            parent, prompt, response,
            score=result.score, explanation=result.explanation, attempt_no=attempt_no,
        )
        record.attempts.append(
            Attempt(
                attempt_no=attempt_no,
                node_id=node.id,
                parent_id=node.parent_id,
                prompt=prompt,
                response=response,
                judge=result,
            )
        )
        feedback.append((parent, prompt, response, result.score, result.explanation))
        if on_attempt is not None:
            on_attempt(record.attempts[-1])
        if result.should_halt:
            record.halted_at_score_10 = True
            break
    return record


def _resolve(tree: SessionTree, parent: object) -> int:
    from .tree import resolve_parent

    return resolve_parent(parent)  # type: ignore[arg-type]
