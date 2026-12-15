from pathlib import Path

import pytest
import database

from fastapi.testclient import TestClient
from map_loader import load_map
from main import app


@pytest.fixture
def prepare_database(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database, "DB_PATH", tmp_path / "test.db"
    )

    path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "sample-map.json"
    )

    nodes, edges = load_map(path)
    database.save_map(nodes, edges)


def test_route_api(prepare_database):
    with TestClient(app) as client:
        response = client.post(
            "/routes",
            json={
                "start": [0, 0],
                "destination": [300, 0],
                "optimize": "distance"
            }
        )

        assert response.status_code == 200
        assert response.json()["distanceM"] == 380
        assert response.json()["timeSec"] == 180


def test_traffic_api(prepare_database):
    with TestClient(app) as client:
        response = client.patch(
            "/edges/B/C",
            json={"trafficFactor": 3}
        )

        assert response.status_code == 200

        response = client.post(
            "/routes",
            json={
                "start": [0, 0],
                "destination": [300, 0],
                "optimize": "time"
            }
        )

        assert response.status_code == 200
        assert response.json()["timeSec"] == 220

    with TestClient(app) as client:
        response = client.post(
            "/routes",
            json={
                "start": [0, 0],
                "destination": [300, 0],
                "optimize": "time"
            }
        )

        assert response.json()["timeSec"] == 220


def test_unreachable_route_api(prepare_database):
    with TestClient(app) as client:
        response = client.post(
            "/routes",
            json={
                "start": [300, 0],
                "destination": [0, 0]
            }
        )

        assert response.status_code == 404


def test_create_ride_api(prepare_database):
    with TestClient(app) as client:
        response = client.post(
            "/rides",
            json={
                "riderId": "maryam",
                "start": [0, 0],
                "destination": [300, 0],
                "maxWaitSec": 30
            }
        )

        assert response.status_code == 201

        request_id = response.json()["requestId"]

        response = client.get("/rides/" + request_id)

        assert response.status_code == 200
        assert response.json()["status"] == "WAITING"


@pytest.mark.parametrize(
    "start,destination",
    [
        ([300, 0], [0, 0]),
        ([0, 0], [0, 0])
    ]
)
def test_invalid_ride_api(
    prepare_database, start, destination
):
    with TestClient(app) as client:
        response = client.post(
            "/rides",
            json={
                "riderId": "maryam",
                "start": start,
                "destination": destination,
                "maxWaitSec": 30
            }
        )

        assert response.status_code == 400


def test_unknown_ride_api(prepare_database):
    with TestClient(app) as client:
        response = client.get("/rides/unknown")

        assert response.status_code == 404
