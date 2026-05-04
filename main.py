"""
main.py — CLI entry point for the Network Packet Routing Simulator.

Usage examples
--------------
  python main.py demo                        # quick demo run
  python main.py route --algo dijkstra       # route packets with Dijkstra
  python main.py bench                       # scalability benchmark
  python main.py test                        # run pytest suite
"""
import argparse
import sys
import time

from network_simulator.algorithms import (
    Dijkstra, BellmanFord, FloydWarshall, AStar, OSPFLinkState,
)
from network_simulator.core.network import Network
from network_simulator.io.generator import erdos_renyi, grid, barabasi_albert
from network_simulator.io.exporter import export_run_metrics_json
from network_simulator.simulation.simulator import Simulator
from network_simulator.visualization.graph_viz import plot_topology
from network_simulator.visualization.perf_viz import metrics_dashboard

ALGO_MAP = {
    "dijkstra":      Dijkstra(),
    "bellman-ford":  BellmanFord(),
    "floyd-warshall": FloydWarshall(),
    "astar":         AStar(heuristic="zero"),
    "ospf":          OSPFLinkState(),
}


def cmd_demo(args) -> None:
    print("\n=== Network Routing Simulator — Demo ===\n")
    g = erdos_renyi(V=12, p=0.35, seed=42, directed=True)
    net = Network(g)

    print(f"Graph: {g}")
    print(f"Negative edges: {g.has_negative_edges()}")
    print(f"Connected: {g.is_connected()}\n")

    results = []
    for name, algo in [("Dijkstra", Dijkstra()), ("Bellman-Ford", BellmanFord()),
                        ("Floyd-Warshall", FloydWarshall())]:
        sim = Simulator(Network(g), algo)
        for dst in range(1, 8):
            sim.add_packet(0, dst, timestep=0)
        m = sim.run()
        results.append(m)
        print(f"[{name:15}] PDR={m.packet_delivery_ratio:.2f} | "
              f"avg_cost={m.avg_path_cost:.2f} | "
              f"algo_rt={m.algorithm_runtime_ms:.3f}ms")

    plot_topology(g, title="Demo Network Topology",
                  source=0, destination=7,
                  save_path="outputs/demo_topology.png", show=False)
    metrics_dashboard(results, save_path="outputs/demo_dashboard.png", show=False)
    export_run_metrics_json(results, "outputs/demo_metrics.json")
    print("\nOutputs saved to outputs/")


def cmd_route(args) -> None:
    algo = ALGO_MAP.get(args.algo)
    if algo is None:
        print(f"Unknown algorithm: {args.algo}. Choose from: {list(ALGO_MAP)}")
        sys.exit(1)

    g = erdos_renyi(V=args.nodes, p=0.3, seed=args.seed, directed=True)
    net = Network(g)
    sim = Simulator(net, algo)

    src, dst = args.source, args.dest
    sim.add_packet(src, dst, timestep=0)
    m = sim.run(verbose=True)

    print(f"\nAlgorithm : {m.algorithm}")
    print(f"Graph     : V={m.graph_V}, E={m.graph_E}")
    print(f"Delivered : {m.delivered}/{m.total_packets}")
    print(f"Algo RT   : {m.algorithm_runtime_ms:.4f} ms")


def cmd_bench(args) -> None:
    import timeit
    print("\n=== Scalability Benchmark ===\n")
    sizes = [10, 50, 100, 300, 500, 1000]
    algos = [("Dijkstra", Dijkstra()), ("Bellman-Ford", BellmanFord())]

    print(f"{'V':>6} | {'Dijkstra (ms)':>14} | {'Bellman-Ford (ms)':>18}")
    print("-" * 46)
    for V in sizes:
        g = erdos_renyi(V=V, p=max(0.05, 2/V), seed=1, directed=True)
        row = f"{V:>6}"
        for name, algo in algos:
            t0 = time.perf_counter()
            for _ in range(3):
                algo.compute(g, source=0, destination=V-1)
            elapsed = (time.perf_counter() - t0) / 3 * 1000
            row += f" | {elapsed:>14.3f}"
        print(row)


def cmd_test(args) -> None:
    import subprocess
    result = subprocess.run(
        ["python", "-m", "pytest", "network_simulator/tests/", "-v"],
        capture_output=False,
    )
    sys.exit(result.returncode)


def main() -> None:
    import os
    os.makedirs("outputs", exist_ok=True)

    parser = argparse.ArgumentParser(
        description="Network Packet Routing Simulator — DAA Project"
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("demo", help="Run quick demonstration")

    p_route = sub.add_parser("route", help="Route packets with a selected algorithm")
    p_route.add_argument("--algo", default="dijkstra", choices=list(ALGO_MAP))
    p_route.add_argument("--nodes", type=int, default=20)
    p_route.add_argument("--source", type=int, default=0)
    p_route.add_argument("--dest", type=int, default=15)
    p_route.add_argument("--seed", type=int, default=42)

    sub.add_parser("bench", help="Run scalability benchmark")
    sub.add_parser("test",  help="Run full pytest test suite")

    args = parser.parse_args()

    if args.command == "demo":
        cmd_demo(args)
    elif args.command == "route":
        cmd_route(args)
    elif args.command == "bench":
        cmd_bench(args)
    elif args.command == "test":
        cmd_test(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
