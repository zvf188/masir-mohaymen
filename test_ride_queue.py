
from pathlib import Path
from threading import Lock, Barrier, Event
from concurrent.futures import ThreadPoolExecutor

from map_loader import load_map
from routing import Routing
from matching import Matching
from ride_queue import RideQueue


class FakeClock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def create_queue(clock):
    file_path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "sample-map.json"
    )

    nodes, edges = load_map(file_path)

    routing = Routing(nodes, edges)
    matching = Matching(routing)

    queue = RideQueue(
        routing,
        matching,
        Lock(),
        clock
    )

    return queue


def test_immediate_match():
    clock = FakeClock()
    queue = create_queue(clock)

    maryam = queue.submit(
        "maryam", "A", "D", 25, 30
    )

    sara = queue.submit(
        "sara", "A", "D", 25, 30
    )

    queue.process()

    result1 = queue.get_status(maryam)
    result2 = queue.get_status(sara)

    assert result1["status"] == "MATCHED"
    assert result2["status"] == "MATCHED"

    assert result1["matchId"] == result2["matchId"]

    assert result1["matchResult"]["savingSec"] == 180
    assert result1["matchResult"]["score"] == 180


def test_wait_for_better_match():
    clock = FakeClock()
    queue = create_queue(clock)

    maryam = queue.submit(
        "maryam", "A", "D", 25, 30
    )

    queue.process()

    clock.advance(5)

    navid = queue.submit(
        "navid", "C", "D", 25, 30
    )

    queue.process()

    assert queue.get_status(maryam)["status"] == "WAITING"
    assert queue.get_status(navid)["status"] == "WAITING"

    clock.advance(10)

    sara = queue.submit(
        "sara", "A", "D", 25, 30
    )

    queue.process()

    result1 = queue.get_status(maryam)
    result2 = queue.get_status(sara)

    assert result1["status"] == "MATCHED"
    assert result2["status"] == "MATCHED"

    assert result1["matchId"] == result2["matchId"]

    assert queue.get_status(navid)["status"] == "WAITING"

    clock.advance(20)

    queue.process()

    assert queue.get_status(navid)["status"] == "EXPIRED"


def test_match_near_deadline():
    clock = FakeClock()
    queue = create_queue(clock)

    maryam = queue.submit(
        "maryam", "A", "D", 25, 30
    )

    clock.advance(5)

    navid = queue.submit(
        "navid", "C", "D", 25, 30
    )

    queue.process()

    assert queue.get_status(maryam)["status"] == "WAITING"
    assert queue.get_status(navid)["status"] == "WAITING"

    clock.advance(19)

    queue.process()

    assert queue.get_status(maryam)["status"] == "WAITING"

    clock.advance(1)

    queue.process()

    result1 = queue.get_status(maryam)
    result2 = queue.get_status(navid)

    assert result1["status"] == "MATCHED"
    assert result2["status"] == "MATCHED"

    assert result1["matchId"] == result2["matchId"]
    assert result1["matchResult"]["savingSec"] == 60


def test_expiration():
    clock = FakeClock()
    queue = create_queue(clock)

    maryam = queue.submit(
        "maryam", "A", "D", 25, 30
    )

    clock.advance(29)

    queue.process()

    assert queue.requests[maryam].status == "WAITING"

    clock.advance(1)

    queue.process()

    assert queue.requests[maryam].status == "EXPIRED"
    assert maryam not in queue.waiting


def test_concurrent_requests():
    clock = FakeClock()
    queue = create_queue(clock)

    maryam = queue.submit(
        "maryam", "A", "D", 25, 30
    )

    barrier = Barrier(2)

    def submit_ride(rider_id):
        barrier.wait()

        if rider_id == "navid":
            start = "B"
            destination = "D"
        else:
            start = "A"
            destination = "C"

        request_id = queue.submit(
            rider_id, start, destination, 25, 30
        )

        queue.process()

        return request_id

    with ThreadPoolExecutor(max_workers=2) as executor:
        future1 = executor.submit(submit_ride, "navid")
        future2 = executor.submit(submit_ride, "sara")

        navid = future1.result()
        sara = future2.result()

    results = [
        queue.get_status(maryam),
        queue.get_status(navid),
        queue.get_status(sara)
    ]

    matched = []
    waiting = []

    for result in results:
        if result["status"] == "MATCHED":
            matched.append(result)

        if result["status"] == "WAITING":
            waiting.append(result)

    assert len(matched) == 2
    assert len(waiting) == 1

    assert matched[0]["matchId"] == matched[1]["matchId"]
    assert queue.get_status(maryam)["status"] == "MATCHED"


def test_automatic_scheduler():
    import time

    queue = create_queue(time.monotonic)

    queue.wait_threshold = 4

    matched_event = Event()

    original_register = queue.register_match

    def register_match(key):
        result = original_register(key)

        if result:
            matched_event.set()

        return result

    queue.register_match = register_match

    queue.start_worker()

    try:
        maryam = queue.submit(
            "maryam", "A", "D", 25, 5
        )

        navid = queue.submit(
            "navid", "C", "D", 25, 5
        )

        assert matched_event.wait(timeout=4)

        assert queue.get_status(maryam)["status"] == "MATCHED"
        assert queue.get_status(navid)["status"] == "MATCHED"

    finally:
        queue.stop_worker()

