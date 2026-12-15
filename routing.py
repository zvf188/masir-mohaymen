
import heapq


class Routing:
    def __init__(self, nodes, edges):
        self.graph = {}

        for node in nodes:
            self.graph[node.id] = []

        for edge in edges:
            self.graph[edge.from_node].append(edge)

    def shortest_path(self, start, destination, optimize="distance"):
        costs = {}
        distances = {}
        times = {}
        previous = {}
        visited = set()
        heap = []

        for node in self.graph:
            costs[node] = float("inf")
            distances[node] = float("inf")
            times[node] = float("inf")
            previous[node] = None

        costs[start] = 0
        distances[start] = 0
        times[start] = 0

        heapq.heappush(heap, (0, start))

        while heap:
            cost, current = heapq.heappop(heap)

            if current in visited:
                continue

            visited.add(current)

            if current == destination:
                break

            for edge in self.graph[current]:
                neighbor = edge.to_node

                new_distance = distances[current] + edge.distance_m
                new_time = times[current] + edge.get_time()

                if optimize == "distance":
                    new_cost = new_distance
                else:
                    new_cost = new_time

                if new_cost < costs[neighbor]:
                    costs[neighbor] = new_cost
                    distances[neighbor] = new_distance
                    times[neighbor] = new_time
                    previous[neighbor] = current

                    heapq.heappush(heap, (new_cost, neighbor))

        if costs[destination] == float("inf"):
            return None

        path = []
        current = destination

        while current is not None:
            path.append(current)
            current = previous[current]

        path.reverse()

        return {
            "from": start,
            "to": destination,
            "path": path,
            "distanceM": distances[destination],
            "timeSec": times[destination]
        }
