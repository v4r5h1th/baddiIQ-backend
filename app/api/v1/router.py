from fastapi import APIRouter

from app.api.v1.endpoints import auth, court_sessions, devices, health, users, venues

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(venues.router, prefix="/venues", tags=["venues"])
api_router.include_router(devices.router, prefix="/devices", tags=["devices"])
api_router.include_router(court_sessions.router, prefix="/court-sessions", tags=["court sessions"])
