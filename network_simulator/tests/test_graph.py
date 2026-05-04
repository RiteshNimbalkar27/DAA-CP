"""
tests/test_graph.py
===================
Unit tests for the core Graph data structure.
"""
import math
import pytest

from network_simulator.core.graph import Graph, INF


def make_simple_graph(directed=True) -> Graph:
    g = Graph(directed=directed)
    g.add_edge(0, 1, 2.0)
    g.add_edge(1, 2, 3.0)
    g.add_edge(0, 2, 10.0)
    return g


class TestGraphBasic:
    def test_add_nodes_and_edges(self):
        g = make_simple_graph()
        assert g.num_nodes() == 3
        assert g.num_edges() == 3

    def test_directed_neighbors(self):
        g = make_simple_graph(directed=True)
        assert (1, 2.0) in g.get_neighbors(0)
        assert (0, 2.0) not in g.get_neighbors(1)  # directed

    def test_undirected_neighbors(self):
        g = make_simple_graph(directed=False)
        assert (0, 2.0) in g.get_neighbors(1)

    def test_remove_edge(self):
        g = make_simple_graph()
        removed = g.remove_edge(0, 1)
        assert removed
        assert not any(nb == 1 for nb, _ in g.get_neighbors(0))

    def test_remove_nonexistent_edge(self):
        g = make_simple_graph()
        removed = g.remove_edge(2, 0)
        assert not removed

    def test_node_membership(self):
        g = make_simple_graph()
        assert 0 in g
        assert 99 not in g

    def test_has_negative_edges_false(self):
        g = make_simple_graph()
        assert not g.has_negative_edges()

    def test_has_negative_edges_true(self):
        g = Graph(directed=True)
        g.add_edge(0, 1, -5.0)
        assert g.has_negative_edges()

    def test_is_connected(self):
        g = make_simple_graph(directed=False)
        assert g.is_connected()

    def test_is_disconnected(self):
        g = Graph(directed=False)
        g.add_edge(0, 1, 1.0)
        g.add_node(5)
        assert not g.is_connected()

    def test_to_edge_list(self):
        g = make_simple_graph()
        edges = g.to_edge_list()
        assert (0, 1, 2.0) in edges

    def test_to_matrix_dimensions(self):
        g = make_simple_graph()
        nodes, mat = g.to_matrix()
        assert len(nodes) == 3
        assert len(mat) == 3
        assert len(mat[0]) == 3

    def test_to_matrix_diagonal_zero(self):
        g = make_simple_graph()
        _, mat = g.to_matrix()
        for i in range(len(mat)):
            assert mat[i][i] == 0.0

    def test_density_complete(self):
        g = Graph(directed=True)
        for u in range(3):
            for v in range(3):
                if u != v:
                    g.add_edge(u, v, 1.0)
        assert abs(g.density() - 1.0) < 1e-9

    def test_copy_independence(self):
        g = make_simple_graph()
        h = g.copy()
        h.add_edge(0, 2, 99.0)
        # original should be unaffected
        assert not any(w == 99.0 for _, w in g.get_neighbors(0))
