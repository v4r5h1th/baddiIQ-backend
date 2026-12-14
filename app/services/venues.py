from math import asin, cos, degrees, pi, radians, sin, sqrt
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.repositories.venues import VenueRepository
from app.schemas.venues import CourtRead, NearbyVenue, VenueDetail

EARTH_RADIUS_KM = 6371.0088
def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    d_lat = radians(lat2 - lat1)
    d_lng = radians(lng2 - lng1)
    a = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lng / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(min(1.0, max(0.0, a))))


class VenueService:
    def __init__(self, db: Session) -> None:
        self.repository = VenueRepository(db)

    def nearby(self, lat: float, lng: float, radius_km: float, limit: int) -> list[NearbyVenue]:
        angular_radius = radius_km / EARTH_RADIUS_KM
        lat_delta = degrees(angular_radius)
        if abs(radians(lat)) + angular_radius >= pi / 2:
            min_lng = max_lng = None
        else:
            lng_delta = degrees(asin(sin(angular_radius) / cos(radians(lat))))
            min_lng = (lng - lng_delta + 180) % 360 - 180
            max_lng = (lng + lng_delta + 180) % 360 - 180
        candidates = self.repository.in_bounding_box(
            lat - lat_delta, lat + lat_delta, min_lng, max_lng
        )
        results = []
        for venue, court_count in candidates:
            distance = haversine_km(lat, lng, venue.latitude, venue.longitude)
            if distance <= radius_km:
                results.append(
                    (distance, NearbyVenue(
                        **{k: getattr(venue, k) for k in _VENUE_FIELDS},
                        distance_km=round(distance, 2),
                        court_count=court_count,
                    ))
                )
        results.sort(key=lambda item: item[0])
        return [venue for _, venue in results[:limit]]

    def detail(self, venue_id: UUID) -> VenueDetail:
        venue = self.repository.get_with_courts(venue_id)
        if venue is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "venue_not_found", "message": "Venue was not found"},
            )
        return VenueDetail(
            **{k: getattr(venue, k) for k in _VENUE_FIELDS},
            courts=[CourtRead.model_validate(c) for c in venue.courts if c.is_active],
        )


_VENUE_FIELDS = ("id", "name", "address", "city", "country_code", "latitude", "longitude", "image_url")
