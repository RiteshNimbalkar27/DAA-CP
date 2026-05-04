"""
simulation/simulator.py
=======================
Event-driven simulation engine for the Network Packet Routing Simulator.

Workflow
--------
1. Load Network topology
2. Schedule packets and events on a timeline
3. For each timestep:
   a. Process events (link failures, congestion)
   b. Route each pending packet using selected algorithm
   c. Record per-packet metrics
4. Return aggregate RunMetrics
"""
from __future__ import annotations

import heapq
import time
from typing import List, Optional, Type

from ..algorithms.base import RoutingAlgorithm
from ..core.network import Network
from ..core.packet import Packet, PacketStatus
from .events import EventType, SimEvent
from .metrics import MetricsCollector, RunMetrics


class Simulator:
    """
    Main simulation engine.

    Parameters
    ----------
    network   : Network instance (wraps Graph + live link state)
    algorithm : RoutingAlgorithm subclass instance
    """

    def __init__(self, network: Network, algorithm: RoutingAlgorithm) -> None:
        self.network = network
        self.algorithm = algorithm
        self._event_heap: List[SimEvent] = []
        self._packets: List[Packet] = []
        self._next_pid: int = 0

    # ------------------------------------------------------------------
    # Scheduling API
    # ------------------------------------------------------------------

    def add_packet(
        self,
        source: int,
        destination: int,
        timestep: int = 0,
        payload: str = "",
    ) -> Packet:
        """Schedule a packet for injection at `timestep`."""
        p = Packet(
            packet_id=self._next_pid,
            source=source,
            destination=destination,
            payload=payload,
            algorithm=self.algorithm.name,
        )
        self._next_pid += 1
        self._packets.append(p)
        heapq.heappush(
            self._event_heap,
            SimEvent(
                timestep=timestep,
                event_type=EventType.PACKET_INJECT,
                packet_id=p.packet_id,
            ),
        )
        return p

    def schedule_link_failure(self, u: int, v: int, timestep: int) -> None:
        heapq.heappush(
            self._event_heap,
            SimEvent(timestep=timestep, event_type=EventType.LINK_FAILURE, edge=(u, v)),
        )

    def schedule_link_restore(self, u: int, v: int, timestep: int) -> None:
        heapq.heappush(
            self._event_heap,
            SimEvent(timestep=timestep, event_type=EventType.LINK_RESTORE, edge=(u, v)),
        )

    def schedule_congestion(
        self, u: int, v: int, extra_weight: float, timestep: int
    ) -> None:
        heapq.heappush(
            self._event_heap,
            SimEvent(
                timestep=timestep,
                event_type=EventType.CONGESTION,
                edge=(u, v),
                extra_weight=extra_weight,
            ),
        )

    # ------------------------------------------------------------------
    # Run
    # ------------------------------------------------------------------

    def run(self, verbose: bool = False) -> RunMetrics:
        """
        Execute all scheduled events and route all packets.

        Returns
        -------
        RunMetrics with aggregate performance statistics.
        """
        collector = MetricsCollector()
        sim_start = time.perf_counter()
        pid_map = {p.packet_id: p for p in self._packets}

        current_step = 0
        while self._event_heap:
            event = heapq.heappop(self._event_heap)
            current_step = event.timestep

            if event.event_type == EventType.LINK_FAILURE:
                u, v = event.edge
                self.network.fail_link(u, v)
                if verbose:
                    print(f"[t={current_step}] LINK FAILURE: {u} → {v}")

            elif event.event_type == EventType.LINK_RESTORE:
                u, v = event.edge
                self.network.restore_link(u, v)
                if verbose:
                    print(f"[t={current_step}] LINK RESTORED: {u} → {v}")

            elif event.event_type == EventType.CONGESTION:
                u, v = event.edge
                self.network.set_congestion(u, v, event.extra_weight)
                if verbose:
                    print(f"[t={current_step}] CONGESTION on {u}→{v}: +{event.extra_weight}")

            elif event.event_type == EventType.PACKET_INJECT:
                packet = pid_map[event.packet_id]
                packet.status = PacketStatus.IN_TRANSIT
                self._route_packet(packet, collector, verbose, current_step)

        wall_time = time.perf_counter() - sim_start
        g = self.network.graph
        metrics = collector.compute(
            algorithm=self.algorithm.name,
            graph_V=g.num_nodes(),
            graph_E=g.num_edges(),
            density=g.density(),
            wall_time_s=wall_time,
        )
        return metrics

    def _route_packet(
        self,
        packet: Packet,
        collector: MetricsCollector,
        verbose: bool,
        timestep: int,
    ) -> None:
        """Route a single packet using the current live graph."""
        live_g = self.network.live_graph()
        try:
            result = self.algorithm.compute(
                live_g, source=packet.source, destination=packet.destination
            )
            collector.record_algo_runtime(result.runtime_ms)

            if result.negative_cycle:
                packet.mark_dropped("negative_cycle")
            elif not result.reachable:
                packet.mark_dropped("unreachable")
            else:
                packet.mark_delivered(result.path, result.cost)
                if verbose:
                    print(
                        f"[t={timestep}] Packet {packet.packet_id}: "
                        f"{packet.source}→{packet.destination} "
                        f"path={result.path} cost={result.cost:.3f}"
                    )
        except Exception as exc:
            packet.mark_dropped(str(exc))
            if verbose:
                print(f"[t={timestep}] Packet {packet.packet_id} DROPPED: {exc}")

        collector.record_packet(packet)
