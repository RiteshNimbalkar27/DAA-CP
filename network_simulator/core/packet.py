"""
core/packet.py
==============
Data model for a network packet.  Tracks routing metadata collected
during simulation.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional


class PacketStatus(Enum):
    PENDING = auto()      # not yet injected
    IN_TRANSIT = auto()   # currently moving through network
    DELIVERED = auto()    # reached destination
    DROPPED = auto()      # no route found / link failure


@dataclass
class Packet:
    """Represents a single network packet."""
    packet_id: int
    source: int
    destination: int
    payload: str = ""

    # Routing metadata — populated during simulation
    status: PacketStatus = PacketStatus.PENDING
    path: List[int] = field(default_factory=list)
    hops: int = 0
    path_cost: float = 0.0
    algorithm: str = ""

    # Timing
    inject_time: float = field(default_factory=time.time)
    deliver_time: Optional[float] = None

    # Re-routing events (link failure triggered)
    reroutes: int = 0

    @property
    def latency(self) -> Optional[float]:
        """Wall-clock delivery time in seconds, or None if not delivered."""
        if self.deliver_time is not None:
            return self.deliver_time - self.inject_time
        return None

    def mark_delivered(self, path: List[int], cost: float) -> None:
        self.path = path
        self.hops = len(path) - 1
        self.path_cost = cost
        self.status = PacketStatus.DELIVERED
        self.deliver_time = time.time()

    def mark_dropped(self, reason: str = "") -> None:
        self.status = PacketStatus.DROPPED
        self.deliver_time = time.time()
        self.payload = reason

    def to_dict(self) -> dict:
        return {
            "packet_id": self.packet_id,
            "source": self.source,
            "destination": self.destination,
            "status": self.status.name,
            "algorithm": self.algorithm,
            "path": self.path,
            "hops": self.hops,
            "path_cost": self.path_cost,
            "latency_s": self.latency,
            "reroutes": self.reroutes,
        }

    def __repr__(self) -> str:
        return (
            f"Packet(id={self.packet_id}, "
            f"{self.source}→{self.destination}, "
            f"status={self.status.name})"
        )
