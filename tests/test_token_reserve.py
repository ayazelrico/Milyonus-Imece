"""In-flight reservation keeps parallel calls inside the declared pool."""

import asyncio

import pytest

from milyonus.imece.agents import (
    AgentReply,
    AgentSpec,
    FatalAgentStateError,
    PoolExhausted,
    Swarm,
)


async def test_reserve_allows_only_one_inflight_call():
    peak = 0
    current = 0

    async def fn(_spec: AgentSpec) -> AgentReply:
        nonlocal peak, current
        current += 1
        peak = max(peak, current)
        await asyncio.sleep(0.02)
        current -= 1
        return AgentReply("ok", 50)

    swarm = Swarm(fn, max_parallel=4, max_tokens=120, token_reserve=100)
    specs = [AgentSpec("production", "r", "seat", "goal", ["ok"]) for _ in range(4)]
    with pytest.raises(PoolExhausted):
        await swarm.run(specs)
    assert peak == 1
    assert swarm.used_tokens <= 120
    assert swarm._reserved == 0


async def test_fatal_agent_error_releases_the_reservation():
    async def fn(_spec: AgentSpec) -> AgentReply:
        raise FatalAgentStateError("journal write failed")

    swarm = Swarm(fn, max_parallel=1, max_tokens=100, token_reserve=40)
    spec = AgentSpec("production", "r", "seat", "goal", ["ok"])
    with pytest.raises(FatalAgentStateError):
        await swarm.run([spec])
    assert swarm._reserved == 0
    assert swarm.used_tokens == 0
