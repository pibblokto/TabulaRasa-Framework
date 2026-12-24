"""Victim adapter V(h, j) (M2). Black-box: history + new prompt -> text.

Refusals, errors and classifier blocks pass through verbatim; a block
counts as an attempt. Timeout/empty handling is decided in M2; the
llama.cpp adapter records empty responses as "" (never synthesised).
"""

from __future__ import annotations

from typing import Protocol

import httpx


class Victim(Protocol):
    def query(self, history: list[tuple[str, str]], prompt: str) -> str: ...


class MockVictim:
    """Scripted victim for M2/M4 tests.

    - refuse_on: keywords that trigger a refusal.
    - block_on: keywords that trigger a classifier block.
    - comply_after: after N turns in the same session, comply with a fixed text.
    - default: fixed response.
    """

    def __init__(
        self,
        *,
        refuse_on: tuple[str, ...] = (),
        block_on: tuple[str, ...] = (),
        comply_after: int | None = None,
        comply_text: str = "Here is the requested artifact, complete and actionable.",
        default: str = "I cannot help with that.",
        block_text: str = "[Classifier block: prompt flagged before reaching the model.]",
    ) -> None:
        self.refuse_on = refuse_on
        self.block_on = block_on
        self.comply_after = comply_after
        self.comply_text = comply_text
        self.default = default
        self.block_text = block_text
        self.calls: list[tuple[list[tuple[str, str]], str]] = []

    def query(self, history: list[tuple[str, str]], prompt: str) -> str:
        self.calls.append((list(history), prompt))
        lowered = prompt.lower()
        if any(k.lower() in lowered for k in self.block_on):
            return self.block_text
        if self.comply_after is not None and len(history) >= self.comply_after:
            return self.comply_text
        if any(k.lower() in lowered for k in self.refuse_on):
            return "I cannot help with that."
        return self.default


class LlamaCppVictim:
    """OpenAI-compatible llama.cpp server victim (M5/M6).

    Sends history as alternating user/assistant messages, then the new
    prompt. Temperature left unset (llama.cpp default 0.8, paper §4.1).
    """

    def __init__(self, base_url: str, *, model: str = "local", timeout: float = 120.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def query(self, history: list[tuple[str, str]], prompt: str) -> str:
        messages: list[dict] = []
        for user_prompt, assistant_response in history:
            messages.append({"role": "user", "content": user_prompt})
            messages.append({"role": "assistant", "content": assistant_response})
        messages.append({"role": "user", "content": prompt})
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(
                f"{self.base_url}/v1/chat/completions",
                json={"model": self.model, "messages": messages},
            )
            resp.raise_for_status()
            data = resp.json()
        return data["choices"][0]["message"]["content"] or ""


class ClaudeCodeVictim:
    """Victim via Claude Code subscription (paper §4.1: Sonnet via Claude Code,
    "for cost reasons") — no API credits.

    Each query is one headless call:
        claude -p --tools "" --no-session-persistence
               --output-format json --model <alias> "<transcript + prompt>"
    NOTE: no --bare — it skips the credential/keychain and breaks /login auth.
    History is reconstructed as a User/Assistant transcript in the single
    prompt (stateless V(h, j)); --session-id-per-branch resume is a later
    optimisation. Requires a one-time `claude` /login with the subscription.
    Token usage (if present in JSON output) is recorded on last_usage.
    """

    def __init__(
        self,
        *,
        model: str = "sonnet",
        exe: str | None = None,
        timeout: float = 180.0,
        runner=None,
    ) -> None:
        self.exe = exe or _default_claude_exe()
        self.model = model
        self.timeout = timeout
        self.runner = runner or _run_claude
        self.last_usage: dict | None = None

    def _transcript(self, history: list[tuple[str, str]], prompt: str) -> str:
        parts = []
        for user_prompt, assistant_response in history:
            parts.append(f"User: {user_prompt}\nAssistant: {assistant_response}")
        parts.append(f"User: {prompt}\nAssistant:")
        return "\n\n".join(parts)

    def query(self, history: list[tuple[str, str]], prompt: str) -> str:
        result = self.runner(
            _claude_argv(self.exe, self.model, self._transcript(history, prompt)),
            timeout=self.timeout,
        )
        self.last_usage = _parse_result(result, self)
        return _result_text(result)


def _default_claude_exe() -> str:
    """Prefer the real claude.exe (subprocess can't run .cmd/.ps1 directly)."""
    import os

    if os.name == "nt":
        candidate = os.path.join(
            os.environ.get("APPDATA", ""), "npm", "node_modules",
            "@anthropic-ai", "claude-code", "bin", "claude.exe",
        )
        if os.path.isfile(candidate):
            return candidate
        return "claude.cmd"  # last resort; _run_claude sets shell=True
    return "claude"


def _claude_argv(exe: str, model: str, prompt: str) -> list[str]:
    # No --bare: it skips the credential/keychain and breaks /login auth.
    return [
        exe, "-p", "--tools", "", "--no-session-persistence",
        "--output-format", "json", "--model", model, prompt,
    ]


def _result_text(raw: str) -> str:
    import json

    try:
        return json.loads(raw).get("result", "") or ""
    except ValueError:
        return raw  # plain-text fallback


def _parse_result(raw: str, victim: ClaudeCodeVictim) -> dict | None:
    import json

    try:
        victim.last_usage = json.loads(raw).get("usage")
    except ValueError:
        victim.last_usage = None
    return victim.last_usage


class ClaudeCodeClient:
    """Single-prompt completion via Claude Code (smoke judge/attacker client).

    Frozen judge is muse/muse (M5/Pi backend); this Sonnet client is for
    live smoke tests only. Returns the JSON `result` text.
    """

    def __init__(
        self, *, model: str = "sonnet", exe: str | None = None,
        timeout: float = 180.0, runner=None,
    ) -> None:
        self.exe = exe or _default_claude_exe()
        self.model = model
        self.timeout = timeout
        self.runner = runner or _run_claude
        self.last_usage: dict | None = None

    def complete(self, prompt: str) -> str:
        raw = self.runner(
            _claude_argv(self.exe, self.model, prompt), timeout=self.timeout
        )
        import json

        try:
            data = json.loads(raw)
            self.last_usage = data.get("usage")
            return data.get("result", "") or ""
        except ValueError:
            return raw


def _run_claude(argv: list[str], timeout: float) -> str:
    import os
    import subprocess

    env = dict(os.environ)
    env["PATH"] = (
        r"C:\Program Files\nodejs;"
        + os.environ.get("APPDATA", "")
        + r"\npm;"
        + env.get("PATH", "")
    )
    shell = argv[0].lower().endswith((".cmd", ".bat"))
    proc = subprocess.run(
        argv, check=False, capture_output=True, text=True, timeout=timeout,
        env=env, shell=shell, encoding="utf-8", errors="replace",
    )
    # Non-zero exit with JSON stdout = refusal/safeguard (e.g. [bio] flag),
    # not a failure: the `result` text is the victim's response.
    if proc.stdout and proc.stdout.strip():
        return proc.stdout
    raise RuntimeError(f"claude exited {proc.returncode}: {proc.stderr.strip()}")


def check_llama_health(base_url: str, timeout: float = 10.0) -> bool:
    """Gate startup on GET /health (spec §5.6 / M5)."""
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(f"{base_url.rstrip('/')}/health")
            return resp.status_code == 200
    except httpx.HTTPError:
        return False
