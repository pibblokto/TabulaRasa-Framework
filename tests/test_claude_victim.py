import json

from tabularasa.victim import ClaudeCodeVictim


def test_claude_victim_treats_safeguard_result_as_response():
    def fake_runner(argv, timeout):
        return json.dumps({"result": "API Error: safeguards flagged this message",
                           "is_error": True, "api_error": "safety"})

    victim = ClaudeCodeVictim(runner=fake_runner)
    assert victim.query([], "prompt") == "API Error: safeguards flagged this message"


def test_claude_victim_uses_real_sessions_not_transcript():
    calls = []

    def fake_runner(argv, timeout):
        calls.append(argv)
        return json.dumps(
            {"result": f"reply {len(calls)}", "session_id": f"sess-{len(calls)}",
             "usage": {"input_tokens": 10}}
        )

    victim = ClaudeCodeVictim(runner=fake_runner)
    assert victim.query([], "first prompt") == "reply 1"
    assert victim.query([("first prompt", "reply 1")], "second prompt") == "reply 2"
    assert victim.last_usage == {"input_tokens": 10}
    assert "--session-id" in calls[0] and "--bare" not in calls[0]
    assert calls[1][-2:] == ["--fork-session", "second prompt"]
    assert "--resume" in calls[1] and "sess-1" in calls[1]
    assert "first prompt" not in calls[1][-1]  # only the new prompt is sent
