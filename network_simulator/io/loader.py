"""
io/loader.py
============
File parsers for network topology input.

Supported formats
-----------------
- JSON          : {"directed": bool, "nodes": [...], "edges": [[u,v,w], ...]}
- CSV edge-list : u,v,weight per row
- GraphML       : via NetworkX
- Adjacency matrix (JSON) : {"matrix": [[...]]}
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..core.graph import Graph, INF


def load_json(path: str) -> Graph:
    """
    Load graph from JSON file.

    Expected schema::

        {
          "directed": true,
          "nodes": [
            {"id": 0, "coord": [x, y]},  ← coord optional
            ...
          ],
          "edges": [
            [0, 1, 2.5],
            ...
          ]
        }
    """
    with open(path) as f:
        data = json.load(f)

    directed = data.get("directed", True)
    g = Graph(directed=directed)

    for node_info in data.get("nodes", []):
        nid = node_info if isinstance(node_info, int) else node_info["id"]
        coord = None
        if isinstance(node_info, dict) and "coord" in node_info:
            coord = tuple(node_info["coord"])
        g.add_node(nid, coord)

    for edge in data.get("edges", []):
        u, v, w = edge[0], edge[1], float(edge[2])
        g.add_edge(u, v, w)

    return g


def load_csv(path: str, directed: bool = True, has_header: bool = False) -> Graph:
    """
    Load from CSV edge-list.

    Expected format (no header by default)::

        u,v,weight
        0,1,2.5
        1,2,1.0
    """
    g = Graph(directed=directed)
    with open(path, newline="") as f:
        reader = csv.reader(f)
        if has_header:
            next(reader, None)
        for row in reader:
            if not row or row[0].startswith("#"):
                continue
            u, v, w = int(row[0]), int(row[1]), float(row[2])
            g.add_edge(u, v, w)
    return g


def load_graphml(path: str) -> Graph:
    """Load from GraphML via NetworkX."""
    try:
        import networkx as nx
    except ImportError:
        raise ImportError("NetworkX required to load GraphML files.")
    nxg = nx.read_graphml(path)
    directed = nxg.is_directed()
    g = Graph(directed=directed)
    for node in nxg.nodes():
        g.add_node(int(node))
    for u, v, data in nxg.edges(data=True):
        w = float(data.get("weight", 1.0))
        g.add_edge(int(u), int(v), w)
    return g


def load_adjacency_matrix_json(path: str, directed: bool = True) -> Graph:
    """
    Load from JSON adjacency matrix.

    Schema::

        {"directed": true, "matrix": [[0, 2.5, 0], [0, 0, 1.0], [0, 0, 0]]}

    0 or null means no edge (except diagonal).
    """
    with open(path) as f:
        data = json.load(f)
    mat = data["matrix"]
    directed = data.get("directed", directed)
    g = Graph(directed=directed)
    n = len(mat)
    for i in range(n):
        g.add_node(i)
        for j in range(n):
            if i == j:
                continue
            val = mat[i][j]
            if val and val not in (0, None):
                g.add_edge(i, j, float(val))
    return g


def save_json(graph: Graph, path: str) -> None:
    """Serialize graph to JSON."""
    nodes_data = []
    for n in graph.get_nodes():
        entry: dict = {"id": n}
        coord = graph.get_coord(n)
        if coord:
            entry["coord"] = list(coord)
        nodes_data.append(entry)

    data = {
        "directed": graph.directed,
        "nodes": nodes_data,
        "edges": [[u, v, w] for u, v, w in graph.to_edge_list()],
    }
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
