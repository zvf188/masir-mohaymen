class Matching:
    def __init__(self, routing):
        self.routing = routing

    def _get_route(self, start, destination, route_cache):
        key = (start, destination)

        if key not in route_cache:
            route_cache[key] = self.routing.shortest_path(
                start, destination, "time"
            )

        return route_cache[key]

    def _calculate_solo_times(self, rider1, rider2, route_cache):
        solo1 = self._get_route(
            rider1.start, rider1.destination, route_cache
        )
        solo2 = self._get_route(
            rider2.start, rider2.destination, route_cache
        )

        if solo1 is None or solo2 is None:
            return None

        if solo1["timeSec"] <= 0 or solo2["timeSec"] <= 0:
            return None

        return solo1["timeSec"], solo2["timeSec"]

    def _evaluate_order(self, order, stops, route_cache):
        total_time = 0
        arrival_times = {order[0]: 0}
        full_path = [stops[order[0]]]

        for i in range(3):
            route = self._get_route(
                stops[order[i]], stops[order[i + 1]], route_cache
            )

            if route is None:
                return None

            if i == 1 and len(route["path"]) < 2:
                return None

            total_time += route["timeSec"]
            arrival_times[order[i + 1]] = total_time
            full_path.extend(route["path"][1:])

        return total_time, arrival_times, full_path

    def _validate_detour(self, rider, solo_time, shared_time):
        max_time = solo_time * (1 + rider.max_detour_pct / 100)
        return shared_time <= max_time

    def _calculate_score(self, saving, extra_time1, extra_time2):
        return saving - extra_time1 - extra_time2

    def _rider_result(self, rider, solo_time, shared_time):
        extra_time = shared_time - solo_time

        return {
            "riderId": rider.rider_id,
            "soloTimeSec": solo_time,
            "sharedTimeSec": shared_time,
            "extraTimeSec": extra_time,
            "detourPct": extra_time / solo_time * 100
        }

    def find_match(self, rider1, rider2):
        if rider1.rider_id == rider2.rider_id:
            return None

        route_cache = {}
        solo_times = self._calculate_solo_times(
            rider1, rider2, route_cache
        )

        if solo_times is None:
            return None

        solo_time1, solo_time2 = solo_times

        stops = {
            "P1": rider1.start,
            "P2": rider2.start,
            "D1": rider1.destination,
            "D2": rider2.destination
        }

        orders = [
            ["P1", "P2", "D1", "D2"],
            ["P1", "P2", "D2", "D1"],
            ["P2", "P1", "D1", "D2"],
            ["P2", "P1", "D2", "D1"]
        ]

        best_match = None

        for order in orders:
            evaluated = self._evaluate_order(order, stops, route_cache)

            if evaluated is None:
                continue

            total_time, arrival_times, full_path = evaluated
            shared_time1 = arrival_times["D1"] - arrival_times["P1"]
            shared_time2 = arrival_times["D2"] - arrival_times["P2"]

            if not self._validate_detour(rider1, solo_time1, shared_time1):
                continue

            if not self._validate_detour(rider2, solo_time2, shared_time2):
                continue

            saving = solo_time1 + solo_time2 - total_time

            if saving <= 0:
                continue

            result1 = self._rider_result(rider1, solo_time1, shared_time1)
            result2 = self._rider_result(rider2, solo_time2, shared_time2)
            score = self._calculate_score(
                saving, result1["extraTimeSec"], result2["extraTimeSec"]
            )

            result = {
                "stops": [
                    {"action": stop, "node": stops[stop]}
                    for stop in order
                ],
                "path": full_path,
                "totalTimeSec": total_time,
                "savingSec": saving,
                "score": score,
                "riders": [result1, result2]
            }

            if best_match is None or score > best_match["score"]:
                best_match = result

        return best_match


if __name__ == "__main__":
    import json
    from database import load_saved_map
    from routing import Routing
    from models import Ride

    nodes, edges = load_saved_map()

    routing = Routing(nodes, edges)
    matching = Matching(routing)

    rider1 = Ride("maryam", "A", "D", 25)
    rider2 = Ride("navid", "E", "D", 25)

    result = matching.find_match(rider1, rider2)

    print(json.dumps(result, indent=4))
