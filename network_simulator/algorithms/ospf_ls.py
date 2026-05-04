"""
algorithms/ospf_ls.py
=====================
OSPF-inspired Link-State routing algorithm.

Model
-----
Each router floods its Link-State Advertisement (LSA) to all other routers,
building a complete topology map.  Each router then independently runs
Dijkstra on this full topology to compute its routing table.

This mirrors RFC 2328 (OSPFv2) at the conceptual level.

Complexity
----------
LSA Flooding : O(V + E)  per node → O(V(V+E)) total
Per-node SPF : O((V+E) log V)
Total        : O(V(V+E) log V)
Space        : O(V²)
"""
from __future__ import annotations

import time
from typing import Dict, List, Optional

from .base import RouteResult, RoutingAlgorithm
from .dijkstra import Dijkstra

_dijkstra = Dijkstra()


class OSPFLinkState(RoutingAlgorithm):

    @property
    def name(self) -> str:
        return "OSPF Link-State"

    def complexity(self) -> Dict[str, str]:
        return {
            "time": "O(V × (V+E) log V)  [per-router SPF × V routers]",
            "space": "O(V²)  [full topology at every router]",
            "paradigm": "Distributed Link-State / Dijkstra per-router",
            "negative_edges": "No",
            "protocol": "RFC 2328 conceptual model",
        }

    def compute(
        self,
        graph,
        source: int,
        destination: Optional[int] = None,
    ) -> RouteResult:
        """
        Compute OSPF routing tables for all routers.

        Returns RouteResult with:
          - dist_matrix  : {router → {dest → shortest_cost}}
          - next_hop     : {router → {dest → next_hop_node}}
          - path / cost  : extracted for (source, destination) pair
        """
        t0 = time.perf_counter()
        nodes = graph.get_nodes()

        dist_matrix: Dict[int, Dict[int, float]] = {}
        next_hop_map: Dict[int, Dict[int, Optional[int]]] = {}
        steps: list = []

        # Each router runs Dijkstra on the full (flooded) topology
        for router in nodes:
            result = _dijkstra.compute(graph, source=router, destination=None)
            dist_matrix[router] = result.dist_matrix[router]
            next_hop_map[router] = result.next_hop[router]
            steps.append({
                "action": "router_spf",
                "router": router,
                "dist": result.dist_matrix[router],
            })

        runtime_ms = (time.perf_counter() - t0) * 1000

        route_result = RouteResult(
            algorithm=self.name,
            source=source,
            destination=destination,
            dist_matrix=dist_matrix,
            next_hop=next_hop_map,
            steps=steps,
            runtime_ms=runtime_ms,
        )

        if destination is not None:
            import math
            route_result.cost = dist_matrix[source].get(destination, math.inf)
            route_result.path = route_result.reconstruct_path(
                next_hop_map[source], source, destination
            )

        return route_result
