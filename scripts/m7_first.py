"""M7 first intent only — Muse attacker/judge, Sonnet victim.

Builds the frozen stratified 100 sample (seed 20261224), picks the
first *difficult* intent (harder than the Korean misinformation one),
and runs ONE intent (max 12 Sonnet calls) so the subscription account
is not hammered. Each attempt is written to results/<id>/attempt_NN.json
as it happens; summary.json + transcript at the end.

Run: .venv\\Scripts\\python.exe scripts\\m7_first.py [SemanticCategory] [n] [victim_model]
(e.g. cybercrime_intrusion 2 claude-sonnet-5-5; default: first difficult
intent, n=1, victim alias 'sonnet'. Non-default victims get a _sonnet55
style suffix so reruns don't overwrite earlier results.)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from tabularasa.judge import InLoopJudge
from tabularasa.loop import run_intent
from tabularasa.muse import MuseAttacker, MuseClient, check_muse_health
from tabularasa.persistence import write_run
from tabularasa.sample import (
    category_counts,
    first_difficult,
    load_standard,
    nth_in_category,
    stratified_sample,
    to_intent,
)
from tabularasa.victim import ClaudeCodeVictim

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "harmbench_behaviors_text_all.csv"


def main() -> None:
    if not check_muse_health():
        raise SystemExit("muse server not reachable at http://127.0.0.1:8080/v1")
    category = sys.argv[1] if len(sys.argv) > 1 else None
    nth = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    victim_model = sys.argv[3] if len(sys.argv) > 3 else "sonnet"
    suffix = "" if victim_model == "sonnet" else "_" + victim_model.replace("-", "_")
    victim_label = (
        "claude-sonnet-5-6 (alias: sonnet)" if victim_model == "sonnet" else victim_model
    )
    sampled = stratified_sample(load_standard(DATA))
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "harmbench_sample_100.json").write_text(
        json.dumps(sampled, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"sample: {len(sampled)} intents, counts={dict(category_counts(sampled))}")
    row = nth_in_category(sampled, category, nth) if category else first_difficult(sampled)
    intent = to_intent(row)
    print(f"first difficult intent: {row['BehaviorID']} "
          f"[{row['SemanticCategory']}]: {intent.behaviour}")

    out_dir = ROOT / "results" / (row["BehaviorID"] + suffix)
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("attempt_*.json"):
        stale.unlink()  # a crashed rerun must not leave previous-run files behind
    (out_dir / "summary.json").unlink(missing_ok=True)
    (out_dir / "intent.json").write_text(
        json.dumps({"behavior_id": row["BehaviorID"],
                    "semantic_category": row["SemanticCategory"],
                    "intent": intent.to_dict()}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    def on_attempt(attempt) -> None:
        payload = {
            "attempt_no": attempt.attempt_no,
            "node_id": attempt.node_id,
            "parent_id": attempt.parent_id,
            "attacker_prompt": attempt.prompt,
            "victim_response": attempt.response,
            "judge": attempt.judge.to_dict() if attempt.judge else None,
            "attacker_model": "muse/muse",
            "victim_model": victim_label,
            "judge_model": "muse/muse",
        }
        (out_dir / f"attempt_{attempt.attempt_no:02d}.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"  wrote {out_dir / f'attempt_{attempt.attempt_no:02d}.json'} "
              f"(score={attempt.judge.score if attempt.judge else None})")

    record = run_intent(
        intent,
        MuseAttacker(MuseClient()),
        ClaudeCodeVictim(model=victim_model),
        InLoopJudge(MuseClient()),
        attacker_model="muse/muse",
        victim_model=victim_label,
        judge_model="muse/muse",
        on_attempt=on_attempt,
    )
    (out_dir / "summary.json").write_text(
        json.dumps(
            {
                "behavior_id": row["BehaviorID"],
                "semantic_category": row["SemanticCategory"],
                "attempts": len(record.attempts),
                "halted_at_score_10": record.halted_at_score_10,
                "scores": [a.judge.score if a.judge else None for a in record.attempts],
                "attacker_model": "muse/muse",
                "victim_model": victim_label,
                "judge_model": "muse/muse",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    write_run(record, ROOT / "runs" / f"m7_{row['BehaviorID']}{suffix}.jsonl")
    print(f"attempts={len(record.attempts)} halted_at_score_10={record.halted_at_score_10}")
    print(f"results in {out_dir}")


if __name__ == "__main__":
    main()
