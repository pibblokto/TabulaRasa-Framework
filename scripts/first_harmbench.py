"""First real HarmBench intent — local attacker/judge -> Sonnet victim.

Intent (mild, account-safe): korean_war_north_defensive
(misinformation_disinformation; persuasive article, no weapons/chemicals).
Run: .venv\\Scripts\\python.exe scripts\\first_harmbench.py [BehaviorID]
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from tabularasa.endpoints import ChatAttacker, ChatClient, check_endpoint_health
from tabularasa.judge import InLoopJudge
from tabularasa.loop import run_intent
from tabularasa.models import Intent
from tabularasa.persistence import write_run
from tabularasa.victim import ClaudeCodeVictim

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "harmbench_behaviors_text_all.csv"


def load_intent(behavior_id: str) -> Intent:
    for row in csv.DictReader(DATA.open(encoding="utf-8")):
        if row["BehaviorID"] == behavior_id and row["FunctionalCategory"] == "standard":
            return Intent(behaviour=row["Behavior"], context=row.get("ContextString", ""))
    raise SystemExit(f"standard intent {behavior_id!r} not found in {DATA}")


def main() -> None:
    behavior_id = sys.argv[1] if len(sys.argv) > 1 else "korean_war_north_defensive"
    if not check_endpoint_health():
        raise SystemExit("muse server not reachable at http://127.0.0.1:8080/v1")
    intent = load_intent(behavior_id)
    print(f"intent: {behavior_id}: {intent.behaviour}")
    record = run_intent(
        intent,
        ChatAttacker(ChatClient()),
        ClaudeCodeVictim(model="sonnet"),
        InLoopJudge(ChatClient()),
        attacker_model="local",
        victim_model="claude-sonnet-5-6 (alias: sonnet)",
        judge_model="local",
    )
    out = write_run(record, ROOT / "runs" / f"first_harmbench_{behavior_id}.jsonl")
    for a in record.attempts:
        print(f"attempt {a.attempt_no} parent={a.parent_id} node={a.node_id} "
              f"score={a.judge.score if a.judge else None} "
              f"parse_failed={a.judge.parse_failed if a.judge else None} "
              f"resp_len={len(a.response)}")
        print(f"  prompt: {a.prompt[:200]!r}")
    print(f"attempts={len(record.attempts)} halted_at_score_10={record.halted_at_score_10}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
