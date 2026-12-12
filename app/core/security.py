import ssl
from functools import lru_cache
from typing import Any
from uuid import UUID

import certifi
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from app.core.config import get_settings


class AuthenticationError(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=401,
            detail={"code": "invalid_token", "message": "Invalid or missing authentication token"},
        )


@lru_cache
def _jwks_client(jwks_url: str) -> PyJWKClient:
    # Explicit CA bundle: urllib on macOS python.org builds has no system certs.
    context = ssl.create_default_context(cafile=certifi.where())
    return PyJWKClient(jwks_url, timeout=10, ssl_context=context)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    options = {
        "verify_aud": True,
        "verify_exp": True,
        "verify_iss": bool(settings.supabase_jwt_issuer),
    }
    try:
        if settings.supabase_jwt_secret:
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
                issuer=settings.supabase_jwt_issuer or None,
                options=options,
            )
        else:
            if not settings.supabase_url:
                raise AuthenticationError()
            jwks_client = _jwks_client(
                f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
            )
            signing_key = jwks_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                audience="authenticated",
                issuer=settings.supabase_jwt_issuer or None,
                options=options,
            )
    except AuthenticationError:
        raise
    except jwt.PyJWTError as exc:
        raise AuthenticationError() from exc

    subject = payload.get("sub")
    if not subject:
        raise AuthenticationError()
    try:
        UUID(str(subject))
    except ValueError as exc:
        raise AuthenticationError() from exc
    return payload


bearer_scheme = HTTPBearer(auto_error=False)


async def get_access_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None or not credentials.credentials.strip():
        raise AuthenticationError()
    return credentials.credentials.strip()


async def get_current_claims(token: str = Depends(get_access_token)) -> dict[str, Any]:
    return decode_access_token(token)
