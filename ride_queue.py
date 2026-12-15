import heapq
import time
import uuid

from threading import Thread, Condition
from models import RideRequest, RideStatus


class MatchCache:
    def __init__(self, matching):
        self.matching = matching
        self.results = {}
        self.heap = []
        self.pending = set()

    def add(self, request_id):
        self.pending.add(request_id)

    def remove(self, request_id, waiting):
        self.pending.discard(request_id)

        for other_id in waiting:
            key = tuple(sorted((request_id, other_id)))
            self.results.pop(key, None)

    def calculate(self, requests, waiting):
        for request_id in sorted(self.pending):
            if request_id not in waiting:
                continue

            for other_id in sorted(waiting):
                if request_id == other_id:
                    continue

                key = tuple(sorted((request_id, other_id)))

                if key in self.results:
                    continue

                result = self.matching.find_match(
                    requests[key[0]], requests[key[1]]
                )

                self.results[key] = result

                if result is not None:
                    heapq.heappush(
                        self.heap, (-result["score"], key[0], key[1])
                    )

        self.pending.clear()

    def best_immediate(self, waiting, immediate_score):
        while self.heap:
            negative_score, id1, id2 = self.heap[0]
            key = (id1, id2)

            if (
                id1 not in waiting
                or id2 not in waiting
                or self.results.get(key) is None
            ):
                heapq.heappop(self.heap)
                continue

            if -negative_score >= immediate_score:
                return key

            break

        return None

    def best_urgent(self, requests, waiting, now, wait_threshold):
        best_key = None
        best_priority = None

        for key, result in self.results.items():
            if result is None:
                continue

            id1, id2 = key

            if id1 not in waiting or id2 not in waiting:
                continue

            deadline = min(
                requests[id1].deadline, requests[id2].deadline
            )
            remaining = deadline - now

            if 0 < remaining <= wait_threshold:
                priority = (-result["score"], deadline, key)

                if best_priority is None or priority < best_priority:
                    best_priority = priority
                    best_key = key

        return best_key

    def get(self, key):
        return self.results.get(key)

    def invalidate(self, waiting):
        self.results.clear()
        self.heap.clear()
        self.pending = set(waiting)

    def compact(self):
        if len(self.heap) > 2 * len(self.results) + 64:
            self.heap = [
                (-result["score"], key[0], key[1])
                for key, result in self.results.items()
                if result is not None
            ]
            heapq.heapify(self.heap)


class Scheduler:
    def __init__(self, condition, process, next_delay):
        self.condition = condition
        self.process = process
        self.next_delay = next_delay
        self.running = False
        self.worker = None

    def _run(self):
        with self.condition:
            while self.running:
                now = self.process()
                delay = self.next_delay(now)
                self.condition.wait(timeout=delay)

    def start(self):
        with self.condition:
            if self.running:
                return

            self.running = True
            self.worker = Thread(target=self._run, daemon=True)
            self.worker.start()

    def stop(self):
        with self.condition:
            self.running = False
            self.condition.notify_all()

        if self.worker is not None:
            self.worker.join()


class RideQueue:
    def __init__(
        self, routing, matching, lock,
        clock=time.monotonic
    ):
        self.routing = routing
        self.clock = clock
        self.condition = Condition(lock)

        self.requests = {}
        self.waiting = set()
        self.deadline_heap = []

        self._match_cache = MatchCache(matching)
        self._scheduler = Scheduler(
            self.condition, self._process_locked, self._next_delay
        )

        self.immediate_score = 100
        self.wait_threshold = 5

    def submit(
        self, rider_id, start, destination,
        max_detour_pct, max_wait_sec
    ):
        with self.condition:
            solo = self.routing.shortest_path(start, destination, "time")

            if solo is None:
                raise ValueError("No route found")

            if solo["timeSec"] <= 0:
                raise ValueError("Solo travel time must be positive")

            request_id = str(uuid.uuid4())
            created_at = self.clock()

            ride = RideRequest(
                request_id, rider_id, start, destination,
                max_detour_pct, max_wait_sec, created_at
            )

            self.requests[request_id] = ride
            self.waiting.add(request_id)
            self._match_cache.add(request_id)

            heapq.heappush(self.deadline_heap, (ride.deadline, request_id))
            self.condition.notify_all()

            return request_id

    def get_status(self, request_id):
        with self.condition:
            self._expire_requests(self.clock())

            if request_id not in self.requests:
                return None

            ride = self.requests[request_id]

            return {
                "requestId": ride.request_id,
                "riderId": ride.rider_id,
                "status": ride.status.value,
                "matchId": ride.match_id,
                "matchResult": ride.match_result
            }

    def _remove_waiting(self, request_id):
        self.waiting.discard(request_id)
        self._match_cache.remove(request_id, self.waiting)

    def _expire_requests(self, now):
        while self.deadline_heap:
            deadline, request_id = self.deadline_heap[0]

            if deadline > now:
                break

            heapq.heappop(self.deadline_heap)

            if request_id not in self.waiting:
                continue

            self.requests[request_id].status = RideStatus.EXPIRED
            self._remove_waiting(request_id)

    def _select_match(self, now):
        key = self._match_cache.best_immediate(
            self.waiting, self.immediate_score
        )

        if key is not None:
            return key

        return self._match_cache.best_urgent(
            self.requests, self.waiting, now, self.wait_threshold
        )

    def register_match(self, key):
        id1, id2 = key

        if id1 not in self.waiting or id2 not in self.waiting:
            return False

        ride1 = self.requests[id1]
        ride2 = self.requests[id2]
        now = self.clock()

        if now >= min(ride1.deadline, ride2.deadline):
            self._expire_requests(now)
            return False

        result = self._match_cache.get(key)

        if result is None:
            return False

        match_id = str(uuid.uuid4())

        for ride in (ride1, ride2):
            ride.status = RideStatus.MATCHED
            ride.match_id = match_id
            ride.match_result = result
            self._remove_waiting(ride.request_id)

        return True

    def invalidate_traffic_locked(self):
        self._match_cache.invalidate(self.waiting)
        self.condition.notify_all()

    def _compact_heaps(self):
        self._match_cache.compact()

        if len(self.deadline_heap) > 2 * len(self.waiting) + 64:
            self.deadline_heap = [
                (self.requests[rid].deadline, rid)
                for rid in self.waiting
            ]
            heapq.heapify(self.deadline_heap)

    def _process_locked(self):
        self._expire_requests(self.clock())
        self._match_cache.calculate(self.requests, self.waiting)

        while True:
            now = self.clock()
            self._expire_requests(now)
            key = self._select_match(now)

            if key is None:
                self._compact_heaps()
                return now

            self.register_match(key)

    def process(self):
        with self.condition:
            self._process_locked()

    def _next_delay(self, now):
        while self.deadline_heap:
            deadline, request_id = self.deadline_heap[0]

            if request_id in self.waiting:
                break

            heapq.heappop(self.deadline_heap)

        if not self.waiting:
            return None

        next_time = self.deadline_heap[0][0]

        for request_id in self.waiting:
            ride = self.requests[request_id]
            decision_time = ride.deadline - self.wait_threshold

            if now < decision_time < next_time:
                next_time = decision_time

        return max(0, next_time - self.clock())

    def start_worker(self):
        self._scheduler.start()

    def stop_worker(self):
        self._scheduler.stop()
