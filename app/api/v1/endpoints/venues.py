from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import DatabaseSession
from app.core.security import get_current_claims
from app.schemas.venues import NearbyVenue, VenueDetail
from app.services.venues import VenueService

router = APIRouter(dependencies=[Depends(get_current_claims)])


@router.get("/nearby", response_model=list[NearbyVenue])
async def nearby_venues(
    db: DatabaseSession,
    lat: float = Query(ge=-90, le=90),
    lng: float = Query(ge=-180, le=180),
    radius_km: float = Query(default=10, gt=0, le=100),
    limit: int = Query(default=20, ge=1, le=50),
) -> list[NearbyVenue]:
    return VenueService(db).nearby(lat, lng, radius_km, limit)


@router.get("/{venue_id}", response_model=VenueDetail)
async def get_venue(venue_id: UUID, db: DatabaseSession) -> VenueDetail:
    return VenueService(db).detail(venue_id)
