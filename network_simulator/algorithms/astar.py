"""
algorithms/astar.py
===================
A* heuristic search algorithm for single-source single-destination routing.

Complexity
----------
Time  : O(E log V) — depends heavily on heuristic quality
Space : O(V)

f(n) = g(n) + h(n)
  g(n) = cost from source to n (exact)
  h(n) = heuristic estimate from n to destination

Heuristic Options
-----------------
- euclidean : sqrt((x1-x2)² + (y1-y2)²)  — requires node coordinates
- zero      : h(n)=0 → degenerates to Dijkstra (admissible, uninformed)
- custom    : any callable h(node, destination) → float >= 0
"""
from __future__ import annotations

import heapq
import math
import time
from typing import Callable, Dict, List, Optional

from .base import RouteResult, RoutingAlgorithm

INF = math.inf


def _euclidean_heuristic(graph, u: int, destination: int) -> float:
    cu = graph.get_coord(u)
    cd = graph.get_coord(destination)
    if cu is None or cd is None:
        return 0.0
    return math.sqrt((cu[0] - cd[0]) ** 2 + (cu[1] - cd[1]) ** 2)


def _zero_heuristic(graph, u: int, destination: int) -> float:
    return 0.0


class AStar(RoutingAlgorithm):

    def __init__(
        self,
        heuristic: str = "euclidean",
        custom_h: Optional[Callable] = None,
    ) -> None:
        """
        Parameters
        ----------
        heuristic : 'euclidean' | 'zero' | 'custom'
        custom_h  : callable(graph, node, destination) → float, required
                    when heuristic='custom'
        """
        self.heuristic = heuristic
        self.custom_h = custom_h

    @property
    def name(self) -> str:
        return f"A* ({self.heuristic})"

    def complexity(self) -> Dict[str, str]:
        return {
            "time": "O(E log V) — heuristic-dependent",
            "space": "O(V)",
            "paradigm": "Heuristic Best-First Search",
            "negative_edges": "No",
            "admissible_heuristic_required": "Yes",
        }

    def _h(self, graph, node: int, destination: int) -> float:
        if self.heuristic == "euclidean":
            return _euclidean_heuristic(graph, node, destination)
        if self.heuristic == "zero":
            return _zero_heuristic(graph, node, destination)
        if self.heuristic == "custom" and self.custom_h is not None:
            return self.custom_h(graph, node, destination)
        return 0.0

    def compute(
        self,
        graph,
        source: int,
        destination: Optional[int] = None,
    ) -> RouteResult:
        if destination is None:
            raise ValueError("A* requires an explicit destination node.")

        t0 = time.perf_counter()

        g_score: Dict[int, float] = {n: INF for n in graph.get_nodes()}
        pred: Dict[int, Optional[int]] = {n: None for n in graph.get_nodes()}
        g_score[source] = 0.0

        # heap: (f_score, node)
        heap = [(self._h(graph, source, destination), source)]
        closed: set[int] = set()
        steps: list = []

        while heap:
            f, u = heapq.heappop(heap)
            if u in closed:
                continue
            closed.add(u)
            steps.append({"action": "expand", "node": u, "f": f, "g": g_score[u]})

            if u == destination:
                break

            for v, w in graph.get_neighbors(u):
                if v in closed:
                    continue
                tentative_g = g_score[u] + w
                if tentative_g < g_score.get(v, INF):
                    g_score[v] = tentative_g
                    pred[v] = u
                    f_v = tentative_g + self._h(graph, v, destination)
                    heapq.heappush(heap, (f_v, v))
                    steps.append({
                        "action": "relax",
                        "edge": (u, v),
                        "g": tentative_g,
                        "f": f_v,
                    })

        runtime_ms = (time.perf_counter() - t0) * 1000
        cost = g_score.get(destination, INF)
        result = RouteResult(
            algorithm=self.name,
            source=source,
            destination=destination,
            cost=cost,
            steps=steps,
            runtime_ms=runtime_ms,
        )
        result.path = result.reconstruct_path(pred, source, destination)
        return result
