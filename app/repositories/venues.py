from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.venues import Court, Venue


class VenueRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def in_bounding_box(
        self,
        min_lat: float,
        max_lat: float,
        min_lng: float | None,
        max_lng: float | None,
    ) -> list[tuple[Venue, int]]:
        court_count = (
            select(func.count(Court.id))
            .where(Court.venue_id == Venue.id, Court.is_active.is_(True))
            .correlate(Venue)
            .scalar_subquery()
        )
        query = select(Venue, court_count).where(
            Venue.is_active.is_(True),
            Venue.latitude.between(min_lat, max_lat),
        )
        if min_lng is not None and max_lng is not None:
            if min_lng <= max_lng:
                query = query.where(Venue.longitude.between(min_lng, max_lng))
            else:
                query = query.where(or_(Venue.longitude >= min_lng, Venue.longitude <= max_lng))
        rows = self.db.execute(query).all()
        return [(venue, int(count or 0)) for venue, count in rows]

    def get_with_courts(self, venue_id: UUID) -> Venue | None:
        return self.db.scalar(
            select(Venue)
            .options(selectinload(Venue.courts))
            .where(Venue.id == venue_id, Venue.is_active.is_(True))
        )
