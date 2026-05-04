"""
io/generator.py
===============
Random graph generators for reproducible experiments.

Generators
----------
- erdos_renyi(V, p, seed)      : random sparse/dense graph
- barabasi_albert(V, m, seed)  : scale-free graph (hub topology)
- grid(rows, cols)             : grid / mesh network
- complete(V, weight_range)    : fully connected graph
- custom_from_edges(edges)     : from explicit edge list
"""
from __future__ import annotations

import math
import random
from typing import List, Optional, Tuple

from ..core.graph import Graph


def erdos_renyi(
    V: int,
    p: float = 0.3,
    weight_range: Tuple[float, float] = (1.0, 10.0),
    directed: bool = True,
    seed: Optional[int] = None,
    allow_negative: bool = False,
) -> Graph:
    """
    Erdős–Rényi G(n,p) random graph.

    Each possible edge is included independently with probability `p`.
    """
    rng = random.Random(seed)
    g = Graph(directed=directed)
    for i in range(V):
        g.add_node(i, coord=(rng.uniform(0, 100), rng.uniform(0, 100)))

    for u in range(V):
        for v in range(V):
            if u == v:
                continue
            if not directed and v < u:
                continue
            if rng.random() < p:
                lo, hi = weight_range
                if allow_negative:
                    lo = -hi
                w = rng.uniform(lo, hi)
                g.add_edge(u, v, round(w, 3))

    return g


def barabasi_albert(
    V: int,
    m: int = 2,
    weight_range: Tuple[float, float] = (1.0, 10.0),
    directed: bool = True,
    seed: Optional[int] = None,
) -> Graph:
    """
    Barabási–Albert preferential-attachment graph (scale-free / hub topology).

    Each new node connects to `m` existing nodes proportional to degree.
    """
    rng = random.Random(seed)
    if V < m + 1:
        raise ValueError(f"V ({V}) must be > m ({m})")

    g = Graph(directed=directed)
    # Seed clique
    for i in range(m + 1):
        g.add_node(i, coord=(rng.uniform(0, 100), rng.uniform(0, 100)))
        for j in range(i):
            w = round(rng.uniform(*weight_range), 3)
            g.add_edge(i, j, w)
            if directed:
                g.add_edge(j, i, w)

    degree = {i: m for i in range(m + 1)}

    for new_node in range(m + 1, V):
        g.add_node(new_node, coord=(rng.uniform(0, 100), rng.uniform(0, 100)))
        existing = list(range(new_node))
        total_deg = sum(degree.values())
        weights_prob = [degree[n] / total_deg for n in existing]

        # Sample m unique targets with preferential attachment
        targets = set()
        while len(targets) < m:
            r = rng.random()
            cumsum = 0.0
            for node, prob in zip(existing, weights_prob):
                cumsum += prob
                if r <= cumsum:
                    targets.add(node)
                    break

        for t in targets:
            w = round(rng.uniform(*weight_range), 3)
            g.add_edge(new_node, t, w)
            if directed:
                g.add_edge(t, new_node, w)
            degree[new_node] = degree.get(new_node, 0) + 1
            degree[t] = degree.get(t, 0) + 1

    return g


def grid(
    rows: int,
    cols: int,
    weight_range: Tuple[float, float] = (1.0, 5.0),
    directed: bool = False,
    seed: Optional[int] = None,
) -> Graph:
    """Create a rows×cols grid/mesh network."""
    rng = random.Random(seed)
    g = Graph(directed=directed)

    def nid(r: int, c: int) -> int:
        return r * cols + c

    for r in range(rows):
        for c in range(cols):
            node = nid(r, c)
            g.add_node(node, coord=(float(c * 10), float(r * 10)))
            if c + 1 < cols:
                w = round(rng.uniform(*weight_range), 3)
                g.add_edge(nid(r, c), nid(r, c + 1), w)
            if r + 1 < rows:
                w = round(rng.uniform(*weight_range), 3)
                g.add_edge(nid(r, c), nid(r + 1, c), w)

    return g


def complete(
    V: int,
    weight_range: Tuple[float, float] = (1.0, 10.0),
    directed: bool = True,
    seed: Optional[int] = None,
) -> Graph:
    """Fully connected graph K_V."""
    rng = random.Random(seed)
    g = Graph(directed=directed)
    for i in range(V):
        g.add_node(i, coord=(rng.uniform(0, 100), rng.uniform(0, 100)))
    for u in range(V):
        for v in range(V):
            if u != v:
                if not directed and v < u:
                    continue
                g.add_edge(u, v, round(rng.uniform(*weight_range), 3))
    return g


def custom_from_edges(
    edges: List[Tuple[int, int, float]],
    directed: bool = True,
) -> Graph:
    """Build a graph from explicit (u, v, weight) tuples."""
    g = Graph(directed=directed)
    for u, v, w in edges:
        g.add_edge(u, v, w)
    return g
