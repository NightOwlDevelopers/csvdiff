"""Diff statistics computation and formatting."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class DiffStats:
    """Aggregated statistics for a single diff result."""

    added_count: int = 0
    removed_count: int = 0
    modified_count: int = 0
    unchanged_count: int = 0
    total_rows: int = 0
    modified_cells: int = 0

    @property
    def changed_count(self) -> int:
        """Number of rows that were added, removed, or modified."""
        return self.added_count + self.removed_count + self.modified_count

    @property
    def change_ratio(self) -> float:
        """Fraction of total rows that changed (0.0–1.0)."""
        if self.total_rows == 0:
            return 0.0
        return self.changed_count / self.total_rows

    def __str__(self) -> str:  # pragma: no cover
        return format_summary(self)


def compute_stats(diff: Dict[str, Any], base_row_count: int = 0) -> DiffStats:
    """
    Derive :class:`DiffStats` from a *diff* result dict.

    *base_row_count* is the number of rows in the **base** CSV; when provided
    it allows computing ``unchanged_count`` and a more accurate ``total_rows``.
    """
    added: List[Any] = diff.get("added", [])
    removed: List[Any] = diff.get("removed", [])
    modified: Dict[str, Any] = diff.get("modified", {})

    added_count = len(added)
    removed_count = len(removed)
    modified_count = len(modified)
    modified_cells = sum(len(changes) for changes in modified.values())

    unchanged_count = max(0, base_row_count - removed_count - modified_count)
    total_rows = base_row_count + added_count

    return DiffStats(
        added_count=added_count,
        removed_count=removed_count,
        modified_count=modified_count,
        unchanged_count=unchanged_count,
        total_rows=total_rows,
        modified_cells=modified_cells,
    )


def format_summary(stats: DiffStats) -> str:
    """Return a multi-line human-readable summary of *stats*."""
    pct = f"{stats.change_ratio * 100:.1f}%"
    lines = [
        "Diff summary:",
        f"  Added rows:     {stats.added_count}",
        f"  Removed rows:   {stats.removed_count}",
        f"  Modified rows:  {stats.modified_count}",
        f"  Unchanged rows: {stats.unchanged_count}",
        f"  Total rows:     {stats.total_rows}",
        f"  Modified cells: {stats.modified_cells}",
        f"  Change ratio:   {pct}",
    ]
    return "\n".join(lines)


def stats_to_dict(stats: DiffStats) -> Dict[str, Any]:
    """Serialize *stats* to a plain :class:`dict` suitable for JSON output."""
    return {
        "added_count": stats.added_count,
        "removed_count": stats.removed_count,
        "modified_count": stats.modified_count,
        "unchanged_count": stats.unchanged_count,
        "total_rows": stats.total_rows,
        "modified_cells": stats.modified_cells,
        "changed_count": stats.changed_count,
        "change_ratio": round(stats.change_ratio, 4),
    }


def merge_stats(a: DiffStats, b: DiffStats) -> DiffStats:
    """
    Combine two :class:`DiffStats` objects (e.g. from multiple diff runs).

    Note: ``unchanged_count`` is summed, which may over-count if the same
    rows appear in both operands.
    """
    return DiffStats(
        added_count=a.added_count + b.added_count,
        removed_count=a.removed_count + b.removed_count,
        modified_count=a.modified_count + b.modified_count,
        unchanged_count=a.unchanged_count + b.unchanged_count,
        total_rows=a.total_rows + b.total_rows,
        modified_cells=a.modified_cells + b.modified_cells,
    )
