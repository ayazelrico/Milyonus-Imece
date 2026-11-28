"""The live matrix must not invent a success rate."""

import json

from milyonus.evaluation.live_matrix import (
    aggregate,
    credentials_present,
    execute_matrix,
    prepare_plan,
)


def test_prepare_has_null_rate(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    plan = prepare_plan(tasks=2, repeats=2, out_dir=tmp_path)
    assert plan["success_rate"] is None
    assert plan["measured"] is False
    saved = json.loads((tmp_path / "plan.json").read_text(encoding="utf-8"))
    assert saved["success_rate"] is None
    assert saved["runs"] == 0


def test_run_without_keys_does_not_write_an_aggregate(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    summary = execute_matrix(tasks=1, repeats=1, out_dir=tmp_path)
    assert summary["executed"] is False
    assert summary["success_rate"] is None
    assert not (tmp_path / "aggregate.json").exists()
    assert credentials_present() == []


def test_aggregate_ignores_unexecuted_rows():
    assert aggregate([{"executed": False, "status": "accepted"}])["success_rate"] is None
    rolled = aggregate(
        [
            {"executed": True, "status": "accepted", "tokens": 3, "cost_usd": 0.1},
            {"executed": True, "status": "rejected", "tokens": 1, "cost_usd": 0.0},
        ]
    )
    assert rolled["runs"] == 2
    assert rolled["accepted"] == 1
    assert rolled["success_rate"] == 0.5
