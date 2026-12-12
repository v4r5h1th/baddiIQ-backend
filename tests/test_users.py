from uuid import uuid4

from app.core.security import get_current_claims
from app.main import app


def test_profile_create_update_and_settings(client):
    user_id = uuid4()

    async def override_claims():
        return {
            "sub": str(user_id),
            "email": "alex@example.com",
            "user_metadata": {"name": "Alex Carter"},
        }

    app.dependency_overrides[get_current_claims] = override_claims

    profile_response = client.get("/api/v1/users/me")
    assert profile_response.status_code == 200
    assert profile_response.json()["email"] == "alex@example.com"
    assert profile_response.json()["name"] == "Alex Carter"

    update_response = client.patch(
        "/api/v1/users/me",
        json={
            "name": "Alex Updated",
            "age": 24,
            "playing_hand": "right",
            "skill_level": "advanced",
            "playing_goals": "Improve consistency",
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Alex Updated"
    assert update_response.json()["playing_goals"] == "Improve consistency"

    settings_response = client.patch(
        "/api/v1/users/me/settings",
        json={
            "theme": "forest",
            "push_notifications": False,
            "streaming_quality": "720p",
            "data_saver_mode": True,
        },
    )
    assert settings_response.status_code == 200
    assert settings_response.json()["theme"] == "forest"
    assert settings_response.json()["push_notifications"] is False
