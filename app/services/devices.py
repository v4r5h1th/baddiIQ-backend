from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.repositories.devices import DeviceRepository
from app.repositories.users import UserRepository
from app.schemas.devices import DeviceRead, DeviceRegister


class DeviceService:
    def __init__(self, db: Session) -> None:
        self.repository = DeviceRepository(db)
        self.users = UserRepository(db)

    def register(self, user_id: UUID, payload: DeviceRegister) -> DeviceRead:
        if self.users.get(user_id) is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "user_not_found", "message": "User profile was not found"},
            )
        device = self.repository.upsert(user_id, payload.model_dump())
        return DeviceRead.model_validate(device)

    def list(self, user_id: UUID) -> list[DeviceRead]:
        return [DeviceRead.model_validate(d) for d in self.repository.list_for_user(user_id)]

    def remove(self, user_id: UUID, device_id: UUID) -> None:
        if not self.repository.delete(user_id, device_id):
            raise HTTPException(
                status_code=404,
                detail={"code": "device_not_found", "message": "Device was not found"},
            )
