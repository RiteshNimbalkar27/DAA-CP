"""
algorithms/dijkstra.py
======================
Dijkstra's single-source shortest-path algorithm using a binary min-heap.

Complexity
----------
Time  : O((V + E) log V)
Space : O(V)

Limitation: Fails on negative-weight edges (raises ValueError).
"""
from __future__ import annotations

import heapq
import math
import time
from typing import Dict, List, Optional

from .base import RouteResult, RoutingAlgorithm

INF = math.inf


class Dijkstra(RoutingAlgorithm):

    @property
    def name(self) -> str:
        return "Dijkstra"

    def complexity(self) -> Dict[str, str]:
        return {
            "time": "O((V + E) log V)",
            "space": "O(V)",
            "paradigm": "Greedy",
            "negative_edges": "No",
        }

    def compute(
        self,
        graph,
        source: int,
        destination: Optional[int] = None,
    ) -> RouteResult:
        """
        Run Dijkstra from `source`.

        If `destination` is given, stops early when destination is settled.
        Returns distances to all reachable nodes if destination is None.
        """
        t0 = time.perf_counter()

        # Detect negative edges early
        if graph.has_negative_edges():
            raise ValueError(
                "Dijkstra does not support negative-weight edges. "
                "Use Bellman-Ford instead."
            )

        nodes = graph.get_nodes()
        dist: Dict[int, float] = {n: INF for n in nodes}
        pred: Dict[int, Optional[int]] = {n: None for n in nodes}
        dist[source] = 0.0

        # Min-heap: (distance, node)
        heap: List[tuple] = [(0.0, source)]
        visited: set[int] = set()
        steps: list = []

        while heap:
            d, u = heapq.heappop(heap)
            if u in visited:
                continue
            visited.add(u)

            # Record step for visualization
            steps.append({
                "action": "settle",
                "node": u,
                "dist": d,
                "visited": list(visited),
            })

            if destination is not None and u == destination:
                break

            for v, w in graph.get_neighbors(u):
                if v in visited:
                    continue
                alt = dist[u] + w
                if alt < dist[v]:
                    dist[v] = alt
                    pred[v] = u
                    heapq.heappush(heap, (alt, v))
                    steps.append({
                        "action": "relax",
                        "edge": (u, v),
                        "new_dist": alt,
                    })

        runtime_ms = (time.perf_counter() - t0) * 1000
        result = RouteResult(
            algorithm=self.name,
            source=source,
            destination=destination,
            steps=steps,
            runtime_ms=runtime_ms,
        )

        if destination is not None:
            result.cost = dist.get(destination, INF)
            result.path = result.reconstruct_path(pred, source, destination)
        else:
            # All distances from source
            result.dist_matrix = {source: dist}
            result.next_hop = {source: pred}
            result.cost = 0.0  # no single destination

        return result
