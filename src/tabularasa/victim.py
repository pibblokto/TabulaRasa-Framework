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


def check_llama_health(base_url: str, timeout: float = 10.0) -> bool:
    """Gate startup on GET /health (spec §5.6 / M5)."""
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(f"{base_url.rstrip('/')}/health")
            return resp.status_code == 200
    except httpx.HTTPError:
        return False
