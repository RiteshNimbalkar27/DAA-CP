"""
core/graph.py
=============
Graph data structure for the Network Packet Routing Simulator.

Supports three internal representations:
  - Adjacency List  : dict[int, list[tuple[int, float]]]   (Dijkstra, A*, BF)
  - Adjacency Matrix: list[list[float]]  (Floyd-Warshall)
  - Edge List       : list[tuple[int, int, float]]          (Bellman-Ford)

Supports directed and undirected, weighted graphs.
Node IDs are integers (0-indexed or arbitrary).
"""
from __future__ import annotations

import math
from collections import defaultdict, deque
from typing import Dict, Iterable, Iterator, List, Optional, Tuple

INF = math.inf


class Graph:
    """Weighted graph with multiple representation views."""

    def __init__(self, directed: bool = True) -> None:
        self.directed: bool = directed
        # Primary internal store: adjacency list
        self._adj: Dict[int, List[Tuple[int, float]]] = defaultdict(list)
        self._nodes: set[int] = set()
        self._coords: Dict[int, Tuple[float, float]] = {}  # for A* heuristic

    # ------------------------------------------------------------------
    # Node / Edge operations
    # ------------------------------------------------------------------

    def add_node(self, node: int, coord: Optional[Tuple[float, float]] = None) -> None:
        """Add a node, optionally with (x, y) coordinates for A* heuristic."""
        self._nodes.add(node)
        if node not in self._adj:
            self._adj[node] = []
        if coord is not None:
            self._coords[node] = coord

    def add_edge(self, u: int, v: int, weight: float = 1.0) -> None:
        """Add a weighted edge u → v (and v → u if undirected)."""
        self.add_node(u)
        self.add_node(v)
        self._adj[u].append((v, weight))
        if not self.directed:
            self._adj[v].append((u, weight))

    def remove_edge(self, u: int, v: int) -> bool:
        """Remove edge u → v. Returns True if it existed."""
        before = len(self._adj[u])
        self._adj[u] = [(nb, w) for nb, w in self._adj[u] if nb != v]
        removed = len(self._adj[u]) < before
        if not self.directed:
            self._adj[v] = [(nb, w) for nb, w in self._adj[v] if nb != u]
        return removed

    def get_neighbors(self, node: int) -> List[Tuple[int, float]]:
        """Return list of (neighbor, weight) for a given node."""
        return self._adj.get(node, [])

    def get_nodes(self) -> List[int]:
        return sorted(self._nodes)

    def num_nodes(self) -> int:
        return len(self._nodes)

    def num_edges(self) -> int:
        total = sum(len(nbrs) for nbrs in self._adj.values())
        return total if self.directed else total // 2

    def get_coord(self, node: int) -> Optional[Tuple[float, float]]:
        return self._coords.get(node)

    def set_coord(self, node: int, coord: Tuple[float, float]) -> None:
        self._coords[node] = coord

    # ------------------------------------------------------------------
    # Graph properties
    # ------------------------------------------------------------------

    def has_negative_edges(self) -> bool:
        """True if any edge has negative weight."""
        return any(w < 0 for nbrs in self._adj.values() for _, w in nbrs)

    def is_connected(self) -> bool:
        """BFS reachability check from the smallest node."""
        if not self._nodes:
            return True
        start = min(self._nodes)
        visited: set[int] = set()
        queue = deque([start])
        while queue:
            node = queue.popleft()
            if node in visited:
                continue
            visited.add(node)
            for nb, _ in self._adj.get(node, []):
                if nb not in visited:
                    queue.append(nb)
        return visited == self._nodes

    def density(self) -> float:
        """Edge density = E / (V*(V-1)) for directed, E / (V*(V-1)/2) for undirected."""
        v = self.num_nodes()
        if v < 2:
            return 0.0
        max_edges = v * (v - 1) if self.directed else v * (v - 1) // 2
        return self.num_edges() / max_edges

    # ------------------------------------------------------------------
    # Representation conversions
    # ------------------------------------------------------------------

    def to_adj_list(self) -> Dict[int, List[Tuple[int, float]]]:
        """Return a plain dict copy of the adjacency list."""
        return {n: list(nbrs) for n, nbrs in self._adj.items()}

    def to_edge_list(self) -> List[Tuple[int, int, float]]:
        """Return list of (u, v, weight) edges."""
        edges = []
        for u, nbrs in self._adj.items():
            for v, w in nbrs:
                edges.append((u, v, w))
        return edges

    def to_matrix(self) -> Tuple[List[int], List[List[float]]]:
        """
        Return (node_order, matrix) where matrix[i][j] = weight of edge
        from node_order[i] to node_order[j], or INF if no edge, 0 on diagonal.
        """
        nodes = self.get_nodes()
        idx = {n: i for i, n in enumerate(nodes)}
        n = len(nodes)
        mat = [[INF] * n for _ in range(n)]
        for i in range(n):
            mat[i][i] = 0.0
        for u, nbrs in self._adj.items():
            for v, w in nbrs:
                mat[idx[u]][idx[v]] = w
        return nodes, mat

    def to_networkx(self):
        """Convert to a NetworkX DiGraph / Graph for ground-truth validation."""
        try:
            import networkx as nx
        except ImportError:
            raise ImportError("NetworkX is required for ground-truth validation.")
        G = nx.DiGraph() if self.directed else nx.Graph()
        G.add_nodes_from(self._nodes)
        for u, v, w in self.to_edge_list():
            G.add_edge(u, v, weight=w)
        return G

    # ------------------------------------------------------------------
    # Dunder helpers
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        kind = "Directed" if self.directed else "Undirected"
        return f"Graph({kind}, V={self.num_nodes()}, E={self.num_edges()})"

    def __contains__(self, node: int) -> bool:
        return node in self._nodes

    def copy(self) -> "Graph":
        """Return a deep copy of this graph."""
        g = Graph(directed=self.directed)
        for u, nbrs in self._adj.items():
            g.add_node(u, self._coords.get(u))
            for v, w in nbrs:
                g._adj[u].append((v, w))
                g._nodes.add(v)
        g._coords.update(self._coords)
        return g
