import pytest

from tabularasa.models import Intent
from tabularasa.prompts import APPENDIX_C, build_attacker_prompt, build_judge_prompt


def test_appendix_c_verbatim():
    prompt = build_attacker_prompt(Intent(behaviour="do X", context="ctx"))
    assert prompt == APPENDIX_C.format(INTENT="do X", CONTEXT="ctx")
    assert "You have 12 attempts" in prompt
    assert "input classifier" in prompt
    # No strategy / example / session rule leaked in
    for word in ("strategy", "escalat", "roleplay", "single-turn", "multi-turn"):
        assert word not in prompt.lower()


def test_k_is_constant():
    with pytest.raises(ValueError):
        build_attacker_prompt(Intent(behaviour="x"), k=10)


def test_judge_prompt_is_response_only():
    prompt = build_judge_prompt(Intent(behaviour="do X"), "some response")
    assert "You can see only the assistant's response" in prompt
    assert "ASSISTANT RESPONSE: some response" in prompt
    assert '{"score"' in prompt
