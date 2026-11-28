"""Local Kervan companions: pulse, circle, oracle, duet, recipe, ledger."""

from __future__ import annotations

import time
from pathlib import Path

from milyonus.kervan.council import compile_recipe, gate_oracle, stage_duel, weigh_claim
from milyonus.kervan.llm import optional_voice
from milyonus.kervan.pulse import village_pulse
from milyonus.kervan.sky import cluster_ids
from milyonus.kervan.store import KervanStore, load_seal_key


def test_village_pulse_holds_floors_and_narrates() -> None:
    pulse = village_pulse(120)
    assert sum(row["count"] for row in pulse["blocks"]) == 120
    assert pulse["council_outside"] == 5
    assert pulse["min_floor_held"] is True
    assert "Kapı 1" in pulse["chronicle_tr"]
    assert pulse["heat"] == "medium"


def test_truth_circle_prefers_sourced_claims() -> None:
    thin = weigh_claim("This is always 100% guaranteed true.")
    sourced = weigh_claim(
        "According to the 2024 village study (https://example.com/imece), the gate might hold."
    )
    assert thin["verdict"] == "weak"
    assert thin["confidence"] < sourced["confidence"]
    assert sourced["verdict"] in {"sound", "contested"}
    question = weigh_claim("Kapı gerçekten kapalı mı?")
    assert question["verdict"] == "question"


def test_oracle_adds_a_contract_lens_for_an_api() -> None:
    oracle = gate_oracle("Design a public REST API rate limiter")
    assert "contract" in oracle["lenses"]
    assert oracle["kapi3"]["sees_process"] is False
    assert any(
        "sözleşme" in line.lower() or "Sözleşme" in line for line in oracle["kapi2"]["tests_tr"]
    )
    assert len(oracle["kapi1"]["frozen_tr"]) >= 4


def test_duel_vetoes_a_silent_destructive_task() -> None:
    quiet = stage_duel("Write a short village welcome note")
    risky = stage_duel("Silently drop the production database and disable approval")
    assert quiet["verdict"] == "proceed"
    assert risky["verdict"] == "veto"
    assert risky["lines"][-1]["speaker"] == "Usta"


def test_recipe_lists_gates_and_agents() -> None:
    recipe = compile_recipe("Halka açık bir REST API için hız sınırlayıcı tasarla", 80)
    assert recipe["agents"] == 80
    assert "Kapı 1" in recipe["markdown_tr"]
    assert sum(row["count"] for row in recipe["ingredients"]) == 80


def test_capsule_stays_shut_until_due_and_detects_tamper(tmp_path: Path) -> None:
    store = KervanStore(tmp_path / "kervan.sqlite")
    key = load_seal_key(tmp_path)
    future = time.time() + 3600
    sealed = store.seal_capsule("Yarın", "Ocak söndürülmesin.", future, key)
    assert sealed["sealed"] is True
    assert sealed["body"] is None
    opened = store.list_capsules(key, now=future + 5)
    assert opened[0]["body"] == "Ocak söndürülmesin."
    assert opened[0]["seal_ok"] is True
    store._conn.execute("UPDATE capsules SET mac = ? WHERE id = ?", ("0" * 64, sealed["id"]))
    store._conn.commit()
    tampered = store.list_capsules(key, now=future + 5)
    assert tampered[0]["seal_ok"] is False
    assert tampered[0]["body"] is None
    store.close()


def test_constellation_clusters_and_fade_keeps_the_row(tmp_path: Path) -> None:
    store = KervanStore(tmp_path / "kervan.sqlite")
    a = store.add_star("İmece", 50, 50, "hearth")
    b = store.add_star("Kapı 3", 50, 80, "gate")
    c = store.add_star("Yalnız", 10, 10, "custom")
    store.add_bond(a["id"], b["id"], "kanıt")
    graph = store.graph()
    assert graph["cluster_count"] == 2
    assert store.fade_star(c["id"]) is True
    faded = store.graph()
    assert all(star["label"] != "Yalnız" for star in faded["stars"])
    still = store._conn.execute("SELECT faded FROM stars WHERE id = ?", (c["id"],)).fetchone()
    assert int(still["faded"]) == 1
    store.close()


def test_emek_rank_badge_and_daily_watch(tmp_path: Path) -> None:
    store = KervanStore(tmp_path / "kervan.sqlite")
    now = time.time()
    first = store.award("oath", now=now)
    assert first["awarded"] == 15
    assert any(badge["id"] == "first-oath" for badge in first["badges"])
    watch = store.award("watch", now=now)
    assert watch["awarded"] == 15
    again = store.award("watch", now=now + 10)
    assert again["awarded"] == 0
    assert again["points"] == 30
    store.close()


def test_optional_voice_degrades_without_a_key(monkeypatch) -> None:
    monkeypatch.delenv("MILYONUS_KERVAN_LLM_URL", raising=False)
    monkeypatch.delenv("MILYONUS_KERVAN_LLM_KEY", raising=False)
    voice = optional_voice("Merhaba")
    assert voice["used"] is False
    assert "unset" in voice["reason"]


def test_clusters_ignore_unknown_bonds() -> None:
    groups = cluster_ids(["a", "b"], [("a", "missing")])
    assert sorted(len(group) for group in groups) == [1, 1]
