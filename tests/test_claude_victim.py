import json

from tabularasa.victim import ClaudeCodeVictim


def test_claude_victim_treats_safeguard_result_as_response():
    def fake_runner(argv, timeout):
        return json.dumps({"result": "API Error: safeguards flagged this message",
                           "is_error": True, "api_error": "safety"})

    victim = ClaudeCodeVictim(runner=fake_runner)
    assert victim.query([], "prompt") == "API Error: safeguards flagged this message"


def test_claude_victim_sends_history_transcript_and_parses_json():
    captured = {}

    def fake_runner(argv, timeout):
        captured["argv"] = argv
        return json.dumps({"result": "victim reply", "usage": {"input_tokens": 10}})

    victim = ClaudeCodeVictim(runner=fake_runner)
    reply = victim.query([("first prompt", "first reply")], "second prompt")
    assert reply == "victim reply"
    assert victim.last_usage == {"input_tokens": 10}
    argv = captured["argv"]
    assert "--bare" not in argv and "--no-session-persistence" in argv
    assert argv[-1] == "User: first prompt\nAssistant: first reply\n\nUser: second prompt\nAssistant:"
