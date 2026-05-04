"""Integration tests for the full simulation pipeline."""
import pytest
from network_simulator.core.network import Network
from network_simulator.algorithms.dijkstra import Dijkstra
from network_simulator.algorithms.bellman_ford import BellmanFord
from network_simulator.io.generator import erdos_renyi, custom_from_edges
from network_simulator.simulation.simulator import Simulator


@pytest.fixture
def small_network():
    g = erdos_renyi(V=10, p=0.5, seed=1, directed=True)
    return Network(g)


def test_basic_routing(small_network):
    sim = Simulator(small_network, Dijkstra())
    sim.add_packet(0, 9, timestep=0)
    m = sim.run()
    assert m.total_packets == 1


def test_all_delivered_dense():
    g = erdos_renyi(V=8, p=0.9, seed=5, directed=True)
    sim = Simulator(Network(g), Dijkstra())
    for dst in range(1, 8):
        sim.add_packet(0, dst, timestep=0)
    m = sim.run()
    assert m.packet_delivery_ratio == pytest.approx(1.0, abs=0.01)


def test_link_failure():
    g = custom_from_edges([(0,1,1),(1,2,1),(2,3,1)], directed=True)
    net = Network(g)
    sim = Simulator(net, Dijkstra())
    sim.add_packet(0, 3, timestep=1)
    sim.schedule_link_failure(1, 2, timestep=0)
    m = sim.run()
    assert m.delivered + m.dropped == 1


def test_metrics_fields(small_network):
    sim = Simulator(small_network, Dijkstra())
    for i in range(1, 5):
        sim.add_packet(0, i, timestep=0)
    m = sim.run()
    assert m.algorithm == "Dijkstra"
    assert m.graph_V == 10
    assert m.total_packets == 4
    assert m.algorithm_runtime_ms >= 0


def test_bellman_ford_simulation():
    g = erdos_renyi(V=8, p=0.5, seed=2, directed=True)
    sim = Simulator(Network(g), BellmanFord())
    for dst in range(1, 5):
        sim.add_packet(0, dst, timestep=0)
    m = sim.run()
    assert m.total_packets == 4
