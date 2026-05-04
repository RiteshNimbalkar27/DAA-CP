"""
core/network.py
===============
Network state manager.  Wraps the Graph and maintains dynamic link state
(active / failed links, congestion weights, etc.).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple

from .graph import Graph, INF


class Network:
    """
    Manages the live state of the network topology.

    Attributes
    ----------
    graph : Graph
        The underlying static graph topology.
    failed_links : set[tuple[int,int]]
        Set of (u, v) edges currently marked as failed.
    """

    def __init__(self, graph: Optional[Graph] = None) -> None:
        self.graph: Graph = graph or Graph(directed=True)
        self.failed_links: Set[Tuple[int, int]] = set()
        self._congestion: Dict[Tuple[int, int], float] = {}  # extra latency per edge

    # ------------------------------------------------------------------
    # Link-state management
    # ------------------------------------------------------------------

    def fail_link(self, u: int, v: int) -> None:
        """Mark edge (u, v) as failed; packets will avoid it."""
        self.failed_links.add((u, v))
        if not self.graph.directed:
            self.failed_links.add((v, u))

    def restore_link(self, u: int, v: int) -> None:
        """Restore a previously failed edge."""
        self.failed_links.discard((u, v))
        if not self.graph.directed:
            self.failed_links.discard((v, u))

    def set_congestion(self, u: int, v: int, extra_weight: float) -> None:
        """Add extra congestion weight to edge (u, v)."""
        self._congestion[(u, v)] = extra_weight

    def clear_congestion(self, u: int, v: int) -> None:
        self._congestion.pop((u, v), None)

    # ------------------------------------------------------------------
    # Live adjacency view
    # ------------------------------------------------------------------

    def live_neighbors(self, node: int) -> List[Tuple[int, float]]:
        """
        Return neighbors of `node` excluding failed links.
        Applies congestion overhead to edge weights.
        """
        result = []
        for nb, w in self.graph.get_neighbors(node):
            if (node, nb) in self.failed_links:
                continue
            effective_w = w + self._congestion.get((node, nb), 0.0)
            result.append((nb, effective_w))
        return result

    def live_edge_list(self) -> List[Tuple[int, int, float]]:
        """Return all active (non-failed) edges as (u, v, weight)."""
        edges = []
        for u, v, w in self.graph.to_edge_list():
            if (u, v) not in self.failed_links:
                effective_w = w + self._congestion.get((u, v), 0.0)
                edges.append((u, v, effective_w))
        return edges

    def live_graph(self) -> Graph:
        """Return a new Graph snapshot excluding failed links."""
        g = Graph(directed=self.graph.directed)
        for node in self.graph.get_nodes():
            coord = self.graph.get_coord(node)
            g.add_node(node, coord)
        for u, v, w in self.live_edge_list():
            g._adj[u].append((v, w))
            g._nodes.add(u)
            g._nodes.add(v)
        g._coords.update(self.graph._coords)
        return g

    def __repr__(self) -> str:
        return (
            f"Network({self.graph}, "
            f"failed_links={len(self.failed_links)}, "
            f"congested_edges={len(self._congestion)})"
        )
