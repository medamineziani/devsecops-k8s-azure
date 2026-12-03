from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_not_ready_without_secret(monkeypatch):
    monkeypatch.delenv("API_TOKEN", raising=False)
    assert client.get("/ready").status_code == 503


def test_ready_with_secret(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "s3cr3t-value")
    assert client.get("/ready").status_code == 200


def test_info_never_leaks_secret(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "s3cr3t-value")
    r = client.get("/api/info")
    assert r.status_code == 200
    assert "s3cr3t-value" not in r.text


def test_protected_requires_token(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "s3cr3t-value")
    assert client.get("/api/protected").status_code == 401
    assert client.get("/api/protected", headers={"Authorization": "Bearer wrong"}).status_code == 401
    ok = client.get("/api/protected", headers={"Authorization": "Bearer s3cr3t-value"})
    assert ok.status_code == 200


def test_protected_denied_when_secret_missing(monkeypatch):
    monkeypatch.delenv("API_TOKEN", raising=False)
    assert client.get("/api/protected", headers={"Authorization": "Bearer "}).status_code == 401


def test_docs_disabled():
    assert client.get("/docs").status_code == 404
