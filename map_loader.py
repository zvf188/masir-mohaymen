
import json
import math
from models import Node, Edge


def load_map(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    nodes = []
    edges = []

    for item in data["nodes"]:
        node = Node(item["id"], item["x"], item["y"])
        nodes.append(node)

    for item in data["edges"]:
        edge = Edge(
            item["from"],
            item["to"],
            item["distanceM"],
            item["baseTimeSec"],
            item["trafficFactor"]
        )
        edges.append(edge)

    validate_map(nodes, edges)

    return nodes, edges


def is_number(value):
    return (
        type(value) in (int, float)
        and math.isfinite(value)
    )


def validate_map(nodes, edges):
    node_ids = set()
    edge_ids = set()

    for node in nodes:
        if not isinstance(node.id, str) or not node.id:
            raise ValueError("Invalid node ID")

        if node.id in node_ids:
            raise ValueError(f"Duplicate node: {node.id}")

        if not is_number(node.x) or not is_number(node.y):
            raise ValueError(f"Invalid coordinates: {node.id}")

        node_ids.add(node.id)

    for edge in edges:
        edge_id = (edge.from_node, edge.to_node)

        if edge.from_node not in node_ids:
            raise ValueError(f"Unknown node: {edge.from_node}")

        if edge.to_node not in node_ids:
            raise ValueError(f"Unknown node: {edge.to_node}")

        if edge_id in edge_ids:
            raise ValueError(f"Duplicate edge: {edge_id}")

        if not is_number(edge.distance_m) or edge.distance_m <= 0:
            raise ValueError(f"Invalid distance: {edge_id}")

        if not is_number(edge.base_time_sec) or edge.base_time_sec <= 0:
            raise ValueError(f"Invalid base time: {edge_id}")

        if not is_number(edge.traffic_factor) or edge.traffic_factor < 1:
            raise ValueError(f"Invalid traffic factor: {edge_id}")

        edge_ids.add(edge_id)


if __name__ == "__main__":
    nodes, edges = load_map("data/sample-map.json")
    print("Map is valid")
    print("Nodes:", len(nodes))
    print("Edges:", len(edges))
