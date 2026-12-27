from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "codeguard-ai-api"


def test_webhook_rejects_missing_signature():
    res = client.post("/api/webhooks/github", json={"action": "opened"})
    assert res.status_code == 401
