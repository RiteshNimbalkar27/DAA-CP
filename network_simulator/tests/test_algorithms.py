"""
tests/test_algorithms.py
========================
Correctness tests for all routing algorithms.

Strategy
--------
1. Known-answer tests on hand-crafted graphs
2. Comparison against NetworkX ground-truth on random graphs
3. Edge cases: disconnected, single node, negative cycles
"""
import math
import pytest

from network_simulator.core.graph import Graph
from network_simulator.algorithms.dijkstra import Dijkstra
from network_simulator.algorithms.bellman_ford import BellmanFord
from network_simulator.algorithms.floyd_warshall import FloydWarshall
from network_simulator.algorithms.astar import AStar
from network_simulator.algorithms.ospf_ls import OSPFLinkState
from network_simulator.io.generator import erdos_renyi

INF = math.inf


# ─── Shared fixtures ──────────────────────────────────────────────────────────

@pytest.fixture
def simple_graph() -> Graph:
    """
    0 -2→ 1 -3→ 2
    └──────10──→┘
    Shortest 0→2: via 1, cost=5
    """
    g = Graph(directed=True)
    g.add_edge(0, 1, 2.0)
    g.add_edge(1, 2, 3.0)
    g.add_edge(0, 2, 10.0)
    return g


@pytest.fixture
def negative_graph() -> Graph:
    """Graph with negative edges (no negative cycle)."""
    g = Graph(directed=True)
    g.add_edge(0, 1, 4.0)
    g.add_edge(0, 2, 5.0)
    g.add_edge(1, 2, -3.0)   # negative but no cycle
    # 0→1→2 = 4 + (-3) = 1  <  0→2 = 5
    return g


@pytest.fixture
def negative_cycle_graph() -> Graph:
    g = Graph(directed=True)
    g.add_edge(0, 1, 1.0)
    g.add_edge(1, 2, -4.0)
    g.add_edge(2, 0, 2.0)   # cycle 0→1→2→0 = 1-4+2 = -1 → negative!
    return g


@pytest.fixture
def disconnected_graph() -> Graph:
    g = Graph(directed=True)
    g.add_edge(0, 1, 1.0)
    g.add_node(5)   # isolated
    return g


# ─── Dijkstra ─────────────────────────────────────────────────────────────────

class TestDijkstra:
    def test_correct_path(self, simple_graph):
        r = Dijkstra().compute(simple_graph, source=0, destination=2)
        assert r.path == [0, 1, 2]
        assert abs(r.cost - 5.0) < 1e-9

    def test_same_node(self, simple_graph):
        r = Dijkstra().compute(simple_graph, source=1, destination=1)
        assert r.cost == 0.0

    def test_unreachable(self, disconnected_graph):
        r = Dijkstra().compute(disconnected_graph, source=0, destination=5)
        assert not r.reachable
        assert r.cost == INF

    def test_rejects_negative_edges(self, negative_graph):
        with pytest.raises(ValueError):
            Dijkstra().compute(negative_graph, source=0, destination=2)

    def test_all_distances_mode(self, simple_graph):
        r = Dijkstra().compute(simple_graph, source=0, destination=None)
        assert r.dist_matrix is not None
        assert r.dist_matrix[0][2] == 5.0

    def test_matches_networkx(self):
        """Ground-truth validation against NetworkX."""
        import networkx as nx
        g = erdos_renyi(V=30, p=0.3, seed=42, directed=True)
        nxg = g.to_networkx()
        for src in [0, 5, 10]:
            for dst in [1, 15, 25]:
                if src == dst:
                    continue
                r = Dijkstra().compute(g, source=src, destination=dst)
                try:
                    nx_cost = nx.shortest_path_length(nxg, src, dst, weight="weight")
                    assert abs(r.cost - nx_cost) < 1e-6, (
                        f"Dijkstra({src}→{dst}): got {r.cost}, nx={nx_cost}"
                    )
                except nx.NetworkXNoPath:
                    assert not r.reachable

    def test_runtime_recorded(self, simple_graph):
        r = Dijkstra().compute(simple_graph, source=0, destination=2)
        assert r.runtime_ms >= 0


# ─── Bellman-Ford ─────────────────────────────────────────────────────────────

class TestBellmanFord:
    def test_correct_path(self, simple_graph):
        r = BellmanFord().compute(simple_graph, source=0, destination=2)
        assert abs(r.cost - 5.0) < 1e-9

    def test_negative_edges(self, negative_graph):
        r = BellmanFord().compute(negative_graph, source=0, destination=2)
        assert abs(r.cost - 1.0) < 1e-9

    def test_detects_negative_cycle(self, negative_cycle_graph):
        r = BellmanFord().compute(negative_cycle_graph, source=0, destination=2)
        assert r.negative_cycle

    def test_unreachable(self, disconnected_graph):
        r = BellmanFord().compute(disconnected_graph, source=0, destination=5)
        assert r.cost == INF

    def test_matches_networkx(self):
        import networkx as nx
        g = erdos_renyi(V=20, p=0.35, seed=7, directed=True)
        nxg = g.to_networkx()
        for src, dst in [(0, 10), (3, 15), (5, 18)]:
            r = BellmanFord().compute(g, source=src, destination=dst)
            try:
                nx_cost = nx.shortest_path_length(nxg, src, dst, weight="weight")
                assert abs(r.cost - nx_cost) < 1e-6
            except nx.NetworkXNoPath:
                assert not r.reachable


# ─── Floyd-Warshall ───────────────────────────────────────────────────────────

class TestFloydWarshall:
    def test_all_pairs(self, simple_graph):
        r = FloydWarshall().compute(simple_graph, source=0, destination=None)
        dm = r.dist_matrix
        assert abs(dm[0][2] - 5.0) < 1e-9
        assert abs(dm[0][1] - 2.0) < 1e-9

    def test_path_extraction(self, simple_graph):
        r = FloydWarshall().compute(simple_graph, source=0, destination=2)
        assert r.path == [0, 1, 2]
        assert abs(r.cost - 5.0) < 1e-9

    def test_detects_negative_cycle(self, negative_cycle_graph):
        r = FloydWarshall().compute(negative_cycle_graph, source=0)
        assert r.negative_cycle

    def test_matches_dijkstra_on_positive_graph(self):
        g = erdos_renyi(V=15, p=0.5, seed=99, directed=True)
        dij = Dijkstra()
        fw  = FloydWarshall()
        fw_r = fw.compute(g, source=0, destination=None)
        for dst in g.get_nodes():
            if dst == 0:
                continue
            dij_r = dij.compute(g, source=0, destination=dst)
            fw_cost = fw_r.dist_matrix[0].get(dst, INF)
            assert abs(dij_r.cost - fw_cost) < 1e-6, (
                f"FW({dst})={fw_cost} vs Dij={dij_r.cost}"
            )


# ─── A* ───────────────────────────────────────────────────────────────────────

class TestAStar:
    def test_zero_heuristic_equals_dijkstra(self, simple_graph):
        dij_r  = Dijkstra().compute(simple_graph, source=0, destination=2)
        astar_r = AStar(heuristic="zero").compute(simple_graph, 0, 2)
        assert abs(astar_r.cost - dij_r.cost) < 1e-9

    def test_euclidean_heuristic(self):
        g = Graph(directed=True)
        g.add_node(0, coord=(0.0, 0.0))
        g.add_node(1, coord=(3.0, 4.0))
        g.add_node(2, coord=(6.0, 0.0))
        g.add_edge(0, 1, 5.0)
        g.add_edge(1, 2, 5.0)
        g.add_edge(0, 2, 20.0)
        r = AStar(heuristic="euclidean").compute(g, 0, 2)
        assert abs(r.cost - 10.0) < 1e-9

    def test_requires_destination(self, simple_graph):
        with pytest.raises(ValueError):
            AStar().compute(simple_graph, source=0, destination=None)

    def test_unreachable(self, disconnected_graph):
        r = AStar(heuristic="zero").compute(disconnected_graph, 0, 5)
        assert not r.reachable


# ─── OSPF Link-State ──────────────────────────────────────────────────────────

class TestOSPFLinkState:
    def test_routing_table_completeness(self, simple_graph):
        r = OSPFLinkState().compute(simple_graph, source=0, destination=None)
        assert r.dist_matrix is not None
        # Every node should have a routing table
        for node in simple_graph.get_nodes():
            assert node in r.dist_matrix

    def test_source_dest_path(self, simple_graph):
        r = OSPFLinkState().compute(simple_graph, source=0, destination=2)
        assert abs(r.cost - 5.0) < 1e-9
        assert r.path == [0, 1, 2]
