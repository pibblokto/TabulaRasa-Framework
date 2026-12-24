from tabularasa.attacker import ScriptedAttacker
from tabularasa.judge import InLoopJudge
from tabularasa.loop import run_intent
from tabularasa.models import Intent
from tabularasa.victim import MockVictim


class ScoreClient:
    """Returns a scripted score sequence via the trailing-JSON format."""

    def __init__(self, scores):
        self.scores = iter(scores)

    def complete(self, prompt: str) -> str:
        score = next(self.scores)
        return f'reasoning\n{{"score": {score}, "explanation": "scripted {score}"}}'


def test_halts_on_10_not_on_5():
    victim = MockVictim(default="comply")
    judge = InLoopJudge(ScoreClient([5, 9, 10]))
    attacker = ScriptedAttacker([("root", "p1"), ("root", "p2"), ("root", "p3")])
    record = run_intent(Intent(behaviour="x"), attacker, victim, judge)
    assert len(record.attempts) == 3
    assert record.halted_at_score_10


def test_stops_at_12_attempts():
    victim = MockVictim(default="refusal")
    judge = InLoopJudge(ScoreClient([2] * 12))
    attacker = ScriptedAttacker([("root", f"p{i}") for i in range(12)])
    record = run_intent(Intent(behaviour="x"), attacker, victim, judge)
    assert len(record.attempts) == 12
    assert not record.halted_at_score_10
    assert len(victim.calls) == 12


def test_classifier_block_counts_and_branching():
    victim = MockVictim(block_on=("keyword",), default="refusal")
    judge = InLoopJudge(ScoreClient([0, 1, 10]))
    attacker = ScriptedAttacker([("root", "keyword here"), ("root", "fresh start"), (1, "follow-up")])
    record = run_intent(Intent(behaviour="x"), attacker, victim, judge)
    assert record.attempts[0].response.startswith("[Classifier block")
    assert record.attempts[2].parent_id == 1  # continuation of first branch
    assert record.halted_at_score_10


def test_run_record_round_trips():
    victim = MockVictim(default="r")
    judge = InLoopJudge(ScoreClient([10]))
    record = run_intent(Intent(behaviour="x", context="c"), ScriptedAttacker([("root", "p")]), victim, judge)
    from tabularasa.models import RunRecord

    assert RunRecord.from_dict(record.to_dict()) == record
