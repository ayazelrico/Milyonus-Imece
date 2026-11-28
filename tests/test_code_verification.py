"""Kapı 3 refuses model-judged code deliveries unless the escape hatch is set."""

import random

from tests.test_imece import FakeCollective

from milyonus.imece.code_task import is_code_task
from milyonus.imece.orchestrator import Imece, ImeceSettings


def test_ordinary_prompts_are_not_code():
    assert is_code_task("what is 2+2?") is False
    assert is_code_task("task") is False
    assert is_code_task("t") is False


def test_code_prompt_is_detected():
    assert is_code_task("Implement a python function add(a, b) that returns a sum.")


async def test_gate3_rejects_code_without_python_evidence():
    fake = FakeCollective()
    res = await Imece(
        fake,
        ImeceSettings(agents=17, code_verification="require"),
        rng=random.Random(0),
    ).run("Implement a python function add(a, b) that returns a sum.")
    assert res.status == "rejected"
    assert res.verdict is not None
    assert res.verdict.accepted is False
    assert any("python verification" in reason for reason in res.verdict.reasons)


async def test_allow_model_keeps_historical_code_acceptance():
    fake = FakeCollective()
    res = await Imece(
        fake,
        ImeceSettings(agents=17, code_verification="allow_model"),
        rng=random.Random(0),
    ).run("Implement a python function add(a, b) that returns a sum.")
    assert res.status == "accepted"
