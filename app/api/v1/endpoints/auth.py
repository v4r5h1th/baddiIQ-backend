from fastapi import APIRouter, Header, HTTPException, status

from app.integrations.auth.supabase import SupabaseAuthClient, SupabaseAuthError
from app.schemas.auth import (
    AuthTokens,
    ForgotPasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResendVerificationRequest,
    VerifyEmailRequest,
    VerifyOtpRequest,
)

router = APIRouter()


def _provider_error(exc: SupabaseAuthError) -> HTTPException:
    code = "authentication_failed"
    if exc.status_code in (400, 422):
        code = "invalid_credentials"
    return HTTPException(
        status_code=exc.status_code if exc.status_code in (400, 401, 403, 429) else 502,
        detail={"code": code, "message": exc.message},
    )


def _auth_tokens(payload: dict) -> AuthTokens:
    return AuthTokens(
        access_token=payload.get("access_token", ""),
        refresh_token=payload.get("refresh_token"),
        token_type=payload.get("token_type", "bearer"),
        expires_in=payload.get("expires_in"),
        user=payload.get("user"),
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest) -> AuthTokens:
    try:
        response = await SupabaseAuthClient().register(
            payload.email,
            payload.password,
            payload.name,
        )
    except SupabaseAuthError as exc:
        raise _provider_error(exc) from exc
    return _auth_tokens(response)


@router.post("/login")
async def login(payload: LoginRequest) -> AuthTokens:
    try:
        response = await SupabaseAuthClient().login(payload.email, payload.password)
    except SupabaseAuthError as exc:
        raise _provider_error(exc) from exc
    return _auth_tokens(response)


@router.post("/refresh")
async def refresh(payload: RefreshRequest) -> AuthTokens:
    try:
        response = await SupabaseAuthClient().refresh(payload.refresh_token)
    except SupabaseAuthError as exc:
        raise _provider_error(exc) from exc
    return _auth_tokens(response)


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(payload: ForgotPasswordRequest) -> dict:
    try:
        await SupabaseAuthClient().forgot_password(payload.email)
    except SupabaseAuthError as exc:
        raise _provider_error(exc) from exc
    return {"message": "If the account exists, a password reset email was sent"}


@router.post("/verify-email")
async def verify_email(payload: VerifyEmailRequest) -> AuthTokens:
    try:
        response = await SupabaseAuthClient().verify_email(payload.token_hash, payload.type)
    except SupabaseAuthError as exc:
        raise _provider_error(exc) from exc
    return _auth_tokens(response)


@router.post("/verify-otp")
async def verify_otp(payload: VerifyOtpRequest) -> AuthTokens:
    try:
        response = await SupabaseAuthClient().verify_otp(payload.email, payload.token, payload.type)
    except SupabaseAuthError as exc:
        raise _provider_error(exc) from exc
    return _auth_tokens(response)


@router.post("/resend-verification", status_code=status.HTTP_202_ACCEPTED)
async def resend_verification(payload: ResendVerificationRequest) -> dict:
    try:
        await SupabaseAuthClient().resend_verification(payload.email)
    except SupabaseAuthError as exc:
        raise _provider_error(exc) from exc
    return {"message": "If the account exists, a verification email was sent"}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(authorization: str = Header(..., alias="Authorization")) -> None:
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=401,
            detail={"code": "invalid_token", "message": "Invalid or missing authentication token"},
        )
    try:
        await SupabaseAuthClient().logout(authorization.split(None, 1)[1])
    except SupabaseAuthError as exc:
        raise _provider_error(exc) from exc
