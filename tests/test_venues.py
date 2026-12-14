from uuid import uuid4

from app.core.security import get_current_claims
from app.db.session import get_db
from app.main import app
from app.models.venues import Court, Venue


def _seed():
    db = next(app.dependency_overrides[get_db]())
    near_id = uuid4()
    inactive_id = uuid4()
    db.add_all(
        [
            Venue(id=near_id, name="Near", latitude=12.9716, longitude=77.5946, is_active=True),
            Venue(id=uuid4(), name="Far", latitude=13.3, longitude=77.6, is_active=True),
            Venue(id=inactive_id, name="Closed", latitude=12.9716, longitude=77.5946, is_active=False),
        ]
    )
    db.add_all(
        [
            Court(venue_id=near_id, number=1, name="Court 1", is_active=True),
            Court(venue_id=near_id, number=2, name="Court 2", is_active=False),
        ]
    )
    db.commit()
    db.close()
    return near_id, inactive_id


def test_nearby_and_detail_only_include_active(client):
    async def claims():
        return {"sub": str(uuid4())}

    app.dependency_overrides[get_current_claims] = claims
    near_id, inactive_id = _seed()
    response = client.get("/api/v1/venues/nearby?lat=12.9716&lng=77.5946&radius_km=5")
    assert response.status_code == 200
    assert [v["name"] for v in response.json()] == ["Near"]
    assert response.json()[0]["court_count"] == 1
    assert response.json()[0]["distance_km"] == 0

    detail = client.get(f"/api/v1/venues/{near_id}")
    assert detail.status_code == 200
    assert [c["number"] for c in detail.json()["courts"]] == [1]
    assert client.get(f"/api/v1/venues/{inactive_id}").status_code == 404


def test_nearby_requires_authentication_and_valid_coordinates(client):
    assert client.get("/api/v1/venues/nearby?lat=0&lng=0").status_code == 401

    async def claims():
        return {"sub": str(uuid4())}

    app.dependency_overrides[get_current_claims] = claims
    assert client.get("/api/v1/venues/nearby?lat=91&lng=0").status_code == 422


def test_nearby_across_antimeridian_and_near_pole(client):
    async def claims():
        return {"sub": str(uuid4())}

    app.dependency_overrides[get_current_claims] = claims
    db = next(app.dependency_overrides[get_db]())
    db.add_all(
        [
            Venue(name="Across date line", latitude=0, longitude=-179.99),
            Venue(name="Across pole", latitude=89.999, longitude=180),
            Venue(name="Near radius edge", latitude=0.08985, longitude=0),
        ]
    )
    db.commit()
    db.close()
    date_line = client.get("/api/v1/venues/nearby?lat=0&lng=179.99&radius_km=5")
    assert [v["name"] for v in date_line.json()] == ["Across date line"]
    pole = client.get("/api/v1/venues/nearby?lat=89.999&lng=0&radius_km=1")
    assert [v["name"] for v in pole.json()] == ["Across pole"]
    edge = client.get("/api/v1/venues/nearby?lat=0&lng=0&radius_km=10")
    assert [v["name"] for v in edge.json()] == ["Near radius edge"]
