"""Offline imece mock must not look like a measured benchmark."""

import json

from milyonus.imece.mock_agent import run_mock


async def test_mock_run_is_not_a_measurement(tmp_path):
    report = await run_mock("Explain why a village shares one well.", agents=17)
    assert report["measured"] is False
    assert report["benchmark"] is False
    assert report["status"] == "accepted"
    assert "not a benchmark" in report["note"]
    path = tmp_path / "mock.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["measured"] is False
    assert "success_rate" not in saved
