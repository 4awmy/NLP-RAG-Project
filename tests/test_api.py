from fastapi.testclient import TestClient

from agentic_rag.api.app import create_app


def test_fake_mode_health_does_not_load_provider_or_index():
    app = create_app(fake_mode=True)

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"ok": True, "index_loaded": False, "fake_mode": True}
