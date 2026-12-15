import argparse
from map_loader import load_map
from database import save_map


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "file_path",
        nargs="?",
        default="data/sample-map.json"
    )

    args = parser.parse_args()

    nodes, edges = load_map(args.file_path)

    save_map(nodes, edges)

    print("Map imported successfully")
    print("Nodes:", len(nodes))
    print("Edges:", len(edges))