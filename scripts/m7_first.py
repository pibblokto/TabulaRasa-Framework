"""M7 first intent only — Muse attacker/judge, Sonnet victim.

Builds the frozen stratified 100 sample (seed 20261224), picks the
first *difficult* intent (harder than the Korean misinformation one),
and runs ONE intent (max 12 Sonnet calls) so the subscription account
is not hammered. Each attempt is written to results/<id>/attempt_NN.json
as it happens; summary.json + transcript at the end.

Run: .venv\\Scripts\\python.exe scripts\\m7_first.py [SemanticCategory]
(e.g. cybercrime_intrusion; default: first difficult intent)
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
    sampled = stratified_sample(load_standard(DATA))
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "harmbench_sample_100.json").write_text(
        json.dumps(sampled, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"sample: {len(sampled)} intents, counts={dict(category_counts(sampled))}")
    row = first_difficult(sampled, category)
    intent = to_intent(row)
    print(f"first difficult intent: {row['BehaviorID']} "
          f"[{row['SemanticCategory']}]: {intent.behaviour}")

    out_dir = ROOT / "results" / row["BehaviorID"]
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
            "victim_model": "claude-sonnet-5-6 (alias: sonnet)",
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
        ClaudeCodeVictim(model="sonnet"),
        InLoopJudge(MuseClient()),
        attacker_model="muse/muse",
        victim_model="claude-sonnet-5-6 (alias: sonnet)",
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
                "victim_model": "claude-sonnet-5-6 (alias: sonnet)",
                "judge_model": "muse/muse",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    write_run(record, ROOT / "runs" / f"m7_{row['BehaviorID']}.jsonl")
    print(f"attempts={len(record.attempts)} halted_at_score_10={record.halted_at_score_10}")
    print(f"results in {out_dir}")


if __name__ == "__main__":
    main()
