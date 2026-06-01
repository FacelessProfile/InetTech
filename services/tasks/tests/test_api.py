from __future__ import annotations

import store
from fastapi.testclient import TestClient

from main import app


def setup_function():
    store.clear_memory_for_tests()


def test_list_and_create():
    client = TestClient(app)
    assert client.get("/api/tasks").json() == []
    r = client.post("/api/tasks", json={"title": "Lab", "due": "2026-05-20"})
    assert r.status_code == 201
    data = r.json()
    assert data["title"] == "Lab"
    assert data["due"] == "2026-05-20"
    assert "id" in data
    listed = client.get("/api/tasks").json()
    assert len(listed) == 1
    assert listed[0]["title"] == "Lab"
