"""
simulation/events.py
====================
Event types injected into the simulation timeline.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, Tuple


class EventType(Enum):
    LINK_FAILURE = auto()
    LINK_RESTORE = auto()
    CONGESTION = auto()
    PACKET_INJECT = auto()


@dataclass
class SimEvent:
    """A scheduled simulation event."""
    timestep: int
    event_type: EventType
    edge: Optional[Tuple[int, int]] = None      # (u, v)
    extra_weight: float = 0.0                   # for CONGESTION events
    packet_id: Optional[int] = None             # for PACKET_INJECT

    def __lt__(self, other: "SimEvent") -> bool:
        return self.timestep < other.timestep
