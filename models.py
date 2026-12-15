from enum import Enum


class Node:
    def __init__(self, id, x, y):
        self.id = id
        self.x = x
        self.y = y


class Edge:
    def __init__(self, from_node, to_node, distance_m, base_time_sec, traffic_factor):
        self.from_node = from_node
        self.to_node = to_node
        self.distance_m = distance_m
        self.base_time_sec = base_time_sec
        self.traffic_factor = traffic_factor

    def get_time(self):
        return self.base_time_sec * self.traffic_factor


class Ride:
    def __init__(self, rider_id, start, destination, max_detour_pct=25):
        self.rider_id = rider_id
        self.start = start
        self.destination = destination
        self.max_detour_pct = max_detour_pct


class RideStatus(str, Enum):
    WAITING = "WAITING"
    MATCHED = "MATCHED"
    EXPIRED = "EXPIRED"


class RideRequest(Ride):
    def __init__(
        self, request_id, rider_id, start, destination,
        max_detour_pct, max_wait_sec, created_at
    ):
        super().__init__(
            rider_id, start, destination, max_detour_pct
        )

        self.request_id = request_id
        self.max_wait_sec = max_wait_sec
        self.created_at = created_at
        self.deadline = created_at + max_wait_sec

        self.status = RideStatus.WAITING
        self.match_id = None
        self.match_result = None