from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CourtRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    number: int
    name: Optional[str] = None


class VenueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    address: Optional[str] = None
    city: Optional[str] = None
    country_code: Optional[str] = None
    latitude: float
    longitude: float
    image_url: Optional[str] = None


class NearbyVenue(VenueRead):
    distance_km: float
    court_count: int


class VenueDetail(VenueRead):
    courts: list[CourtRead]
