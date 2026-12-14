from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.sql import func

from app.models.devices import Device


class DeviceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert(self, user_id: UUID, values: dict[str, Any]) -> Device:
        device = self.db.scalar(
            select(Device).where(
                Device.user_id == user_id,
                Device.installation_id == values["installation_id"],
            )
        )
        if device is None:
            device = Device(user_id=user_id, **values)
            self.db.add(device)
        else:
            for field, value in values.items():
                setattr(device, field, value)
            device.last_seen_at = func.now()
        self.db.commit()
        self.db.refresh(device)
        return device

    def list_for_user(self, user_id: UUID) -> list[Device]:
        return list(
            self.db.scalars(
                select(Device).where(Device.user_id == user_id).order_by(Device.last_seen_at.desc())
            )
        )

    def delete(self, user_id: UUID, device_id: UUID) -> bool:
        device = self.db.scalar(select(Device).where(Device.id == device_id, Device.user_id == user_id))
        if device is None:
            return False
        self.db.delete(device)
        self.db.commit()
        return True
