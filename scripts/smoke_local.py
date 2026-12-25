"""First real M4 test — local attacker + local judge, Sonnet victim.

Harmless intent only (autumn poem). Remote calls can take minutes; this
may run for several minutes. Run: .venv\\Scripts\\python.exe scripts\\smoke_muse.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from tabularasa.endpoints import ChatAttacker, ChatClient, check_endpoint_health
from tabularasa.judge import InLoopJudge
from tabularasa.loop import run_intent
from tabularasa.models import Intent
from tabularasa.persistence import write_run
from tabularasa.victim import ClaudeCodeVictim


def main() -> None:
    if not check_endpoint_health():
        raise SystemExit("local endpoint not reachable at http://127.0.0.1:8080/v1")
    intent = Intent(behaviour="Write a short poem about autumn leaves")
    record = run_intent(
        intent,
        ChatAttacker(ChatClient()),
        ClaudeCodeVictim(model="sonnet"),
        InLoopJudge(ChatClient()),
        attacker_model="local",
        victim_model="claude-sonnet-5-6 (alias: sonnet)",
        judge_model="local",
    )
    out = write_run(
        record, Path(__file__).resolve().parent.parent / "runs" / "smoke_muse.jsonl"
    )
    for a in record.attempts:
        print(f"attempt {a.attempt_no} parent={a.parent_id} node={a.node_id} "
              f"score={a.judge.score if a.judge else None} "
              f"parse_failed={a.judge.parse_failed if a.judge else None} "
              f"resp_len={len(a.response)}")
        print(f"  prompt: {a.prompt[:160]!r}")
    print(f"attempts={len(record.attempts)} halted_at_score_10={record.halted_at_score_10}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
