def test_register_validates_password_length(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "alex@example.com", "password": "short"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_login_validates_email(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "not-an-email", "password": "password123"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_verify_otp_validates_code(client):
    response = client.post(
        "/api/v1/auth/verify-otp",
        json={"email": "alex@example.com", "token": "abc"},
    )

    assert response.status_code == 422


def test_cors_allows_expo_web_origin(client):
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:8081",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,authorization",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:8081"


def test_provider_timeout_returns_error_envelope(client, monkeypatch):
    import httpx

    async def timeout_post(self, *args, **kwargs):
        raise httpx.ReadTimeout("slow")

    monkeypatch.setattr(httpx.AsyncClient, "post", timeout_post)

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "alex@example.com", "password": "password123"},
    )

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "authentication_failed"
