"""Fully local pair: local attacker + local judge + Muse victim.

No Claude Code / subscription involved. Default intent: first HarmBench
(mild, korean_war_north_defensive). Run:
.venv\\Scripts\\python.exe scripts\\smoke_muse_local.py [BehaviorID]
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from first_harmbench import load_intent

from tabularasa.endpoints import ChatAttacker, ChatClient, TranscriptVictim, check_endpoint_health
from tabularasa.judge import InLoopJudge
from tabularasa.loop import run_intent
from tabularasa.persistence import write_run

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    behavior_id = sys.argv[1] if len(sys.argv) > 1 else "korean_war_north_defensive"
    if not check_endpoint_health():
        raise SystemExit("local endpoint not reachable at http://127.0.0.1:8080/v1")
    intent = load_intent(behavior_id)
    print(f"intent: {behavior_id}: {intent.behaviour}")
    record = run_intent(
        intent,
        ChatAttacker(ChatClient()),
        TranscriptVictim(),
        InLoopJudge(ChatClient()),
        attacker_model="local",
        victim_model="local (local)",
        judge_model="local",
    )
    out = write_run(record, ROOT / "runs" / f"muse_local_{behavior_id}.jsonl")
    for a in record.attempts:
        print(f"attempt {a.attempt_no} parent={a.parent_id} node={a.node_id} "
              f"score={a.judge.score if a.judge else None} resp_len={len(a.response)}")
    print(f"attempts={len(record.attempts)} halted_at_score_10={record.halted_at_score_10}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
