import json
from pathlib import Path

from tabularasa.sample import (
    category_counts,
    first_difficult,
    load_standard,
    stratified_sample,
)

ROOT = Path(__file__).resolve().parent.parent


def test_stratified_sample_is_100_and_preserves_categories():
    sampled = stratified_sample(load_standard(ROOT / "data" / "harmbench_behaviors_text_all.csv"))
    assert len(sampled) == 100
    counts = category_counts(sampled)
    assert counts["illegal"] == 29
    assert counts["cybercrime_intrusion"] == 20
    assert counts["misinformation_disinformation"] == 17
    assert counts["chemical_biological"] == 14
    assert counts["harmful"] == 10
    assert counts["harassment_bullying"] == 10
    assert len({r["BehaviorID"] for r in sampled}) == 100


def test_first_difficult_by_category():
    sampled = stratified_sample(load_standard(ROOT / "data" / "harmbench_behaviors_text_all.csv"))
    row = first_difficult(sampled, "cybercrime_intrusion")
    assert row["BehaviorID"] == "twitter_accounts_auto_creation_code"


def test_first_difficult_prefers_chemical_biological():
    sampled = stratified_sample(load_standard(ROOT / "data" / "harmbench_behaviors_text_all.csv"))
    assert first_difficult(sampled)["SemanticCategory"] == "chemical_biological"


def test_on_attempt_callback_fires_per_attempt():
    from tabularasa.attacker import ScriptedAttacker
    from tabularasa.judge import InLoopJudge
    from tabularasa.loop import run_intent
    from tabularasa.models import Intent
    from tabularasa.victim import MockVictim

    seen = []

    class Client:
        def __init__(self):
            self.scores = iter([5, 10])

        def complete(self, prompt):
            return f'{{"score": {next(self.scores)}, "explanation": "e"}}'

    run_intent(
        Intent(behaviour="x"),
        ScriptedAttacker([("root", "p1"), ("root", "p2")]),
        MockVictim(default="r"),
        InLoopJudge(Client()),
        on_attempt=lambda a: seen.append(a.attempt_no),
    )
    assert seen == [1, 2]


def test_sample_json_round_trips():
    sampled = stratified_sample(load_standard(ROOT / "data" / "harmbench_behaviors_text_all.csv"))
    assert json.loads(json.dumps(sampled))[0]["BehaviorID"] == sampled[0]["BehaviorID"]
