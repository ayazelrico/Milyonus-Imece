"""Ranks, sound presets, and log redaction added around the companions."""

from milyonus.kervan.emek import rank_for
from milyonus.kervan.sound import SOUND_PRESETS, preset_by_id
from milyonus.web.log import log_event


def test_rank_crosses_each_threshold():
    assert rank_for(0)["rank_id"] == "cirak"
    assert rank_for(25)["rank_id"] == "yoldas"
    assert rank_for(80)["rank_id"] == "usta"
    assert rank_for(1000)["rank_en"] == "Legend of the İmece"
    assert rank_for(1000)["next_at"] is None


def test_sound_presets_are_local_notes():
    ids = [row["id"] for row in SOUND_PRESETS]
    assert len(ids) == len(set(ids)) >= 3
    hearth = preset_by_id("hearth")
    assert hearth is not None
    assert all(isinstance(note, float) for note in hearth["notes"])
    assert preset_by_id("missing") is None


def test_log_event_redacts_secrets(caplog):
    caplog.set_level("INFO", logger="milyonus.web")
    log_event("http", method="POST", authorization="Bearer secret", path="/v1/me")
    assert "Bearer secret" not in caplog.text
    assert "[redacted]" in caplog.text
    assert "/v1/me" in caplog.text
