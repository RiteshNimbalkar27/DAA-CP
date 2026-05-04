"""
algorithms/base.py
==================
Abstract base class (plugin interface) for all routing algorithms.

Every algorithm must implement:
  - compute(graph, source, destination) → RouteResult
  - complexity() → ComplexityInfo
"""
from __future__ import annotations

import math
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

INF = math.inf


@dataclass
class RouteResult:
    """Unified return object for all routing algorithms."""
    algorithm: str
    source: int
    destination: Optional[int]        # None for all-pairs algorithms

    # Single-pair result
    path: List[int] = field(default_factory=list)
    cost: float = INF

    # All-pairs result (Floyd-Warshall, OSPF-LS)
    dist_matrix: Optional[Dict[int, Dict[int, float]]] = None
    next_hop: Optional[Dict[int, Dict[int, Optional[int]]]] = None

    # Step-by-step trace for visualization
    steps: List[Dict[str, Any]] = field(default_factory=list)

    # Performance
    runtime_ms: float = 0.0
    negative_cycle: bool = False

    @property
    def reachable(self) -> bool:
        return self.cost < INF and not self.negative_cycle

    def reconstruct_path(
        self,
        pred: Dict[int, Optional[int]],
        source: int,
        destination: int,
    ) -> List[int]:
        """Rebuild path list from predecessor dict."""
        path: List[int] = []
        cur = destination
        while cur is not None:
            path.append(cur)
            if cur == source:
                break
            cur = pred.get(cur)
        if not path or path[-1] != source:
            return []           # no path
        path.reverse()
        return path

    def __repr__(self) -> str:
        if self.negative_cycle:
            return f"RouteResult({self.algorithm}, NEGATIVE_CYCLE)"
        if self.dist_matrix is not None:
            return f"RouteResult({self.algorithm}, all-pairs, runtime={self.runtime_ms:.2f}ms)"
        return (
            f"RouteResult({self.algorithm}, "
            f"{self.source}→{self.destination}, "
            f"cost={self.cost:.4g}, "
            f"hops={len(self.path)-1 if self.path else 'N/A'}, "
            f"runtime={self.runtime_ms:.2f}ms)"
        )


class RoutingAlgorithm(ABC):
    """
    Plugin interface for routing algorithms.

    Subclass and implement `compute()` and `complexity()`.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable algorithm name."""

    @abstractmethod
    def compute(
        self,
        graph,                          # core.graph.Graph
        source: int,
        destination: Optional[int] = None,
    ) -> RouteResult:
        """
        Compute routing from source.

        Parameters
        ----------
        graph       : Graph instance (uses live_neighbors if Network passed)
        source      : starting node
        destination : target node, or None for all-pairs computation

        Returns
        -------
        RouteResult
        """

    @abstractmethod
    def complexity(self) -> Dict[str, str]:
        """
        Return theoretical complexity description.

        Example return value::

            {'time': 'O((V+E) log V)', 'space': 'O(V)'}
        """

    # ------------------------------------------------------------------
    # Timing decorator helper
    # ------------------------------------------------------------------

    @staticmethod
    def _timed(fn):
        """Wrap a callable and return (result, elapsed_ms)."""
        def wrapper(*args, **kwargs):
            t0 = time.perf_counter()
            result = fn(*args, **kwargs)
            elapsed = (time.perf_counter() - t0) * 1000
            return result, elapsed
        return wrapper
