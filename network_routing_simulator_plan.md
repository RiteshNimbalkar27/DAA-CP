# Network Packet Routing Simulator
### Design and Analysis of Algorithms — Academic Project Plan

---

## 1. Overview & Algorithmic Relevance

### What Is a Network Packet Routing Simulator?

A Network Packet Routing Simulator models the behavior of data packets traveling through a network of interconnected nodes (routers/switches) and edges (links). It replicates real-world Internet Protocol (IP) routing: given a source and destination, find the optimal path for data delivery while respecting network constraints.

### Real-World Applications

| Domain | Application |
|---|---|
| Telecommunications | ISP backbone routing (OSPF, BGP protocols) |
| Cloud Computing | Load balancing, traffic engineering in data centers |
| Logistics | Last-mile delivery route optimization |
| Military / Defense | Fault-tolerant mesh network routing |
| Autonomous Vehicles | Real-time path planning in dynamic graphs |

### Mapping to Core Algorithmic Concepts

```
Network Topology        →  Weighted Directed/Undirected Graph G(V, E)
Router                  →  Graph Node (Vertex)
Network Link            →  Weighted Edge (cost = latency, bandwidth, hops)
Packet Routing          →  Single-Source / All-Pairs Shortest Path
Congestion Avoidance    →  Max-Flow / Min-Cut (Ford-Fulkerson, Edmonds-Karp)
Fault Tolerance         →  Graph Connectivity, Minimum Spanning Tree
Load Balancing          →  Multi-path routing, flow decomposition
Protocol Comparison     →  Algorithm complexity & empirical benchmarking
```

**Why It Is Perfect for DAA:**
- Covers **greedy algorithms** (Dijkstra), **dynamic programming** (Bellman-Ford, Floyd-Warshall), **network flow** (Ford-Fulkerson), and **approximation algorithms** (for NP-hard variants)
- Provides a natural playground for **asymptotic complexity analysis** (O notation) vs. **empirical timing**
- Enables **comparative algorithm evaluation** on the same dataset

---

## 2. Project Objectives

### Algorithm Design Objectives
- Implement ≥ 4 routing algorithms: Dijkstra, Bellman-Ford, Floyd-Warshall, OSPF-inspired link-state, and optionally A*
- Design a modular **Algorithm Plugin Interface** so new algorithms can be plugged in without changing core infrastructure
- Model negative-weight edges and detect negative cycles (Bellman-Ford use case)

### Performance Analysis Objectives
- Conduct **theoretical complexity analysis** for each algorithm (time + space)
- Measure **empirical runtime** as a function of |V| and |E| on random and real-world graph datasets
- Plot convergence curves and compare algorithms at scale (sparse vs. dense graphs)

### Experimental Evaluation Objectives
- Compare algorithms on identical topologies to isolate algorithmic differences
- Simulate dynamic scenarios: link failures, congestion, and re-routing
- Produce reproducible experimental results with configurable random seeds

---

## 3. Requirements

### Functional Requirements

| ID | Requirement |
|---|---|
| FR-1 | Accept network topology as adjacency matrix, adjacency list, or JSON/GraphML file |
| FR-2 | Support directed and undirected weighted graphs |
| FR-3 | Allow user to select source, destination, and routing algorithm |
| FR-4 | Simulate packet flow step-by-step with path tracing |
| FR-5 | Detect and report unreachable nodes and negative cycles |
| FR-6 | Support multi-path routing (k-shortest paths) |
| FR-7 | Inject link failures mid-simulation and trigger re-routing |
| FR-8 | Log per-packet metrics: latency, hops, path cost |
| FR-9 | Export results (paths, metrics, graphs) to CSV/JSON |
| FR-10 | Visualize graph topology and highlighted routing path |

### Non-Functional Requirements

| ID | Requirement | Target |
|---|---|---|
| NFR-1 | **Scalability** | Handle graphs up to V=10,000, E=100,000 |
| NFR-2 | **Performance** | Dijkstra on V=1000 sparse graph in < 50ms |
| NFR-3 | **Accuracy** | Paths verified against NetworkX ground truth |
| NFR-4 | **Extensibility** | Add new algorithm in < 50 lines via plugin API |
| NFR-5 | **Reproducibility** | Seeded random graph generation |
| NFR-6 | **Portability** | Runs on Windows, macOS, Linux without recompile |
| NFR-7 | **Visualization** | Real-time or step-through animation of packet routing |

---

## 4. Technology Stack Comparison

### Option A — Python (NetworkX + Matplotlib/Tkinter)

**Pros:**
- Fastest prototyping; rich ecosystem (NetworkX, SciPy, Pandas)
- Built-in graph algorithms for ground-truth verification
- Matplotlib / PyVis for immediate visualization
- Jupyter Notebooks enable interactive experimentation ideal for DAA

**Cons:**
- GIL limits true parallelism; slow for very large graphs
- ~10–100× slower than C++ for tight algorithmic loops
- Dynamic typing can mask algorithmic bugs

**Complexity Ceiling:** V ≈ 50,000 with pure Python; C-extension libs (NumPy) help

---

### Option B — Java (JGraphT + JavaFX / Swing)

**Pros:**
- Strong OOP: clean Strategy Pattern for algorithm plugins
- JVM JIT brings near-C++ performance for algorithmic code
- JGraphT provides verified graph algorithms for comparison
- JavaFX provides polished GUI visualization

**Cons:**
- Verbose boilerplate; slower iteration cycle
- Heavier toolchain (Maven/Gradle) adds setup overhead
- Less popular in academic algorithm courses than Python/C++

**Complexity Ceiling:** V ≈ 500,000 comfortably

---

### Option C — C++ (Boost Graph Library + SFML/Qt)

**Pros:**
- Maximum raw performance; cache-friendly data structures
- Direct control over memory layout (adjacency arrays vs. lists)
- Best choice for benchmarking at V > 100,000
- Demonstrates low-level algorithmic thinking

**Cons:**
- High development overhead; complex build systems
- Visualization requires significant extra effort (Qt/SFML)
- Difficult for rapid prototyping and algorithm iteration
- Error-prone memory management distracts from DAA focus

**Complexity Ceiling:** V ≈ 10,000,000+

---

### Option D — Web-Based (JavaScript + D3.js / Vis.js)

**Pros:**
- Stunning interactive graph visualization out of the box (D3.js)
- Zero installation for end-users; runs in browser
- Step-through animation is trivial to implement

**Cons:**
- JavaScript is single-threaded; poor for heavy computation
- Algorithm performance benchmarking is unreliable (V8 JIT variance)
- Not suitable for serious algorithmic performance analysis

---

### ✅ Recommended Stack: **Python**

> **Justification:** For a DAA course, the priority is **algorithmic clarity, rapid experimentation, and verifiable correctness** — not raw speed. Python delivers:
> - Fastest time-to-working-prototype
> - NetworkX for ground-truth validation of custom implementations
> - Matplotlib + PyVis for graph and performance visualization
> - Jupyter Notebooks for inline analysis and reporting
> - Sufficient performance for course-scale graphs (V ≤ 10,000)
>
> *If performance benchmarking at scale is a grading criterion, implement core algorithms as C-extension modules via `ctypes` or use PyPy.*

**Final Stack:**

```
Language       : Python 3.11+
Graph Library  : NetworkX (ground truth only)
Visualization  : Matplotlib (metrics), PyVis / NetworkX draw (topology)
Data I/O       : JSON, CSV, GraphML
Testing        : pytest + hypothesis (property-based)
Notebooks      : Jupyter Lab
```

---

## 5. User-Side Functionality Phases

### Phase 1 — Network Topology Input
- Load from file (JSON/GraphML/edge-list CSV) or generate programmatically
- Random graph generators: Erdős–Rényi, Barabási–Albert, Grid, Complete
- Manual edge entry via CLI or simple GUI
- Validate: connectivity check, detect self-loops, parallel edges

### Phase 2 — Algorithm Selection & Configuration
- Select algorithm: `[Dijkstra | Bellman-Ford | Floyd-Warshall | A* | OSPF-LS]`
- Configure source node, destination node (or all-pairs mode)
- Set edge weight metric: latency | bandwidth | hop-count | composite
- Toggle: negative edges allowed? (auto-selects Bellman-Ford)

### Phase 3 — Packet Flow Simulation
- Inject N packets from source to destination
- Step-through mode: advance one relaxation step at a time
- Batch mode: run full simulation, collect aggregate metrics
- Dynamic events: inject link failure at timestep T, observe re-routing

### Phase 4 — Visualization
- Render graph with node/edge highlighting for active path
- Animate Dijkstra's priority queue state (visited nodes colored)
- Display distance table evolution for Bellman-Ford
- Show Floyd-Warshall matrix updates

### Phase 5 — Performance Analysis & Reporting
- Plot: Runtime vs. |V| and Runtime vs. |E| for each algorithm
- Table: Theoretical vs. measured complexity
- Metrics: avg path length, total latency, packet loss rate, throughput
- Export: Full report as HTML (via Jupyter nbconvert) or PDF

---

## 6. Implementation Roadmap

### Module Architecture

```
network_simulator/
├── core/
│   ├── graph.py            # Graph data structure (adj list + matrix)
│   ├── packet.py           # Packet model (src, dst, payload, metadata)
│   └── network.py          # Network state manager
├── algorithms/
│   ├── base.py             # Abstract RoutingAlgorithm interface
│   ├── dijkstra.py         # Dijkstra's algorithm
│   ├── bellman_ford.py     # Bellman-Ford algorithm
│   ├── floyd_warshall.py   # Floyd-Warshall (all-pairs)
│   ├── astar.py            # A* with heuristic support
│   └── ospf_ls.py          # Link-State (OSPF-inspired)
├── simulation/
│   ├── simulator.py        # Simulation engine & event loop
│   ├── events.py           # Link failure, congestion events
│   └── metrics.py          # Metric collection & aggregation
├── visualization/
│   ├── graph_viz.py        # Network topology rendering
│   └── perf_viz.py         # Performance chart plotting
├── io/
│   ├── loader.py           # File parsers (JSON, GraphML, CSV)
│   ├── generator.py        # Random graph generators
│   └── exporter.py         # Results export
├── tests/
│   ├── test_algorithms.py  # Correctness tests
│   ├── test_graph.py       # Graph operations
│   └── test_simulation.py  # End-to-end simulation tests
├── notebooks/
│   ├── 01_algorithm_comparison.ipynb
│   ├── 02_scalability_analysis.ipynb
│   └── 03_dynamic_routing.ipynb
└── main.py                 # CLI entry point
```

---

### Step-by-Step Implementation

#### Step 1 — Graph Data Structure (`core/graph.py`)
```
Data Structures:
  - Adjacency List : dict[int, list[(neighbor, weight)]]  → Dijkstra, BF
  - Adjacency Matrix: 2D list / NumPy array              → Floyd-Warshall
  - Edge List      : list[(u, v, w)]                     → Bellman-Ford

Operations to implement:
  add_node(), add_edge(), remove_edge(), get_neighbors()
  is_connected(), has_negative_edges(), to_matrix(), to_adj_list()
```

#### Step 2 — Algorithm Plugin Interface (`algorithms/base.py`)
```python
from abc import ABC, abstractmethod

class RoutingAlgorithm(ABC):
    @abstractmethod
    def compute(self, graph, source, destination=None) -> dict:
        """Returns: {'path': [...], 'cost': float, 'steps': [...]}"""
        pass

    @abstractmethod
    def complexity(self) -> dict:
        """Returns: {'time': 'O(...)', 'space': 'O(...)'}"""
        pass
```

#### Step 3 — Implement Core Algorithms

**Dijkstra (`algorithms/dijkstra.py`)**
```
Data Structure : Min-Heap (heapq) for priority queue
Time Complexity: O((V + E) log V) with binary heap
Space Complexity: O(V)
Key Steps:
  1. Initialize dist[src]=0, dist[v]=∞ for all others
  2. Push (0, src) to heap
  3. While heap not empty: pop (d, u); for each neighbor v:
     if dist[u] + w(u,v) < dist[v]: relax, push to heap
  4. Reconstruct path via predecessor array
Limitation: Fails on negative-weight edges
```

**Bellman-Ford (`algorithms/bellman_ford.py`)**
```
Data Structure : Distance array + predecessor array
Time Complexity: O(V × E)
Space Complexity: O(V)
Key Steps:
  1. Initialize dist[src]=0, all others ∞
  2. Repeat (V-1) times: for each edge (u,v,w): relax dist[v]
  3. V-th iteration: if relaxation possible → negative cycle detected
Use Case: Supports negative-weight edges; detects negative cycles
```

**Floyd-Warshall (`algorithms/floyd_warshall.py`)**
```
Data Structure : V×V distance matrix
Time Complexity: O(V³)
Space Complexity: O(V²)
Key Steps:
  1. Initialize dist[i][j] = w(i,j) if edge exists, else ∞
  2. For each intermediate node k:
       for i in V: for j in V:
         dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])
Use Case: All-pairs shortest paths; small-to-medium graphs (V ≤ 500)
```

**A\* Search (`algorithms/astar.py`)**
```
Data Structure : Min-Heap with f(n) = g(n) + h(n)
Time Complexity: O(E log V) — depends on heuristic quality
Heuristic     : Euclidean distance (if node coordinates given)
                Zero heuristic → degenerates to Dijkstra
Use Case: When geographic coordinates or domain heuristics available
```

**OSPF Link-State (`algorithms/ospf_ls.py`)**
```
Model: Each node floods its link-state advertisement (LSA) to all others
Each node independently runs Dijkstra on the full topology
Demonstrates: Distributed routing protocol mechanics
```

#### Step 4 — Simulation Engine (`simulation/simulator.py`)
```
Event-driven simulation loop:
  1. Initialize network state; load topology
  2. For each packet p in packet_queue:
       a. Select algorithm → compute path
       b. Move packet hop-by-hop through path
       c. At each hop: record timestamp, check for congestion
       d. On link failure event: re-compute path from current node
       e. Log: delivery time, path taken, hops, dropped (if unreachable)
  3. Aggregate metrics after all packets processed
```

#### Step 5 — Metrics Collection (`simulation/metrics.py`)
```
Per-packet: source, destination, algorithm, path, cost, hops, delivery_time
Aggregate : avg_latency, max_latency, throughput (pkts/sec), packet_loss_rate
Per-run   : algorithm_runtime_ms, graph_V, graph_E, graph_density
```

#### Step 6 — Visualization (`visualization/`)
```
Graph Rendering (graph_viz.py):
  - Use NetworkX + Matplotlib spring_layout or kamada_kawai_layout
  - Color nodes: unvisited=gray, visited=blue, path=green, source=red, dst=orange
  - Animate step-by-step with plt.pause() or FuncAnimation

Performance Charts (perf_viz.py):
  - Line plot: Runtime vs. |V| for each algorithm
  - Bar chart: Avg path cost comparison across algorithms
  - Heatmap: Floyd-Warshall distance matrix
  - Scatter: Throughput vs. network load
```

#### Step 7 — Testing Strategy (`tests/`)

| Test Type | Tool | Coverage |
|---|---|---|
| Unit Tests | pytest | Each algorithm on known graphs |
| Correctness | NetworkX comparison | Path costs match ground truth |
| Property Tests | hypothesis | Random graphs: dist ≥ 0, triangle inequality |
| Integration | pytest | Full simulation pipeline end-to-end |
| Performance | timeit + cProfile | Regression testing on large graphs |
| Edge Cases | Manual | Disconnected graphs, single node, negative cycles |

```python
# Example correctness test
def test_dijkstra_matches_networkx():
    G = generate_random_graph(V=100, E=300, seed=42)
    custom = Dijkstra().compute(G, source=0, destination=99)
    expected = nx.dijkstra_path_length(G.to_nx(), 0, 99)
    assert abs(custom['cost'] - expected) < 1e-9
```

---

## 7. Evaluation Metrics

### Algorithmic Complexity Analysis

| Algorithm | Time (Theoretical) | Space | Best Use Case |
|---|---|---|---|
| Dijkstra (BinHeap) | O((V+E) log V) | O(V) | Non-negative weights, sparse graphs |
| Dijkstra (FibHeap) | O(E + V log V) | O(V) | Dense graphs (theoretical) |
| Bellman-Ford | O(V·E) | O(V) | Negative weights, cycle detection |
| Floyd-Warshall | O(V³) | O(V²) | All-pairs, small graphs |
| A\* | O(E log V)* | O(V) | Heuristic-guided routing |

### Empirical Performance Metrics

```
Runtime Benchmarks:
  - Vary |V|: [10, 50, 100, 500, 1000, 5000, 10000]
  - Vary |E|/|V|: sparse (E≈2V), medium (E≈5V), dense (E≈V²/4)
  - Measure: wall-clock time (timeit, 10 runs), report mean ± std

Network Simulation Metrics:
  - Average Path Length     : mean hop count per packet
  - Average Latency         : mean total edge-weight cost per delivered packet
  - Throughput              : packets successfully delivered per second
  - Packet Delivery Ratio   : delivered / total injected packets
  - Re-routing Frequency    : link failure events triggering path recompute
  - Algorithm Overhead      : computation time as % of total simulation time
```

### Experimental Scenarios

| Scenario | Purpose | Algorithm Tested |
|---|---|---|
| Static shortest path | Baseline correctness | All algorithms |
| Sparse vs. dense graph | Complexity validation | Dijkstra, Bellman-Ford |
| Negative-weight network | Edge case correctness | Bellman-Ford, Floyd-Warshall |
| All-pairs routing | Scalability of O(V³) | Floyd-Warshall vs. repeated Dijkstra |
| Dynamic link failure | Adaptability | Dijkstra with re-trigger |
| Large-scale (V=10K) | Performance ceiling | Dijkstra, A\* |

---

## 8. Deliverables Checklist

- `[ ]` **Module 1:** Graph data structure with all representations
- `[ ]` **Module 2:** Dijkstra implementation + unit tests
- `[ ]` **Module 3:** Bellman-Ford + negative cycle detection
- `[ ]` **Module 4:** Floyd-Warshall all-pairs
- `[ ]` **Module 5:** A* with configurable heuristic
- `[ ]` **Module 6:** Simulation engine with event injection
- `[ ]` **Module 7:** Metrics collection and export
- `[ ]` **Module 8:** Visualization (topology + performance charts)
- `[ ]` **Module 9:** Random graph generators + file I/O
- `[ ]` **Module 10:** Full test suite (pytest, hypothesis)
- `[ ]` **Notebook 1:** Algorithm comparison on static graphs
- `[ ]` **Notebook 2:** Scalability analysis with empirical plots
- `[ ]` **Notebook 3:** Dynamic routing simulation
- `[ ]` **Report:** LaTeX/PDF with complexity analysis, results, discussion

---

## 9. Recommended Project Timeline (8 Weeks)

| Week | Milestone |
|---|---|
| 1 | Graph data structure, file I/O, random graph generators |
| 2 | Dijkstra + Bellman-Ford implementations + tests |
| 3 | Floyd-Warshall + A* + OSPF link-state |
| 4 | Simulation engine + event system (link failures) |
| 5 | Metrics collection + CSV/JSON export |
| 6 | Visualization: topology animation + performance charts |
| 7 | Jupyter notebooks + scalability experiments |
| 8 | Final testing, report writing, demo preparation |

---

## 10. References & Further Reading

1. Cormen, T. H. et al. *Introduction to Algorithms* (CLRS), 4th ed. — Chapters 22–25
2. Dijkstra, E. W. (1959). "A note on two problems in connexion with graphs." *Numerische Mathematik*
3. Bellman, R. (1958). "On a routing problem." *Quarterly of Applied Mathematics*
4. Floyd, R. W. (1962). "Algorithm 97: Shortest path." *CACM*
5. RFC 2328 — OSPF Version 2 (Link-State Routing Protocol)
6. Hagberg, A. et al. *NetworkX: Network Analysis in Python* — https://networkx.org
