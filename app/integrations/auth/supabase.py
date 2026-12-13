from typing import Any

import httpx

from app.core.config import get_settings
from app.core.errors import ServiceUnavailableError


class SupabaseAuthError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class SupabaseAuthClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.supabase_url.rstrip("/")
        self.headers = {
            "apikey": settings.supabase_anon_key,
            "Content-Type": "application/json",
        }

    def _url(self, path: str) -> str:
        if not self.base_url:
            raise ServiceUnavailableError("Authentication provider is not configured")
        return f"{self.base_url}/auth/v1{path}"

    async def _post(
        self,
        path: str,
        payload: dict[str, Any],
        access_token: str | None = None,
    ) -> httpx.Response:
        headers = dict(self.headers)
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                return await client.post(self._url(path), json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise SupabaseAuthError(504, "The authentication provider timed out. Please try again.") from exc
        except httpx.HTTPError as exc:
            raise SupabaseAuthError(502, "The authentication provider is unavailable.") from exc

    async def register(self, email: str, password: str, name: str | None) -> dict[str, Any]:
        payload: dict[str, Any] = {"email": email, "password": password}
        if name:
            payload["data"] = {"name": name}
        response = await self._post("/signup", payload)
        return self._handle(response)

    async def login(self, email: str, password: str) -> dict[str, Any]:
        response = await self._post("/token?grant_type=password", {"email": email, "password": password})
        return self._handle(response)

    async def refresh(self, refresh_token: str) -> dict[str, Any]:
        response = await self._post("/token?grant_type=refresh_token", {"refresh_token": refresh_token})
        return self._handle(response)

    async def forgot_password(self, email: str) -> dict[str, Any]:
        response = await self._post("/recover", {"email": email})
        return self._handle(response)

    async def verify_email(self, token_hash: str, type_: str) -> dict[str, Any]:
        response = await self._post("/verify", {"token_hash": token_hash, "type": type_})
        return self._handle(response)

    async def verify_otp(self, email: str, token: str, type_: str) -> dict[str, Any]:
        response = await self._post("/verify", {"email": email, "token": token, "type": type_})
        return self._handle(response)

    async def resend_verification(self, email: str) -> dict[str, Any]:
        response = await self._post("/resend", {"email": email, "type": "signup"})
        return self._handle(response)

    async def logout(self, access_token: str) -> dict[str, Any]:
        response = await self._post("/logout", {}, access_token)
        return self._handle(response)

    @staticmethod
    def _handle(response: httpx.Response) -> dict[str, Any]:
        if 200 <= response.status_code < 300:
            if not response.content:
                return {}
            return response.json()
        try:
            body = response.json()
            message = body.get("msg") or body.get("error_description") or body.get("message") or "Authentication failed"
        except Exception:
            message = "Authentication failed"
        raise SupabaseAuthError(response.status_code, str(message))
