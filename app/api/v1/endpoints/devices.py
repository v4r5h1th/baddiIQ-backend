from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.dependencies import DatabaseSession, claim_user_id
from app.core.security import get_current_claims
from app.schemas.devices import DeviceRead, DeviceRegister
from app.services.devices import DeviceService

router = APIRouter()


@router.put("/me", response_model=DeviceRead)
async def register_device(
    payload: DeviceRegister,
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> DeviceRead:
    return DeviceService(db).register(claim_user_id(claims), payload)


@router.get("", response_model=list[DeviceRead])
async def list_devices(
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> list[DeviceRead]:
    return DeviceService(db).list(claim_user_id(claims))


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_device(
    device_id: UUID,
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> None:
    DeviceService(db).remove(claim_user_id(claims), device_id)
