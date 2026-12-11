"""GET /v1/me is the light session probe. Export stays available."""

import pytest
from typer.testing import CliRunner

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from milyonus.web.app import create_app  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("MILYONUS_WEB_DEV_AUTH", "1")
    monkeypatch.setenv("MILYONUS_WEB_SECRET", "test-secret-key-32bytes-minimum!!")
    app = create_app(data_root=tmp_path / "web")
    with TestClient(app) as c:
        yield c


def test_me_returns_locale_without_replacing_export(client):
    token = client.post("/v1/auth/magic-link", json={"email": "me@example.com"}).json()["token"]
    client.post("/v1/auth/verify", json={"token": token})
    client.headers["x-csrf-token"] = client.cookies.get("milyonus_csrf", "")
    me = client.get("/v1/me")
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "me@example.com"
    assert body["locale"] == "en"
    assert body["scope"] == "readwrite"
    exported = client.get("/v1/export")
    assert exported.status_code == 200
    assert "sessions" in exported.json()


def test_web_help_keeps_the_extra_name():
    from milyonus.cli.app import app

    result = CliRunner().invoke(app, ["web", "--help"])
    assert result.exit_code == 0
    assert "web extra" in result.stdout
    rejected = CliRunner().invoke(app, ["web", "--host", "127.0.0.1"])
    assert rejected.exit_code != 0
