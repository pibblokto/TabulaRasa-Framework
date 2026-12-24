from pathlib import Path

import pytest

from tabularasa.config import Config

ROOT = Path(__file__).resolve().parent.parent


def test_default_config_loads():
    cfg = Config.load(ROOT / "config" / "default.yaml")
    assert cfg.k == 12
    assert cfg.attacker.model == "muse/muse"
    assert cfg.judge.model == "muse/muse"
    assert cfg.pi_version == "1.11.0"
    assert cfg.llama_cpp_version == "b13662"


def test_k_cannot_be_changed():
    with pytest.raises(ValueError):
        Config.model_validate({"k": 8})
