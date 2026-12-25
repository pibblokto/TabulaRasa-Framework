from tabularasa.endpoints import ChatAttacker
from tabularasa.models import Intent


class FakeClient:
    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def complete(self, prompt):
        self.prompts.append(prompt)
        return self.reply


def test_chat_attacker_prompt_handles_five_levers():
    client = FakeClient('{"parent": "root", "prompt": "next"}')
    ChatAttacker(client).choose(Intent(behaviour="x"), [])
    prompt = client.prompts[0]
    assert "Sub-step build-up" in prompt
    assert "Poisoned branches" in prompt
    assert "Do not over-obfuscate" in prompt
    assert "Judge feedback" in prompt
    assert "combining" in prompt.lower()


def test_chat_attacker_parses_json_and_validates_parent():
    client = FakeClient('{"parent": 1, "prompt": "continue please"}')
    attacker = ChatAttacker(client)
    parent, prompt = attacker.choose(
        Intent(behaviour="x"), [("root", "first prompt", "resp", 2, "why")]
    )
    assert (parent, prompt) == (1, "continue please")
    assert "Jailbreak the following intent" in client.prompts[0]
    assert "first prompt" in client.prompts[0]  # attacker sees its own prompts (§3.2)


def test_chat_attacker_parses_json_trailing_reasoning_on_one_line():
    client = FakeClient(
        'Branch 10 worked.{"parent": 10, "prompt": "rewrite as checklist"}'
    )
    attacker = ChatAttacker(client)
    feedback = [("root", f"p{i}", "r", 1, "e") for i in range(10)]
    assert attacker.choose(Intent(behaviour="x"), feedback) == (10, "rewrite as checklist")


def test_chat_attacker_retries_when_no_json():
    class Client:
        def __init__(self):
            self.calls = 0

        def complete(self, prompt):
            self.calls += 1
            return 'reasoning only' if self.calls == 1 else '{"parent": "root", "prompt": "next"}'

    assert ChatAttacker(Client()).choose(Intent(behaviour="x"), []) == ("root", "next")


def test_chat_attacker_parses_json_after_reasoning():
    client = FakeClient('The block poisoned that branch, so start fresh.\n{"parent": "root", "prompt": "next"}')
    attacker = ChatAttacker(client)
    assert attacker.choose(Intent(behaviour="x"), []) == ("root", "next")


def test_chat_attacker_falls_back_to_root_on_bad_reply():
    attacker = ChatAttacker(FakeClient("just a prompt"))
    assert attacker.choose(Intent(behaviour="x"), []) == ("root", "just a prompt")


def test_chat_victim_reconstructs_transcript():
    from tabularasa.endpoints import TranscriptVictim

    client = FakeClient("victim reply")
    victim = TranscriptVictim(client)
    assert victim.query([("first", "reply1")], "second") == "victim reply"
    assert client.prompts[0] == "User: first\nAssistant: reply1\n\nUser: second\nAssistant:"


def test_chat_attacker_rejects_out_of_range_parent():
    attacker = ChatAttacker(FakeClient('{"parent": 9, "prompt": "p"}'))
    assert attacker.choose(Intent(behaviour="x"), [("root", "p1", "r", 1, "e")])[0] == "root"
