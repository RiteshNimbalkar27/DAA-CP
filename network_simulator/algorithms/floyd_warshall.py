"""
algorithms/floyd_warshall.py
============================
Floyd-Warshall all-pairs shortest-path algorithm.

Complexity
----------
Time  : O(V³)
Space : O(V²)

Use Cases
---------
- All-pairs shortest paths in one pass
- Small-to-medium graphs (V ≤ 500)
- Negative edge weights (no negative cycles)
"""
from __future__ import annotations

import math
import time
from typing import Dict, List, Optional

from .base import RouteResult, RoutingAlgorithm

INF = math.inf


class FloydWarshall(RoutingAlgorithm):

    @property
    def name(self) -> str:
        return "Floyd-Warshall"

    def complexity(self) -> Dict[str, str]:
        return {
            "time": "O(V³)",
            "space": "O(V²)",
            "paradigm": "Dynamic Programming",
            "negative_edges": "Yes",
            "negative_cycle_detection": "Yes",
        }

    def compute(
        self,
        graph,
        source: int,
        destination: Optional[int] = None,
    ) -> RouteResult:
        """
        Run Floyd-Warshall on the full graph.

        Always computes all-pairs distances.
        `source` and `destination` are used to extract the specific path
        from the result for the RouteResult fields.
        """
        t0 = time.perf_counter()

        node_order, mat = graph.to_matrix()
        n = len(node_order)
        idx = {node: i for i, node in enumerate(node_order)}

        # next-hop matrix for path reconstruction
        nxt: List[List[Optional[int]]] = [[None] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i != j and mat[i][j] < INF:
                    nxt[i][j] = node_order[j]

        steps: list = []

        # Main DP loop
        for k in range(n):
            for i in range(n):
                if mat[i][k] == INF:
                    continue
                for j in range(n):
                    via = mat[i][k] + mat[k][j]
                    if via < mat[i][j]:
                        mat[i][j] = via
                        nxt[i][j] = nxt[i][k]
                        steps.append({
                            "action": "update",
                            "k": node_order[k],
                            "i": node_order[i],
                            "j": node_order[j],
                            "new_dist": via,
                        })

        runtime_ms = (time.perf_counter() - t0) * 1000

        # Check for negative cycles (negative diagonal)
        negative_cycle = any(mat[i][i] < 0 for i in range(n))

        # Build dist_matrix and next_hop in node-keyed dicts
        dist_matrix: Dict[int, Dict[int, float]] = {}
        next_hop_map: Dict[int, Dict[int, Optional[int]]] = {}
        for i, u in enumerate(node_order):
            dist_matrix[u] = {node_order[j]: mat[i][j] for j in range(n)}
            next_hop_map[u] = {node_order[j]: nxt[i][j] for j in range(n)}

        result = RouteResult(
            algorithm=self.name,
            source=source,
            destination=destination,
            dist_matrix=dist_matrix,
            next_hop=next_hop_map,
            steps=steps,
            runtime_ms=runtime_ms,
            negative_cycle=negative_cycle,
        )

        if not negative_cycle and destination is not None:
            result.cost = dist_matrix[source].get(destination, INF)
            result.path = self._reconstruct(
                next_hop_map, source, destination
            )

        return result

    @staticmethod
    def _reconstruct(
        nxt: Dict[int, Dict[int, Optional[int]]],
        source: int,
        destination: int,
    ) -> List[int]:
        if nxt[source].get(destination) is None:
            return []
        path = [source]
        cur = source
        while cur != destination:
            cur = nxt[cur][destination]
            if cur is None:
                return []
            path.append(cur)
        return path
