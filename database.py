
import sqlite3
from pathlib import Path
from contextlib import closing
from models import Node, Edge


DB_PATH = Path(__file__).resolve().parent / "data" / "map.db"


def create_tables(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS nodes (
            id TEXT PRIMARY KEY,
            x REAL NOT NULL,
            y REAL NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS edges (
            from_node TEXT NOT NULL,
            to_node TEXT NOT NULL,
            distance_m REAL NOT NULL CHECK (distance_m > 0),
            base_time_sec REAL NOT NULL CHECK (base_time_sec > 0),
            traffic_factor REAL NOT NULL CHECK (traffic_factor >= 1),

            PRIMARY KEY (from_node, to_node),

            FOREIGN KEY (from_node) REFERENCES nodes(id),
            FOREIGN KEY (to_node) REFERENCES nodes(id)
        )
    """)


def save_map(nodes, edges):
    DB_PATH.parent.mkdir(exist_ok=True)

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            create_tables(connection)

            connection.execute("DELETE FROM edges")
            connection.execute("DELETE FROM nodes")

            for node in nodes:
                connection.execute("""
                    INSERT INTO nodes (id, x, y)
                    VALUES (?, ?, ?)
                """, (node.id, node.x, node.y))

            for edge in edges:
                connection.execute("""
                    INSERT INTO edges (
                        from_node,
                        to_node,
                        distance_m,
                        base_time_sec,
                        traffic_factor
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    edge.from_node,
                    edge.to_node,
                    edge.distance_m,
                    edge.base_time_sec,
                    edge.traffic_factor
                ))


def load_saved_map():
    if not DB_PATH.exists():
        raise ValueError("Map database does not exist")

    with closing(sqlite3.connect(DB_PATH)) as connection:
        node_rows = connection.execute("""
            SELECT id, x, y FROM nodes
        """).fetchall()

        edge_rows = connection.execute("""
            SELECT from_node, to_node, distance_m,
                   base_time_sec, traffic_factor
            FROM edges
        """).fetchall()

    nodes = []
    edges = []

    for row in node_rows:
        nodes.append(Node(row[0], row[1], row[2]))

    for row in edge_rows:
        edges.append(Edge(
            row[0], row[1], row[2], row[3], row[4]
        ))

    return nodes, edges


def update_traffic(from_node, to_node, traffic_factor):
    with closing(sqlite3.connect(DB_PATH)) as connection:
        with connection:
            cursor = connection.execute("""
                UPDATE edges
                SET traffic_factor = ?
                WHERE from_node = ? AND to_node = ?
            """, (traffic_factor, from_node, to_node))

            if cursor.rowcount == 0:
                raise ValueError("Edge not found")
