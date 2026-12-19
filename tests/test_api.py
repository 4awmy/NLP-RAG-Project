from uuid import UUID

from fastapi.testclient import TestClient

from agentic_rag.api.app import create_app


def test_fake_mode_health_does_not_load_provider_or_index():
    app = create_app(fake_mode=True)

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"ok": True, "index_loaded": False, "fake_mode": True}


def test_thread_creation_returns_uuid_and_empty_state():
    app = create_app(fake_mode=True)

    with TestClient(app) as client:
        created = client.post("/threads")
        thread_id = created.json()["thread_id"]
        UUID(thread_id)
        state = client.get(f"/threads/{thread_id}/state")

    assert created.status_code == 200
    assert state.status_code == 200
    assert state.json()["pending"] is None
    assert state.json()["next"] == []
    assert state.json()["summary"]["route"] is None


def test_unknown_thread_state_returns_not_found():
    with TestClient(create_app(fake_mode=True)) as client:
        response = client.get("/threads/not-a-thread/state")

    assert response.status_code == 404
