"""
io/exporter.py
==============
Export simulation results to CSV / JSON.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

from ..simulation.metrics import RunMetrics


def export_run_metrics_csv(metrics_list: List[RunMetrics], path: str) -> None:
    """Write a list of RunMetrics objects to a CSV file."""
    if not metrics_list:
        return
    rows = [m.to_dict() for m in metrics_list]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Exported {len(rows)} run metrics -> {path}")


def export_run_metrics_json(metrics_list: List[RunMetrics], path: str) -> None:
    """Write a list of RunMetrics objects to a JSON file."""
    with open(path, "w") as f:
        json.dump([m.to_dict() for m in metrics_list], f, indent=2)
    print(f"Exported {len(metrics_list)} run metrics -> {path}")
