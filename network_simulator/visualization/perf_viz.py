"""
visualization/perf_viz.py
=========================
Performance chart generators for algorithm benchmarking analysis.

Charts
------
- runtime_vs_nodes   : Line plot of runtime vs. |V| per algorithm
- runtime_vs_edges   : Line plot of runtime vs. |E| per algorithm
- cost_comparison    : Bar chart of avg path cost across algorithms
- fw_heatmap         : Floyd-Warshall distance matrix heatmap
- throughput_scatter : Throughput vs. load (packet count)
"""
from __future__ import annotations

from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ..simulation.metrics import RunMetrics

_PALETTE = [
    "#3B82F6",  # blue  — Dijkstra
    "#EF4444",  # red   — Bellman-Ford
    "#10B981",  # green — Floyd-Warshall
    "#F59E0B",  # amber — A*
    "#8B5CF6",  # purple — OSPF
]

_STYLE = {
    "bg":       "#1A202C",
    "fg":       "white",
    "grid":     "#2D3748",
    "spine":    "#4A5568",
}


def _apply_dark(ax: plt.Axes) -> None:
    ax.set_facecolor(_STYLE["bg"])
    ax.tick_params(colors=_STYLE["fg"])
    ax.xaxis.label.set_color(_STYLE["fg"])
    ax.yaxis.label.set_color(_STYLE["fg"])
    ax.title.set_color(_STYLE["fg"])
    for spine in ax.spines.values():
        spine.set_edgecolor(_STYLE["spine"])
    ax.grid(True, color=_STYLE["grid"], linestyle="--", alpha=0.6)


def runtime_vs_nodes(
    data: Dict[str, Dict[int, float]],
    title: str = "Runtime vs. Graph Size |V|",
    ylabel: str = "Runtime (ms)",
    save_path: Optional[str] = None,
    show: bool = True,
) -> plt.Figure:
    """
    Parameters
    ----------
    data : {algorithm_name: {V: runtime_ms}}
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    fig.patch.set_facecolor(_STYLE["bg"])
    _apply_dark(ax)

    for i, (algo, vd) in enumerate(data.items()):
        xs = sorted(vd.keys())
        ys = [vd[x] for x in xs]
        ax.plot(xs, ys, "o-", label=algo, color=_PALETTE[i % len(_PALETTE)],
                linewidth=2, markersize=6)

    ax.set_xlabel("|V| (nodes)", fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.legend(facecolor="#2D3748", labelcolor=_STYLE["fg"])
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
    if show:
        plt.show()
    return fig


def cost_comparison_bar(
    data: Dict[str, float],
    title: str = "Average Path Cost by Algorithm",
    save_path: Optional[str] = None,
    show: bool = True,
) -> plt.Figure:
    """Bar chart comparing avg path cost across algorithms."""
    fig, ax = plt.subplots(figsize=(8, 5))
    fig.patch.set_facecolor(_STYLE["bg"])
    _apply_dark(ax)

    algos = list(data.keys())
    costs = [data[a] for a in algos]
    bars = ax.bar(algos, costs, color=_PALETTE[:len(algos)], width=0.5, alpha=0.85)

    for bar, cost in zip(bars, costs):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 0.02 * max(costs),
            f"{cost:.2f}",
            ha="center", va="bottom", color=_STYLE["fg"], fontsize=10,
        )

    ax.set_ylabel("Avg Path Cost", fontsize=11)
    ax.set_title(title, fontsize=13, fontweight="bold")
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
    if show:
        plt.show()
    return fig


def fw_heatmap(
    dist_matrix: Dict[int, Dict[int, float]],
    title: str = "Floyd-Warshall Distance Matrix",
    save_path: Optional[str] = None,
    show: bool = True,
) -> plt.Figure:
    """Heatmap of the all-pairs distance matrix."""
    import math
    nodes = sorted(dist_matrix.keys())
    n = len(nodes)
    mat = np.zeros((n, n))
    for i, u in enumerate(nodes):
        for j, v in enumerate(nodes):
            val = dist_matrix[u].get(v, math.inf)
            mat[i][j] = val if not math.isinf(val) else np.nan

    fig, ax = plt.subplots(figsize=(max(6, n), max(5, n - 1)))
    fig.patch.set_facecolor(_STYLE["bg"])

    im = ax.imshow(mat, cmap="plasma", aspect="auto")
    cbar = plt.colorbar(im, ax=ax)
    cbar.ax.tick_params(labelcolor=_STYLE["fg"])
    cbar.set_label("Shortest Distance", color=_STYLE["fg"])

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(nodes, color=_STYLE["fg"])
    ax.set_yticklabels(nodes, color=_STYLE["fg"])
    ax.set_title(title, color=_STYLE["fg"], fontsize=13, fontweight="bold")
    ax.set_facecolor(_STYLE["bg"])

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
    if show:
        plt.show()
    return fig


def metrics_dashboard(
    metrics_list: List[RunMetrics],
    save_path: Optional[str] = None,
    show: bool = True,
) -> plt.Figure:
    """4-panel dashboard: runtime, delivery ratio, avg cost, throughput."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    fig.patch.set_facecolor(_STYLE["bg"])
    fig.suptitle(
        "Simulation Metrics Dashboard",
        color=_STYLE["fg"], fontsize=15, fontweight="bold"
    )

    algos = [m.algorithm for m in metrics_list]
    colors = [_PALETTE[i % len(_PALETTE)] for i in range(len(algos))]

    panels = [
        ("algorithm_runtime_ms", "Algo Runtime (ms)",     axes[0][0]),
        ("packet_delivery_ratio","Packet Delivery Ratio",  axes[0][1]),
        ("avg_path_cost",        "Avg Path Cost",          axes[1][0]),
        ("throughput_pps",       "Throughput (pkts/s)",    axes[1][1]),
    ]

    for attr, label, ax in panels:
        _apply_dark(ax)
        vals = [getattr(m, attr) for m in metrics_list]
        bars = ax.bar(algos, vals, color=colors, alpha=0.85)
        ax.set_title(label, fontsize=11)
        ax.set_ylabel(label, fontsize=9)
        ax.tick_params(axis="x", rotation=15)
        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() * 1.02,
                f"{v:.3g}", ha="center", va="bottom",
                color=_STYLE["fg"], fontsize=8,
            )

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
    if show:
        plt.show()
    return fig
