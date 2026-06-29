import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import artic
from app.database import Base, get_db
from app.main import app

# Use a separate in-memory SQLite database for tests.
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    """Create a clean schema before each test and drop it afterwards."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def mock_artwork(monkeypatch):
    """Replace the external API call so tests are fast and do not hit the network."""
    artic._artwork_cache.clear()

    async def fake_get_artwork(external_id: str):
        if external_id == "missing":
            return None
        return {"id": external_id, "title": f"Artwork {external_id}"}

    monkeypatch.setattr(artic, "get_artwork", fake_get_artwork)


@pytest.fixture
def client():
    return TestClient(app)


def test_create_project_minimal(client):
    response = client.post("/projects", json={"name": "Solo trip"})
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Solo trip"
    assert data["status"] == "active"
    assert data["places"] == []


def test_create_project_with_places(client):
    response = client.post(
        "/projects",
        json={"name": "Italy", "places": [{"external_id": "100"},
                                          {"external_id": "200"}]},
    )
    assert response.status_code == 201
    data = response.json()
    assert len(data["places"]) == 2
    assert data["places"][0]["title"] == "Artwork 100"
    assert data["places"][0]["visited"] is False


def test_create_project_with_missing_place_returns_422(client):
    response = client.post(
        "/projects", json={"name": "Trip", "places": [{"external_id": "missing"}]}
    )
    assert response.status_code == 422


def test_create_project_with_too_many_places_returns_422(client):
    places = [{"external_id": str(i)} for i in range(11)]
    response = client.post("/projects", json={"name": "Trip", "places": places})
    assert response.status_code == 422


def test_update_project(client):
    project_id = client.post("/projects", json={"name": "Old"}).json()["id"]
    response = client.patch(
        f"/projects/{project_id}", json={"name": "New", "description": "Updated"}
    )
    assert response.status_code == 200
    assert response.json()["name"] == "New"
    assert response.json()["description"] == "Updated"


def test_get_unknown_project_returns_404(client):
    assert client.get("/projects/9999").status_code == 404


def test_add_place_to_project(client):
    project_id = client.post("/projects", json={"name": "Trip"}).json()["id"]
    response = client.post(f"/projects/{project_id}/places", json={"external_id": "1"})
    assert response.status_code == 201
    assert response.json()["title"] == "Artwork 1"


def test_cannot_add_duplicate_place(client):
    project_id = client.post("/projects", json={"name": "Trip"}).json()["id"]
    client.post(f"/projects/{project_id}/places", json={"external_id": "1"})
    response = client.post(f"/projects/{project_id}/places", json={"external_id": "1"})
    assert response.status_code == 409


def test_cannot_exceed_place_limit(client):
    project_id = client.post("/projects", json={"name": "Big"}).json()["id"]
    for i in range(10):
        assert (
            client.post(f"/projects/{project_id}/places",
                        json={"external_id": str(i)}).status_code
            == 201
        )
    response = client.post(f"/projects/{project_id}/places", json={"external_id": "10"})
    assert response.status_code == 409


def test_marking_all_places_visited_completes_project(client):
    project = client.post(
        "/projects", json={"name": "Trip", "places": [{"external_id": "1"}]}
    ).json()
    project_id = project["id"]
    place_id = project["places"][0]["id"]

    response = client.patch(
        f"/projects/{project_id}/places/{place_id}", json={"visited": True}
    )
    assert response.status_code == 200
    assert response.json()["visited"] is True

    project_after = client.get(f"/projects/{project_id}").json()
    assert project_after["status"] == "completed"


def test_cannot_delete_project_with_visited_place(client):
    project = client.post(
        "/projects", json={"name": "Trip", "places": [{"external_id": "1"}]}
    ).json()
    project_id = project["id"]
    place_id = project["places"][0]["id"]
    client.patch(f"/projects/{project_id}/places/{place_id}", json={"visited": True})

    response = client.delete(f"/projects/{project_id}")
    assert response.status_code == 409


def test_delete_project_success(client):
    project_id = client.post("/projects", json={"name": "Temp"}).json()["id"]
    assert client.delete(f"/projects/{project_id}").status_code == 204
    assert client.get(f"/projects/{project_id}").status_code == 404
