from pathlib import Path

import pytest

from map_loader import load_map
from models import Ride
from routing import Routing
from matching import Matching


def create_matching():
    path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "sample-map.json"
    )

    nodes, edges = load_map(path)

    return Matching(Routing(nodes, edges))


def test_valid_match():
    matching = create_matching()

    rider1 = Ride("maryam", "A", "D", 25)
    rider2 = Ride("navid", "E", "D", 25)

    result = matching.find_match(rider1, rider2)

    assert result is not None
    assert result["totalTimeSec"] == 220
    assert result["savingSec"] == 70
    assert result["score"] == 30

    assert result["riders"][0]["soloTimeSec"] == 180
    assert result["riders"][0]["sharedTimeSec"] == 220

    assert result["riders"][0]["detourPct"] == pytest.approx(
        22.222222
    )


def test_detour_limit():
    matching = create_matching()

    rider1 = Ride("maryam", "A", "D", 20)
    rider2 = Ride("navid", "E", "D", 25)

    result = matching.find_match(rider1, rider2)

    assert result is None


def test_identical_routes():
    matching = create_matching()

    rider1 = Ride("maryam", "A", "D", 25)
    rider2 = Ride("sara", "A", "D", 25)

    result = matching.find_match(rider1, rider2)

    assert result["totalTimeSec"] == 180
    assert result["savingSec"] == 180
    assert result["score"] == 180


def test_same_rider():
    matching = create_matching()

    rider1 = Ride("maryam", "A", "D", 25)
    rider2 = Ride("maryam", "A", "D", 25)

    assert matching.find_match(rider1, rider2) is None


def test_no_shared_edge():
    matching = create_matching()

    rider1 = Ride("maryam", "A", "B", 25)
    rider2 = Ride("navid", "B", "C", 25)

    assert matching.find_match(rider1, rider2) is None


def test_unreachable_ride():
    matching = create_matching()

    rider1 = Ride("maryam", "D", "A", 25)
    rider2 = Ride("navid", "A", "D", 25)

    assert matching.find_match(rider1, rider2) is None
