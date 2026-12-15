
import math
import heapq


class SpatialGrid:
    def __init__(self, nodes):
        if not nodes:
            raise ValueError("Map has no nodes")

        self.nodes = nodes

        self.min_x = min(node.x for node in nodes)
        self.max_x = max(node.x for node in nodes)
        self.min_y = min(node.y for node in nodes)
        self.max_y = max(node.y for node in nodes)

        self.size = max(1, math.ceil(math.sqrt(len(nodes) / 2)))

        width = self.max_x - self.min_x
        height = self.max_y - self.min_y

        self.cell_size = max(width, height) / self.size

        if self.cell_size == 0:
            self.cell_size = 1

        self.grid = []

        for i in range(self.size):
            row = []

            for j in range(self.size):
                row.append([])

            self.grid.append(row)

        for node in nodes:
            row, col = self.get_cell(node.x, node.y)
            self.grid[row][col].append(node)

    def get_cell(self, x, y):
        col = int((x - self.min_x) // self.cell_size)
        row = int((y - self.min_y) // self.cell_size)

        row = max(0, min(row, self.size - 1))
        col = max(0, min(col, self.size - 1))

        return row, col

    def distance_to_cell(self, x, y, row, col):
        left = self.min_x + col * self.cell_size
        right = left + self.cell_size

        bottom = self.min_y + row * self.cell_size
        top = bottom + self.cell_size

        dx = max(left - x, 0, x - right)
        dy = max(bottom - y, 0, y - top)

        return dx ** 2 + dy ** 2

    def find_nearest(self, x, y):
        row, col = self.get_cell(x, y)

        visited = set()
        heap = []

        distance = self.distance_to_cell(x, y, row, col)

        heapq.heappush(heap, (distance, row, col))
        visited.add((row, col))

        best_node = None
        best_distance = float("inf")

        while heap:
            distance, row, col = heapq.heappop(heap)

            if distance > best_distance:
                break

            for node in self.grid[row][col]:
                node_distance = (
                    (node.x - x) ** 2 +
                    (node.y - y) ** 2
                )

                if (
                    best_node is None
                    or node_distance < best_distance
                    or (
                        node_distance == best_distance
                        and node.id < best_node.id
                    )
                ):
                    best_distance = node_distance
                    best_node = node

            for i in range(-1, 2):
                for j in range(-1, 2):
                    new_row = row + i
                    new_col = col + j

                    if not (0 <= new_row < self.size):
                        continue

                    if not (0 <= new_col < self.size):
                        continue

                    if (new_row, new_col) in visited:
                        continue

                    visited.add((new_row, new_col))

                    new_distance = self.distance_to_cell(
                        x, y, new_row, new_col
                    )

                    heapq.heappush(
                        heap,
                        (new_distance, new_row, new_col)
                    )

        return best_node


if __name__ == "__main__":
    from database import load_saved_map

    nodes, edges = load_saved_map()

    grid = SpatialGrid(nodes)

    print(grid.find_nearest(8, 3).id)
    print(grid.find_nearest(297, 4).id)
    print(grid.find_nearest(70, 40).id)
    print(grid.find_nearest(50, 0).id)
