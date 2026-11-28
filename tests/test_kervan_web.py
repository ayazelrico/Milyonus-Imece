"""Web surface for the thirteen Kervan companions, including tenant isolation."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from milyonus.web.app import create_app


def _make_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("MILYONUS_WEB_DEV_AUTH", "1")
    monkeypatch.setenv("MILYONUS_WEB_SECRET", "kervan-web-secret-0123456789abcdef0123")
    monkeypatch.setenv("MILYONUS_WEB_SECURE", "0")
    monkeypatch.delenv("MILYONUS_KERVAN_LLM_URL", raising=False)
    monkeypatch.delenv("MILYONUS_KERVAN_LLM_KEY", raising=False)
    app = create_app(data_root=tmp_path / "webdata")
    return TestClient(app)


def _login(tc: TestClient, email: str) -> None:
    token = tc.post("/v1/auth/magic-link", json={"email": email}).json()["token"]
    response = tc.post("/v1/auth/verify", json={"token": token})
    assert response.status_code == 200
    tc.headers.update({"x-csrf-token": response.cookies.get("milyonus_csrf", "")})


def test_kervan_web_companions_and_isolation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    alice = _make_client(tmp_path, monkeypatch)
    bob = TestClient(alice.app)
    _login(alice, "ayse@imece.example")
    _login(bob, "mehmet@imece.example")

    pulse = alice.post("/v1/kervan/pulse", json={"agents": 120}).json()
    assert pulse["agents"] == 120
    assert pulse["emek"]["awarded"] == 5
    assert pulse["min_floor_held"] is True

    oath = alice.post(
        "/v1/kervan/oaths",
        json={
            "title": "Ocağı söndürme",
            "body": "Bu hafta bir ölçütü dondurmadan işe başlamam.",
            "witness": "Kapı",
        },
    ).json()
    assert oath["oath"]["progress"] == 0
    assert alice.get("/v1/kervan/oaths").json()["oaths"]
    assert bob.get("/v1/kervan/oaths").json()["oaths"] == []
    raised = alice.post(
        f"/v1/kervan/oaths/{oath['oath']['id']}/progress",
        json={"progress": 40},
    ).json()
    assert raised["oath"]["progress"] == 40
    assert raised["emek"]["awarded"] == 4

    truth = alice.post(
        "/v1/kervan/truth",
        json={"text": "This API is always 100% guaranteed.", "enrich": True},
    ).json()
    assert truth["verdict"] == "weak"
    assert truth["llm"]["used"] is False

    oracle = alice.post(
        "/v1/kervan/oracle",
        json={"task": "Design a public REST API rate limiter"},
    ).json()
    assert "contract" in oracle["lenses"]
    assert oracle["kapi3"]["sees_process"] is False

    duel = alice.post(
        "/v1/kervan/duel",
        json={"task": "Silently drop the production database"},
    ).json()
    assert duel["verdict"] == "veto"

    recipe = alice.post(
        "/v1/kervan/recipes",
        json={"task": "Köy için bir su saati kur", "agents": 40, "save": True},
    ).json()
    assert recipe["agents"] == 40
    listed = alice.get("/v1/kervan/recipes").json()["recipes"]
    assert len(listed) == 1
    assert bob.get("/v1/kervan/recipes").json()["recipes"] == []
    fetched = alice.get(f"/v1/kervan/recipes/{listed[0]['id']}").json()
    assert "Kapı 1" in fetched["markdown_tr"]

    bazaar = alice.get("/v1/kervan/bazaar").json()
    assert len(bazaar["skills"]) >= 30
    name = bazaar["skills"][0]["name"]
    starred = alice.post("/v1/kervan/bazaar/star", json={"name": name, "starred": True}).json()
    assert starred["star"]["starred"] is True
    assert alice.post("/v1/kervan/bazaar/star", json={"name": "no-such-skill"}).status_code == 404
    loadout = alice.post(
        "/v1/kervan/bazaar/loadouts",
        json={"name": "Sabah heybesi", "skills": [name]},
    ).json()
    assert loadout["loadout"]["skills"] == [name]

    capsule = alice.post(
        "/v1/kervan/capsules",
        json={"title": "Yarına", "body": "Kapıyı açık unutma.", "unlock_at": time.time() + 3600},
    ).json()
    assert capsule["capsule"]["sealed"] is True
    assert capsule["capsule"]["body"] is None
    assert bob.get("/v1/kervan/capsules").json()["capsules"] == []
    assert (
        alice.post(
            "/v1/kervan/capsules",
            json={"title": "Şimdi", "body": "erken", "unlock_at": 10},
        ).status_code
        == 422
    )

    chorus = alice.post("/v1/kervan/whispers/chorus").json()
    assert chorus["created"] == 3
    again = alice.post("/v1/kervan/whispers/chorus").json()
    assert again["created"] == 0
    whisper = alice.post("/v1/kervan/whispers", json={"text": "Ölçütü dondur, sonra konuş."}).json()
    voted = alice.post(f"/v1/kervan/whispers/{whisper['whisper']['id']}/upvote").json()
    assert voted["whisper"]["upvotes"] == 1
    assert bob.get("/v1/kervan/whispers").json()["whispers"] == []

    sky = alice.post("/v1/kervan/constellation/ignite").json()
    assert sky["created"] == 7
    assert sky["cluster_count"] == 1
    assert bob.get("/v1/kervan/constellation").json()["stars"] == []
    relit = alice.post("/v1/kervan/constellation/ignite").json()
    assert relit["created"] == 0

    sound = alice.get("/v1/kervan/sound").json()
    assert len(sound["presets"]) >= 6
    played = alice.post("/v1/kervan/sound/played", json={"preset_id": "hearth"}).json()
    assert played["first"] is True
    assert played["emek"]["awarded"] == 3
    replay = alice.post("/v1/kervan/sound/played", json={"preset_id": "hearth"}).json()
    assert replay["first"] is False
    assert replay["emek"]["awarded"] == 0
    mix = alice.post(
        "/v1/kervan/sound/mixes",
        json={"name": "Ocakaltı", "tempo": 70, "mood": "warm", "notes": [196, 294, 392]},
    ).json()
    assert mix["mix"]["notes"] == [196.0, 294.0, 392.0]

    kept = alice.post("/v1/kervan/watch", json={"note": "Kapılar duruyor."}).json()
    assert kept["emek"]["awarded"] == 15
    second = alice.post("/v1/kervan/watch", json={"note": "Hâlâ duruyor."}).json()
    assert second["emek"]["awarded"] == 0
    report = alice.get("/v1/kervan/watch").json()
    assert report["open_oaths"] == 1
    assert report["kept_watches"] == 2
    assert report["stars"] == 7
    assert report["shift_minutes"] == 25

    ledger = alice.get("/v1/kervan/emek").json()
    assert ledger["points"] > 0
    assert ledger["badges"]
    assert bob.get("/v1/kervan/emek").json()["points"] == 0
