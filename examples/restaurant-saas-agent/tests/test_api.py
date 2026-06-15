"""FastAPI 服务层测试 (TestClient，离线)。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.server import create_app


def _client():
    return TestClient(create_app())


def test_health():
    resp = _client().get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_chat_recommendation():
    resp = _client().post(
        "/chat", json={"message": "推荐点辣的下饭菜", "session_id": "api-1"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["session_id"] == "api-1"
    assert body["reply"]
    assert body["tool_calls"][0]["tool"] == "get_recommendations"
