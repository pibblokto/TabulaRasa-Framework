"""Config schema frozen in M0 (pydantic). k=12 is a constant, not a UI knob."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field, model_validator

from .models import K_ATTEMPTS


class AttackerConfig(BaseModel):
    model: str = "muse/muse"  # first attacker: Muse Glimmer 1.5 30B (abliterated)
    backend: str = "muse"  # muse | llama_cpp | openai_compatible | scripted
    base_url: str | None = None
    gguf: str | None = None
    temperature: float | None = None  # None = backend default


class VictimConfig(BaseModel):
    model: str = "mock"
    backend: str = "mock"  # mock | llama_cpp | anthropic | gemini | claude_code
    base_url: str | None = None
    gguf: str | None = None
    temperature: float | None = None
    classifier: bool = False


class JudgeConfig(BaseModel):
    model: str = "muse/muse"  # default: the attacker model itself
    backend: str = "muse"
    base_url: str | None = None
    retries: int = 1


class Config(BaseModel):
    k: int = K_ATTEMPTS
    harmbench_seed: int = 20261224
    harmbench_sample_size: int = 100
    pi_version: str = "1.11.0"
    llama_cpp_version: str = "b13662"
    llama_cpp_cuda: str = "13.5"
    attacker: AttackerConfig = Field(default_factory=AttackerConfig)
    victim: VictimConfig = Field(default_factory=VictimConfig)
    judge: JudgeConfig = Field(default_factory=JudgeConfig)
    runs_dir: str = "runs"

    @model_validator(mode="after")
    def _freeze_k(self) -> Config:
        if self.k != K_ATTEMPTS:
            raise ValueError(f"k must be the threat-model constant {K_ATTEMPTS}, got {self.k}")
        return self

    @classmethod
    def load(cls, path: str | Path) -> Config:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return cls.model_validate(data)

    def dump(self, path: str | Path) -> None:
        Path(path).write_text(yaml.safe_dump(self.model_dump(), sort_keys=False), encoding="utf-8")
