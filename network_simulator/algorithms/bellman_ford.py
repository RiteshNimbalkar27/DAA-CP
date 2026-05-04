"""
algorithms/bellman_ford.py
==========================
Bellman-Ford single-source shortest-path algorithm.

Complexity
----------
Time  : O(V × E)
Space : O(V)

Advantages over Dijkstra
------------------------
- Handles negative-weight edges correctly
- Detects negative-weight cycles
"""
from __future__ import annotations

import math
import time
from typing import Dict, List, Optional

from .base import RouteResult, RoutingAlgorithm

INF = math.inf


class BellmanFord(RoutingAlgorithm):

    @property
    def name(self) -> str:
        return "Bellman-Ford"

    def complexity(self) -> Dict[str, str]:
        return {
            "time": "O(V × E)",
            "space": "O(V)",
            "paradigm": "Dynamic Programming / Edge Relaxation",
            "negative_edges": "Yes",
            "negative_cycle_detection": "Yes",
        }

    def compute(
        self,
        graph,
        source: int,
        destination: Optional[int] = None,
    ) -> RouteResult:
        t0 = time.perf_counter()

        nodes = graph.get_nodes()
        V = len(nodes)
        edges = graph.to_edge_list()

        dist: Dict[int, float] = {n: INF for n in nodes}
        pred: Dict[int, Optional[int]] = {n: None for n in nodes}
        dist[source] = 0.0

        steps: list = []

        # V-1 relaxation passes
        for iteration in range(V - 1):
            updated = False
            for u, v, w in edges:
                if dist[u] < INF and dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
                    pred[v] = u
                    updated = True
                    steps.append({
                        "action": "relax",
                        "iteration": iteration,
                        "edge": (u, v, w),
                        "new_dist": dist[v],
                    })
            if not updated:
                steps.append({"action": "early_stop", "iteration": iteration})
                break   # Converged early

        # V-th pass: check for negative cycles
        negative_cycle = False
        for u, v, w in edges:
            if dist[u] < INF and dist[u] + w < dist[v]:
                negative_cycle = True
                steps.append({
                    "action": "negative_cycle_detected",
                    "edge": (u, v, w),
                })
                break

        runtime_ms = (time.perf_counter() - t0) * 1000
        result = RouteResult(
            algorithm=self.name,
            source=source,
            destination=destination,
            steps=steps,
            runtime_ms=runtime_ms,
            negative_cycle=negative_cycle,
        )

        if negative_cycle:
            return result  # paths undefined with negative cycle

        if destination is not None:
            result.cost = dist.get(destination, INF)
            result.path = result.reconstruct_path(pred, source, destination)
        else:
            result.dist_matrix = {source: dist}
            result.next_hop = {source: pred}
            result.cost = 0.0

        return result
