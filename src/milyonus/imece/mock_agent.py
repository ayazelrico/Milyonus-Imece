"""Scripted imece collective for offline demos. No provider and no benchmark claim."""

from __future__ import annotations

import json
import re
from typing import Any

from milyonus.imece.agents import AgentReply, AgentSpec
from milyonus.imece.orchestrator import Imece, ImeceSettings

_NOTE = (
    "Scripted agents answered every seat. This is not a model run, not a benchmark, "
    "and not a success rate."
)


class ScriptedVillage:
    """Well-formed JSON for every imece block, with fixed token counts."""

    def __init__(self, *, tokens: int = 4) -> None:
        self.tokens = tokens
        self.seen: list[str] = []

    async def __call__(self, spec: AgentSpec) -> AgentReply:
        self.seen.append(spec.block)
        return AgentReply(self.answer(spec), self.tokens)

    def answer(self, spec: AgentSpec) -> str:
        block, ctx = spec.block, spec.context
        if block == "framing":
            return json.dumps(
                {
                    "problem": "framed problem",
                    "success_criteria": ["the answer is concrete", "the answer names a check"],
                    "disciplines": ["writing"],
                    "divergences": [],
                }
            )
        if block == "test_design":
            return json.dumps({"tests": [{"check": "the answer is concrete", "how": "read it"}]})
        if block == "test_exec":
            ids = re.findall(r"## Candidate (\S+)", ctx)
            return json.dumps(
                {"results": [{"candidate": item, "test": "T1", "pass": True} for item in ids]}
            )
        if block in ("red_team", "evidence_audit", "compliance"):
            return json.dumps({"findings": []}) if "## Candidate" in ctx else "- verified"
        if block == "plan":
            return json.dumps({"title": "offline plan", "steps": ["frame", "answer"]})
        if block == "command":
            return json.dumps(
                {
                    "approaches": [
                        {"name": "alpha", "idea": "say it plainly"},
                        {"name": "beta", "idea": "say it with an example"},
                    ]
                }
            )
        if block == "irade":
            ids = re.findall(r"## Option (\S+)", ctx)
            scores = {
                oid: {
                    "correctness": 0.8,
                    "cost": 0.8,
                    "speed": 0.8,
                    "safety": 0.9,
                    "legal": 0.9,
                    "reversibility": 0.9,
                }
                for oid in ids
            }
            choice = ids[0] if ids else ""
            return json.dumps(
                {"scores": scores, "choice": choice, "confidence": 0.8, "rationale": "scripted"}
            )
        if block == "integration" and "integrity" in spec.role:
            return json.dumps({"ok": True, "issues": []})
        if block == "approval":
            return json.dumps({"verdict": "accept", "reasons": ["scripted acceptance"]})
        if block == "observer":
            return json.dumps({"issues": [], "changes": []})
        return f"## Solution\nA plain answer from {spec.role}."


async def run_mock(task: str, *, agents: int = 17) -> dict[str, Any]:
    """Run the real orchestrator on scripted agents. `measured` stays false."""
    village = ScriptedVillage()
    result = await Imece(
        village,
        ImeceSettings(agents=agents, max_rounds=1, max_parallel=4),
    ).run(task)
    return {
        "measured": False,
        "benchmark": False,
        "status": result.status,
        "rounds": result.rounds,
        "tokens": result.tokens,
        "agents": agents,
        "blocks_seen": sorted(set(village.seen)),
        "deliverable": result.deliverable,
        "note": _NOTE,
    }
