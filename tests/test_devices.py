from uuid import uuid4

from app.core.security import get_current_claims
from app.main import app


def test_device_registration_is_idempotent_and_user_scoped(client):
    user_id = uuid4()

    async def claims():
        return {"sub": str(user_id), "email": "player@example.com"}

    app.dependency_overrides[get_current_claims] = claims
    assert client.get("/api/v1/users/me").status_code == 200
    body = {"installation_id": "installation-123", "platform": "ios", "name": "Phone"}
    first = client.put("/api/v1/devices/me", json=body)
    assert first.status_code == 200
    assert "push_token" not in first.json()

    body["name"] = "Updated phone"
    second = client.put("/api/v1/devices/me", json=body)
    assert second.json()["id"] == first.json()["id"]
    assert len(client.get("/api/v1/devices").json()) == 1
    assert client.get("/api/v1/devices").json()[0]["name"] == "Updated phone"

    other_id = uuid4()

    async def other_claims():
        return {"sub": str(other_id), "email": "other@example.com"}

    app.dependency_overrides[get_current_claims] = other_claims
    assert client.get("/api/v1/devices").json() == []
    assert client.delete(f"/api/v1/devices/{first.json()['id']}").status_code == 404

    app.dependency_overrides[get_current_claims] = claims
    assert client.delete(f"/api/v1/devices/{first.json()['id']}").status_code == 204
    assert client.get("/api/v1/devices").json() == []
