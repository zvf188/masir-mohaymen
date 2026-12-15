import json
from pathlib import Path

import pytest
import database

from map_loader import load_map


MAP_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "sample-map.json"
)


def test_save_and_load_map(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database, "DB_PATH", tmp_path / "test.db"
    )

    nodes, edges = load_map(MAP_PATH)

    database.save_map(nodes, edges)

    saved_nodes, saved_edges = database.load_saved_map()

    assert len(saved_nodes) == 5
    assert len(saved_edges) == 5

    assert {node.id for node in saved_nodes} == {
        "A", "B", "C", "D", "E"
    }


def test_repeated_import(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database, "DB_PATH", tmp_path / "test.db"
    )

    nodes, edges = load_map(MAP_PATH)

    database.save_map(nodes, edges)
    database.save_map(nodes, edges)

    saved_nodes, saved_edges = database.load_saved_map()

    assert len(saved_nodes) == 5
    assert len(saved_edges) == 5


def test_traffic_persistence(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database, "DB_PATH", tmp_path / "test.db"
    )

    nodes, edges = load_map(MAP_PATH)

    database.save_map(nodes, edges)
    database.update_traffic("B", "C", 3)

    saved_nodes, saved_edges = database.load_saved_map()

    target_edge = None

    for edge in saved_edges:
        if edge.from_node == "B" and edge.to_node == "C":
            target_edge = edge
            break

    assert target_edge is not None
    assert target_edge.traffic_factor == 3
    assert target_edge.get_time() == 180


def test_invalid_traffic_edge(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database, "DB_PATH", tmp_path / "test.db"
    )

    nodes, edges = load_map(MAP_PATH)

    database.save_map(nodes, edges)

    with pytest.raises(ValueError):
        database.update_traffic("D", "A", 3)


@pytest.mark.parametrize(
    "field,value",
    [
        ("distanceM", 0),
        ("distanceM", -10),
        ("baseTimeSec", 0),
        ("trafficFactor", 0.5),
        ("to", "UNKNOWN")
    ]
)
def test_invalid_edge(tmp_path, field, value):
    with open(MAP_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    data["edges"][0][field] = value

    invalid_path = tmp_path / "invalid.json"

    with open(invalid_path, "w", encoding="utf-8") as file:
        json.dump(data, file)

    with pytest.raises(ValueError):
        load_map(invalid_path)


def test_duplicate_node(tmp_path):
    with open(MAP_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    data["nodes"].append(data["nodes"][0])

    invalid_path = tmp_path / "invalid.json"

    with open(invalid_path, "w", encoding="utf-8") as file:
        json.dump(data, file)

    with pytest.raises(ValueError):
        load_map(invalid_path)


def test_duplicate_edge(tmp_path):
    with open(MAP_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    data["edges"].append(data["edges"][0])

    invalid_path = tmp_path / "invalid.json"

    with open(invalid_path, "w", encoding="utf-8") as file:
        json.dump(data, file)

    with pytest.raises(ValueError):
        load_map(invalid_path)
