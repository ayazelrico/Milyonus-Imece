"""Production login, metrics, API key scope, and the dev-auth image gate."""

import os
import subprocess
from pathlib import Path

import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from milyonus.web.app import create_app  # noqa: E402
from milyonus.web.mailer import login_link  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("MILYONUS_WEB_DEV_AUTH", "1")
    monkeypatch.setenv("MILYONUS_WEB_SECRET", "test-secret-key-32bytes-minimum!!")
    monkeypatch.delenv("MILYONUS_WEB_SECURE", raising=False)
    monkeypatch.delenv("MILYONUS_METRICS_TOKEN", raising=False)
    app = create_app(data_root=tmp_path / "web")
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str = "scope@example.com") -> None:
    tok = client.post("/v1/auth/magic-link", json={"email": email}).json()["token"]
    client.post("/v1/auth/verify", json={"token": tok})
    client.headers["x-csrf-token"] = client.cookies.get("milyonus_csrf", "")


def test_login_link_uses_fragment_unless_legacy(monkeypatch):
    monkeypatch.setenv("MILYONUS_WEB_PUBLIC_URL", "https://app.example")
    monkeypatch.delenv("MILYONUS_WEB_LEGACY_QUERY_TOKEN", raising=False)
    link = login_link("abc123")
    assert "#login_token=abc123" in link
    assert "login_token=" not in link.split("#", 1)[0]
    monkeypatch.setenv("MILYONUS_WEB_LEGACY_QUERY_TOKEN", "1")
    legacy = login_link("abc123")
    assert "?login_token=abc123" in legacy


def test_metrics_closed_when_secure(client, monkeypatch):
    assert client.get("/metrics").status_code == 200
    # Log in before SECURE=1 so the cookie is not marked Secure (TestClient is HTTP).
    _login(client)
    monkeypatch.setenv("MILYONUS_WEB_SECURE", "1")
    anon = TestClient(client.app)
    assert anon.get("/metrics").status_code == 401
    assert client.get("/metrics").status_code == 200
    monkeypatch.setenv("MILYONUS_METRICS_TOKEN", "metrics-secret")
    assert (
        anon.get("/metrics", headers={"Authorization": "Bearer metrics-secret"}).status_code == 200
    )


def test_api_key_scope_and_expiry(client):
    _login(client)
    created = client.post(
        "/v1/api-keys", json={"name": "reader", "scope": "read", "ttl_hours": 2}
    ).json()
    assert created["scope"] == "read"
    raw = created["key"]
    anon = TestClient(client.app)
    assert anon.get("/v1/sessions", headers={"Authorization": f"Bearer {raw}"}).status_code == 200
    assert (
        anon.post(
            "/v1/sessions",
            headers={"Authorization": f"Bearer {raw}"},
            json={"title": "nope"},
        ).status_code
        == 403
    )
    listed = client.get("/v1/api-keys").json()
    assert listed[0]["scope"] == "read"
    assert listed[0]["expires_at"] is not None


def test_dev_seed_hidden_without_flag(tmp_path, monkeypatch):
    monkeypatch.setenv("MILYONUS_WEB_SECRET", "test-secret-key-32bytes-minimum!!")
    monkeypatch.setenv("MILYONUS_WEB_SECURE", "1")
    monkeypatch.delenv("MILYONUS_WEB_DEV_AUTH", raising=False)
    app = create_app(data_root=tmp_path / "prod")
    with TestClient(app) as c:
        assert c.post("/v1/dev/seed-approval", json={"session_id": "sess_missing"}).status_code in (
            401,
            404,
        )


def test_seed_approval_round_trip(client):
    _login(client)
    sid = client.post("/v1/sessions", json={"title": "approve me"}).json()["id"]
    seeded = client.post("/v1/dev/seed-approval", json={"session_id": sid}).json()
    assert seeded["approval_id"].startswith("a_")
    detail = client.get(f"/v1/sessions/{sid}").json()
    assert detail["pending_approvals"][0]["name"] == "send_email"
    assert (
        client.post(
            f"/v1/approvals/{seeded['approval_id']}",
            json={"decision": "allow"},
        ).status_code
        == 200
    )


def test_entrypoint_refuses_dev_auth():
    script = Path("deploy/entrypoint.sh")
    env = {k: v for k, v in os.environ.items() if k != "MILYONUS_WEB_DEV_AUTH"}
    env["MILYONUS_WEB_DEV_AUTH"] = "1"
    proc = subprocess.run(
        ["sh", str(script), "--version"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 78
    assert "DEV_AUTH" in proc.stderr
