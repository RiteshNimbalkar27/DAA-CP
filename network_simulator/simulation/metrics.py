"""
simulation/metrics.py
=====================
Metric collection and aggregation for the Network Packet Routing Simulator.
"""
from __future__ import annotations

import csv
import json
import math
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..core.packet import Packet, PacketStatus


@dataclass
class RunMetrics:
    """Aggregate metrics for one simulation run."""
    algorithm: str
    graph_V: int
    graph_E: int
    graph_density: float
    total_packets: int = 0
    delivered: int = 0
    dropped: int = 0
    reroutes: int = 0
    avg_latency_s: float = 0.0
    max_latency_s: float = 0.0
    avg_path_cost: float = 0.0
    avg_hops: float = 0.0
    throughput_pps: float = 0.0       # packets per second (wall-clock)
    packet_delivery_ratio: float = 0.0
    algorithm_runtime_ms: float = 0.0
    simulation_wall_time_s: float = 0.0
    timestamp: str = field(default_factory=lambda: time.strftime("%Y-%m-%dT%H:%M:%S"))

    def to_dict(self) -> dict:
        return self.__dict__.copy()


class MetricsCollector:
    """Collects per-packet results and computes aggregate RunMetrics."""

    def __init__(self) -> None:
        self._packets: List[Packet] = []
        self._algo_runtime_ms: float = 0.0

    def record_packet(self, packet: Packet) -> None:
        self._packets.append(packet)

    def record_algo_runtime(self, ms: float) -> None:
        self._algo_runtime_ms += ms

    def compute(
        self,
        algorithm: str,
        graph_V: int,
        graph_E: int,
        density: float,
        wall_time_s: float,
    ) -> RunMetrics:
        delivered = [p for p in self._packets if p.status == PacketStatus.DELIVERED]
        dropped   = [p for p in self._packets if p.status == PacketStatus.DROPPED]
        latencies = [p.latency for p in delivered if p.latency is not None]
        costs     = [p.path_cost for p in delivered]
        hops      = [p.hops for p in delivered]
        reroutes  = sum(p.reroutes for p in self._packets)

        n = len(delivered)
        total = len(self._packets)

        return RunMetrics(
            algorithm=algorithm,
            graph_V=graph_V,
            graph_E=graph_E,
            graph_density=density,
            total_packets=total,
            delivered=n,
            dropped=len(dropped),
            reroutes=reroutes,
            avg_latency_s=sum(latencies) / n if n else 0.0,
            max_latency_s=max(latencies) if latencies else 0.0,
            avg_path_cost=sum(costs) / n if n else 0.0,
            avg_hops=sum(hops) / n if n else 0.0,
            throughput_pps=n / wall_time_s if wall_time_s > 0 else 0.0,
            packet_delivery_ratio=n / total if total else 0.0,
            algorithm_runtime_ms=self._algo_runtime_ms,
            simulation_wall_time_s=wall_time_s,
        )

    def per_packet_dicts(self) -> List[dict]:
        return [p.to_dict() for p in self._packets]

    def export_csv(self, path: str) -> None:
        rows = self.per_packet_dicts()
        if not rows:
            return
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    def export_json(self, path: str) -> None:
        with open(path, "w") as f:
            json.dump(self.per_packet_dicts(), f, indent=2)
