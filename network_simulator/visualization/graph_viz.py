"""
visualization/graph_viz.py
==========================
Network topology rendering and step-by-step routing animation.

Uses NetworkX layout + Matplotlib for rendering.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")  # non-interactive backend (switch to TkAgg for live)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx

from ..core.graph import Graph


# ─── Colour palette ──────────────────────────────────────────────────────────
_COL = {
    "default":   "#4A5568",   # gray
    "visited":   "#3B82F6",   # blue
    "path":      "#10B981",   # green
    "source":    "#EF4444",   # red
    "dest":      "#F59E0B",   # amber
    "failed":    "#6B7280",   # light gray (dashed)
}


def _to_nx(graph: Graph) -> nx.DiGraph | nx.Graph:
    return graph.to_networkx()


def _layout(nxg, seed: int = 42) -> Dict:
    try:
        return nx.kamada_kawai_layout(nxg)
    except Exception:
        return nx.spring_layout(nxg, seed=seed)


# ─── Static topology plot ─────────────────────────────────────────────────────

def plot_topology(
    graph: Graph,
    title: str = "Network Topology",
    path: Optional[List[int]] = None,
    source: Optional[int] = None,
    destination: Optional[int] = None,
    failed_links: Optional[set] = None,
    save_path: Optional[str] = None,
    show: bool = True,
) -> plt.Figure:
    """
    Render the graph with optional highlighted routing path.

    Parameters
    ----------
    graph        : Graph to visualize
    path         : Highlighted routing path (list of node IDs)
    failed_links : Set of (u,v) tuples to draw as dashed gray
    save_path    : If given, save figure to this file path
    show         : Call plt.show() if True
    """
    nxg = _to_nx(graph)
    pos = _layout(nxg)
    fig, ax = plt.subplots(figsize=(12, 8))
    fig.patch.set_facecolor("#1A202C")
    ax.set_facecolor("#1A202C")
    ax.set_title(title, color="white", fontsize=14, fontweight="bold", pad=15)

    path_set = set()
    path_edges = set()
    if path:
        path_set = set(path)
        for i in range(len(path) - 1):
            path_edges.add((path[i], path[i + 1]))

    node_colors = []
    for n in nxg.nodes():
        if n == source:
            node_colors.append(_COL["source"])
        elif n == destination:
            node_colors.append(_COL["dest"])
        elif n in path_set:
            node_colors.append(_COL["path"])
        else:
            node_colors.append(_COL["default"])

    # Draw non-path edges
    non_path_edges = [
        e for e in nxg.edges()
        if e not in path_edges and (failed_links is None or e not in failed_links)
    ]
    nx.draw_networkx_edges(
        nxg, pos, edgelist=non_path_edges,
        edge_color="#4A5568", arrows=graph.directed,
        arrowsize=15, alpha=0.6, ax=ax, width=1.0,
        connectionstyle="arc3,rad=0.1",
    )

    # Draw failed edges
    if failed_links:
        nx.draw_networkx_edges(
            nxg, pos, edgelist=list(failed_links),
            edge_color=_COL["failed"], style="dashed",
            arrows=False, alpha=0.4, ax=ax, width=1.5,
        )

    # Draw path edges
    if path_edges:
        nx.draw_networkx_edges(
            nxg, pos, edgelist=list(path_edges),
            edge_color=_COL["path"], arrows=graph.directed,
            arrowsize=20, alpha=1.0, ax=ax, width=3.0,
            connectionstyle="arc3,rad=0.1",
        )

    nx.draw_networkx_nodes(nxg, pos, node_color=node_colors, node_size=500, ax=ax)
    nx.draw_networkx_labels(nxg, pos, font_color="white", font_size=9, ax=ax)

    edge_labels = nx.get_edge_attributes(nxg, "weight")
    nx.draw_networkx_edge_labels(
        nxg, pos, edge_labels={k: f"{v:.1f}" for k, v in edge_labels.items()},
        font_color="#CBD5E0", font_size=7, ax=ax,
        label_pos=0.3,
    )

    # Legend
    legend = [
        mpatches.Patch(color=_COL["source"],  label="Source"),
        mpatches.Patch(color=_COL["dest"],    label="Destination"),
        mpatches.Patch(color=_COL["path"],    label="Routing Path"),
        mpatches.Patch(color=_COL["default"], label="Router"),
    ]
    ax.legend(handles=legend, loc="upper left", facecolor="#2D3748", labelcolor="white")
    ax.axis("off")
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
    if show:
        plt.show()
    return fig


# ─── Step-by-step Dijkstra animation ─────────────────────────────────────────

def animate_dijkstra_steps(
    graph: Graph,
    steps: List[dict],
    source: int,
    destination: int,
    save_gif_path: Optional[str] = None,
    interval_ms: int = 500,
) -> None:
    """
    Animate Dijkstra step-by-step using Matplotlib FuncAnimation.
    Saves as GIF if save_gif_path is provided.
    """
    try:
        from matplotlib.animation import FuncAnimation, PillowWriter
    except ImportError:
        print("Pillow required for GIF export: pip install Pillow")
        return

    nxg = _to_nx(graph)
    pos = _layout(nxg)
    nodes = list(nxg.nodes())

    fig, ax = plt.subplots(figsize=(12, 8))
    fig.patch.set_facecolor("#1A202C")

    settle_steps = [s for s in steps if s["action"] == "settle"]

    def draw_frame(frame_idx: int) -> None:
        ax.clear()
        ax.set_facecolor("#1A202C")
        visited = set(settle_steps[i]["node"] for i in range(frame_idx + 1)) \
            if frame_idx >= 0 else set()
        current = settle_steps[frame_idx]["node"] if frame_idx >= 0 else None

        colors = []
        for n in nodes:
            if n == source:
                colors.append(_COL["source"])
            elif n == destination:
                colors.append(_COL["dest"])
            elif n == current:
                colors.append("#8B5CF6")  # purple = current
            elif n in visited:
                colors.append(_COL["visited"])
            else:
                colors.append(_COL["default"])

        nx.draw_networkx_edges(nxg, pos, edge_color="#4A5568",
                               alpha=0.5, ax=ax, arrows=True)
        nx.draw_networkx_nodes(nxg, pos, node_color=colors,
                               node_size=500, ax=ax)
        nx.draw_networkx_labels(nxg, pos, font_color="white",
                                font_size=9, ax=ax)
        d = settle_steps[frame_idx]["dist"] if frame_idx >= 0 else 0
        ax.set_title(
            f"Dijkstra — Step {frame_idx+1}/{len(settle_steps)} "
            f"| Settling node {current} (dist={d:.2f})",
            color="white", fontsize=11,
        )
        ax.axis("off")

    anim = FuncAnimation(
        fig, draw_frame,
        frames=len(settle_steps),
        interval=interval_ms,
        repeat=False,
    )

    if save_gif_path:
        anim.save(save_gif_path, writer=PillowWriter(fps=1000 // interval_ms))
        print(f"Animation saved → {save_gif_path}")
    else:
        plt.show()
    plt.close(fig)
