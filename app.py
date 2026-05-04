"""
app.py — Flask web server for the Network Packet Routing Simulator Visual UI.

Endpoints
---------
GET  /                   → serve index.html
POST /api/generate       → generate random graph
POST /api/route          → run algorithm, return steps + result
POST /api/compare        → run all algorithms on same graph, return comparison
POST /api/benchmark      → scalability benchmark data
POST /api/validate-graph → validate user-built graph
"""

from __future__ import annotations
import json
import math
import time
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, jsonify, render_template, request

from network_simulator.algorithms.dijkstra import Dijkstra
from network_simulator.algorithms.bellman_ford import BellmanFord
from network_simulator.algorithms.floyd_warshall import FloydWarshall
from network_simulator.algorithms.astar import AStar
from network_simulator.algorithms.ospf_ls import OSPFLinkState
from network_simulator.core.graph import Graph, INF
from network_simulator.core.network import Network
from network_simulator.io.generator import (
    erdos_renyi, barabasi_albert, grid, complete, custom_from_edges
)
from network_simulator.simulation.simulator import Simulator

app = Flask(__name__)

ALGO_MAP = {
    "dijkstra":       Dijkstra(),
    "bellman-ford":   BellmanFord(),
    "floyd-warshall": FloydWarshall(),
    "astar":          AStar(heuristic="zero"),
    "ospf":           OSPFLinkState(),
}

ALGO_COLORS = {
    "dijkstra":       "#3B82F6",
    "bellman-ford":   "#EF4444",
    "floyd-warshall": "#10B981",
    "astar":          "#F59E0B",
    "ospf":           "#8B5CF6",
}


def graph_to_dict(g: Graph) -> dict:
    """Serialize a Graph to JSON-friendly dict for the frontend."""
    nodes = []
    for n in g.get_nodes():
        coord = g.get_coord(n)
        nodes.append({
            "id": n,
            "x": coord[0] if coord else None,
            "y": coord[1] if coord else None,
        })
    edges = [{"u": u, "v": v, "w": round(w, 3)} for u, v, w in g.to_edge_list()]
    return {
        "directed": g.directed,
        "nodes": nodes,
        "edges": edges,
    }


def dict_to_graph(data: dict) -> Graph:
    """Deserialize graph from frontend JSON."""
    directed = data.get("directed", True)
    g = Graph(directed=directed)
    for node in data.get("nodes", []):
        nid = node["id"]
        x, y = node.get("x"), node.get("y")
        coord = (float(x), float(y)) if x is not None and y is not None else None
        g.add_node(nid, coord)
    for edge in data.get("edges", []):
        g.add_edge(int(edge["u"]), int(edge["v"]), float(edge["w"]))
    return g


# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/generate", methods=["POST"])
def generate_graph():
    body = request.json or {}
    gen_type = body.get("type", "erdos_renyi")
    V = int(body.get("V", 10))
    seed = int(body.get("seed", 42))
    directed = bool(body.get("directed", True))

    try:
        if gen_type == "erdos_renyi":
            p = float(body.get("p", 0.35))
            g = erdos_renyi(V=V, p=p, seed=seed, directed=directed)
        elif gen_type == "barabasi_albert":
            m = int(body.get("m", 2))
            g = barabasi_albert(V=V, m=m, seed=seed, directed=directed)
        elif gen_type == "grid":
            rows = int(body.get("rows", 3))
            cols = int(body.get("cols", 3))
            g = grid(rows=rows, cols=cols, seed=seed, directed=directed)
        elif gen_type == "complete":
            g = complete(V=V, seed=seed, directed=directed)
        else:
            return jsonify({"error": f"Unknown generator: {gen_type}"}), 400

        return jsonify({"graph": graph_to_dict(g)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/route", methods=["POST"])
def route_packet():
    body = request.json or {}
    graph_data = body.get("graph")
    algo_name = body.get("algorithm", "dijkstra")
    source = int(body.get("source", 0))
    destination = int(body.get("destination", -1))

    if not graph_data:
        return jsonify({"error": "No graph provided"}), 400

    algo = ALGO_MAP.get(algo_name)
    if not algo:
        return jsonify({"error": f"Unknown algorithm: {algo_name}"}), 400

    try:
        g = dict_to_graph(graph_data)
        nodes = g.get_nodes()
        if destination not in nodes:
            destination = nodes[-1] if nodes else 0

        result = algo.compute(g, source=source, destination=destination)

        steps_out = []
        for s in result.steps[:500]:  # cap at 500 steps for frontend
            step = dict(s)
            for k, v in step.items():
                if isinstance(v, float) and math.isinf(v):
                    step[k] = "INF"
            steps_out.append(step)

        cost = result.cost if not math.isinf(result.cost) else None

        return jsonify({
            "algorithm": result.algorithm,
            "source": source,
            "destination": destination,
            "path": result.path,
            "cost": cost,
            "reachable": result.reachable,
            "negative_cycle": result.negative_cycle,
            "runtime_ms": round(result.runtime_ms, 4),
            "steps": steps_out,
            "complexity": algo.complexity(),
        })
    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/compare", methods=["POST"])
def compare_algorithms():
    body = request.json or {}
    graph_data = body.get("graph")
    source = int(body.get("source", 0))
    destination = int(body.get("destination", -1))
    algorithms = body.get("algorithms", list(ALGO_MAP.keys()))

    if not graph_data:
        return jsonify({"error": "No graph provided"}), 400

    try:
        g = dict_to_graph(graph_data)
        nodes = g.get_nodes()
        if destination not in nodes:
            destination = nodes[-1] if nodes else 0

        results = []
        for algo_name in algorithms:
            algo = ALGO_MAP.get(algo_name)
            if not algo:
                continue
            try:
                result = algo.compute(g, source=source, destination=destination)
                cost = result.cost if not math.isinf(result.cost) else None
                results.append({
                    "algorithm": algo_name,
                    "label": result.algorithm,
                    "path": result.path,
                    "cost": cost,
                    "reachable": result.reachable,
                    "negative_cycle": result.negative_cycle,
                    "runtime_ms": round(result.runtime_ms, 4),
                    "complexity": algo.complexity(),
                    "color": ALGO_COLORS.get(algo_name, "#888"),
                })
            except ValueError as ve:
                results.append({
                    "algorithm": algo_name,
                    "label": ALGO_MAP[algo_name].name,
                    "error": str(ve),
                    "color": ALGO_COLORS.get(algo_name, "#888"),
                })

        return jsonify({"source": source, "destination": destination, "results": results})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/benchmark", methods=["POST"])
def benchmark():
    body = request.json or {}
    sizes = body.get("sizes", [10, 50, 100, 300, 500])
    algorithms = body.get("algorithms", ["dijkstra", "bellman-ford", "floyd-warshall"])

    data = {algo: {} for algo in algorithms}
    for V in sizes:
        p = max(0.05, min(0.5, 4 / V))
        g = erdos_renyi(V=V, p=p, seed=1, directed=True)
        nodes = g.get_nodes()
        dst = nodes[-1] if len(nodes) > 1 else nodes[0]

        for algo_name in algorithms:
            algo = ALGO_MAP.get(algo_name)
            if not algo:
                continue
            if V > 200 and algo_name == "floyd-warshall":
                data[algo_name][V] = None  # skip FW for large V
                continue
            try:
                t0 = time.perf_counter()
                runs = 3
                for _ in range(runs):
                    algo.compute(g, source=0, destination=dst)
                elapsed_ms = (time.perf_counter() - t0) / runs * 1000
                data[algo_name][V] = round(elapsed_ms, 4)
            except Exception:
                data[algo_name][V] = None

    return jsonify({"sizes": sizes, "data": data, "colors": ALGO_COLORS})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
