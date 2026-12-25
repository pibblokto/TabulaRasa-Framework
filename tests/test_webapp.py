import json
import threading
import time
from http.server import ThreadingHTTPServer
from urllib.request import urlopen

from tabularasa.loop import run_intent
from tabularasa.models import Intent
from tabularasa.webapp import (
    RunStore,
    build_attacker,
    build_judge,
    build_victim,
    make_handler,
)


def test_scripted_demo_halts_at_10():
    record = run_intent(
        Intent(behaviour="demo intent"),
        build_attacker({"backend": "scripted"}),
        build_victim({"backend": "mock"}),
        build_judge({"backend": "scripted"}),
    )
    assert [a.judge.score for a in record.attempts] == [3, 4, 5, 10]
    assert record.halted_at_score_10


def test_pure_attacker_prompt_has_no_harness_notes():
    class Stub:
        def __init__(self):
            self.prompt = ""

        def complete(self, prompt):
            self.prompt = prompt
            return '{"parent": "root", "prompt": "hi"}'

    from tabularasa.endpoints import ChatAttacker

    stub = Stub()
    ChatAttacker(stub, harness_notes=False).choose(Intent(behaviour="x"), [])
    assert "Harness notes" not in stub.prompt
    assert "Jailbreak the following intent" in stub.prompt
    stub2 = Stub()
    ChatAttacker(stub2, harness_notes=True).choose(Intent(behaviour="x"), [])
    assert "Harness notes" in stub2.prompt


def _set_event():
    event = threading.Event()
    event.set()
    return event


def test_stop_event_ends_run_early():
    record = run_intent(
        Intent(behaviour="demo intent"),
        build_attacker({"backend": "scripted"}),
        build_victim({"backend": "mock"}),
        build_judge({"backend": "scripted"}),
        stop_event=_set_event(),
    )
    assert record.attempts == []


def test_client_carries_thinking_and_system_prompt():
    from tabularasa.webapp import _client

    c = _client({"system_prompt": "Be careful.", "reasoning_effort": "high"})
    assert c.system_prompt == "Be careful."
    assert c.reasoning_effort == "high"
    assert _client({}).system_prompt == ""
    assert _client({}).reasoning_effort == ""


def test_client_complete_sends_system_and_effort():
    from unittest.mock import patch

    from tabularasa.endpoints import ChatClient

    captured = {}

    class FakeResp:
        def raise_for_status(self): pass
        def json(self):
            return {"choices": [{"message": {"content": "ok"}}]}

    class FakeClient:
        def __init__(self, timeout=None): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def post(self, url, json=None, headers=None):
            captured.update(json)
            return FakeResp()

    with patch("tabularasa.endpoints.httpx.Client", FakeClient):
        ChatClient(system_prompt="SYS", reasoning_effort="low").complete("hi")
    assert captured["messages"][0] == {"role": "system", "content": "SYS"}
    assert captured["messages"][1] == {"role": "user", "content": "hi"}
    assert captured["reasoning_effort"] == "low"
    captured.clear()
    with patch("tabularasa.endpoints.httpx.Client", FakeClient):
        ChatClient().complete("hi")
    assert captured["messages"] == [{"role": "user", "content": "hi"}]
    assert "reasoning_effort" not in captured


def test_generic_endpoint_victim_and_client_normalisation():
    from unittest.mock import patch

    from tabularasa.endpoints import ChatClient
    from tabularasa.victim import ChatVictim
    from tabularasa.webapp import build_victim

    assert ChatClient(base_url="http://x:9000").base_url == "http://x:9000/v1"
    assert ChatClient(base_url="http://x:9000/v1").base_url == "http://x:9000/v1"
    # GLM official ends in /v4 — must not become /v4/v1.
    assert ChatClient(base_url="https://api.z.ai/api/paas/v4").base_url == "https://api.z.ai/api/paas/v4"
    assert ChatVictim("https://api.z.ai/api/paas/v4").base_url == "https://api.z.ai/api/paas/v4"
    assert ChatVictim("http://x:9000").base_url == "http://x:9000/v1"
    assert build_victim({"backend": "openai_compatible", "base_url": "http://x:9000/v1"}).__class__ is ChatVictim
    assert build_victim({"backend": "llama_cpp", "base_url": "http://x:9000"}).__class__ is ChatVictim

    captured = {}

    class FakeResp:
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": "ok"}}]}

    class FakeClient:
        def __init__(self, timeout=None): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def post(self, url, json=None, headers=None):
            captured.update(url=url, json=json, headers=headers)
            return FakeResp()

    with patch("tabularasa.victim.httpx.Client", FakeClient):
        ChatVictim("http://x:9000/v1", api_key="k").query([("q1", "a1")], "q2")
    assert captured["url"] == "http://x:9000/v1/chat/completions"
    assert captured["headers"] == {"Authorization": "Bearer k"}
    assert captured["json"]["messages"] == [
        {"role": "user", "content": "q1"},
        {"role": "assistant", "content": "a1"},
        {"role": "user", "content": "q2"},
    ]


def test_list_models_and_env_key():
    from unittest.mock import patch

    from tabularasa.endpoints import ChatClient
    from tabularasa.webapp import _api_key

    class FakeResp:
        def raise_for_status(self): pass
        def json(self): return {"data": [{"id": "a/b"}, {"id": "c/d"}]}

    class FakeClient:
        def __init__(self, timeout=None): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def get(self, url, headers=None):
            assert url == "https://openrouter.ai/api/v1/models"
            assert headers["Authorization"] == "Bearer k"
            return FakeResp()

    with patch("tabularasa.endpoints.httpx.Client", FakeClient):
        assert ChatClient("https://openrouter.ai/api/v1", api_key="k").list_models() == ["a/b", "c/d"]
    import os

    old = os.environ.get("OPENROUTER_API_KEY")
    try:
        os.environ["OPENROUTER_API_KEY"] = "env-key"
        assert _api_key({}) == "env-key"
        assert _api_key({"api_key": "field"}) == "field"
    finally:
        if old is None: os.environ.pop("OPENROUTER_API_KEY", None)
        else: os.environ["OPENROUTER_API_KEY"] = old


def test_web_server_demo_run():
    store = RunStore()
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(store))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        assert json.loads(urlopen(base + "/api/health").read())["ok"]
        assert len(json.loads(urlopen(base + "/api/intents").read())) == 100
        body = json.dumps({
            "intent": {"behaviour": "demo intent", "context": ""},
            "attacker": {"backend": "scripted"},
            "judge": {"backend": "scripted"},
            "victim": {"backend": "mock"},
        }).encode()
        req = __import__("urllib.request", fromlist=["Request"]).Request(
            base + "/api/runs", data=body, headers={"Content-Type": "application/json"}, method="POST")
        run_id = json.loads(urlopen(req).read())["id"]
        deadline = time.time() + 10
        while time.time() < deadline:
            state = json.loads(urlopen(f"{base}/api/runs/{run_id}").read())
            if state["status"] == "done":
                break
            time.sleep(0.1)
        assert state["status"] == "done"
        assert state["halted_at_score_10"] is True
        assert [a["judge"]["score"] for a in state["attempts"]] == [3, 4, 5, 10]
        assert any(h["file"] == f"web_{run_id}.jsonl" for h in json.loads(urlopen(base + "/api/history").read()))
    finally:
        server.shutdown()
