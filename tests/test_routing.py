from pathlib import Path

from map_loader import load_map
from spatial_grid import SpatialGrid
from routing import Routing


def create_map():
    path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "sample-map.json"
    )

    return load_map(path)


def test_nearest_node():
    nodes, edges = create_map()
    grid = SpatialGrid(nodes)

    assert grid.find_nearest(0, 0).id == "A"
    assert grid.find_nearest(95, 0).id == "B"
    assert grid.find_nearest(290, 0).id == "D"


def test_nearest_node_tie():
    nodes, edges = create_map()
    grid = SpatialGrid(nodes)

    assert grid.find_nearest(50, 0).id == "A"


def test_shortest_path():
    nodes, edges = create_map()
    routing = Routing(nodes, edges)

    result = routing.shortest_path("A", "D", "distance")

    assert result["path"] == ["A", "B", "C", "D"]
    assert result["distanceM"] == 380
    assert result["timeSec"] == 180


def test_unreachable_destination():
    nodes, edges = create_map()
    routing = Routing(nodes, edges)

    result = routing.shortest_path("D", "A")

    assert result is None


def test_same_start_and_destination():
    nodes, edges = create_map()
    routing = Routing(nodes, edges)

    result = routing.shortest_path("A", "A")

    assert result["path"] == ["A"]
    assert result["distanceM"] == 0
    assert result["timeSec"] == 0


def test_traffic_effect():
    nodes, edges = create_map()
    routing = Routing(nodes, edges)

    for edge in edges:
        if edge.from_node == "B" and edge.to_node == "C":
            edge.traffic_factor = 3

    shortest = routing.shortest_path("A", "D", "distance")
    fastest = routing.shortest_path("A", "D", "time")

    assert shortest["path"] == ["A", "B", "C", "D"]
    assert shortest["distanceM"] == 380
    assert shortest["timeSec"] == 300

    assert fastest["path"] == ["A", "B", "E", "C", "D"]
    assert fastest["distanceM"] == 450
    assert fastest["timeSec"] == 220
