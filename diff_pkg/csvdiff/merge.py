"""Three-way CSV merge."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from csvdiff.errors import MergeConflictError


@dataclass
class MergeConflict:
    """A single unresolved field-level conflict in a three-way merge."""

    key: str
    field: str
    base_value: str
    ours_value: str
    theirs_value: str

    def __str__(self) -> str:
        return (
            f"key='{self.key}' field='{self.field}': "
            f"base='{self.base_value}', "
            f"ours='{self.ours_value}', "
            f"theirs='{self.theirs_value}'"
        )


@dataclass
class MergeResult:
    """Outcome of a :func:`three_way_merge` call."""

    rows: List[Dict[str, Any]] = field(default_factory=list)
    conflicts: List[MergeConflict] = field(default_factory=list)
    merged_count: int = 0
    conflict_count: int = 0

    @property
    def has_conflicts(self) -> bool:
        return self.conflict_count > 0

    def conflict_summary(self) -> str:
        if not self.conflicts:
            return "No merge conflicts."
        lines = [f"{self.conflict_count} conflict(s):"]
        for c in self.conflicts:
            lines.append(f"  {c}")
        return "\n".join(lines)


def _ordered_unique_keys(rows: List[Dict[str, Any]], key_col: str) -> List[str]:
    seen: set = set()
    result: List[str] = []
    for row in rows:
        k = row.get(key_col)
        if k is not None and k not in seen:
            seen.add(k)
            result.append(k)
    return result


def three_way_merge(
    base: List[Dict[str, Any]],
    ours: List[Dict[str, Any]],
    theirs: List[Dict[str, Any]],
    key_col: str,
    conflict_strategy: str = "error",
) -> MergeResult:
    """
    Perform a three-way merge of CSV rows.

    The algorithm follows the classic three-way merge rule:

    * If only *ours* changed a field relative to *base*, use *ours*.
    * If only *theirs* changed a field relative to *base*, use *theirs*.
    * If both changed the field **to the same value**, there is no conflict.
    * If both changed the field **to different values**, it is a conflict.

    Parameters
    ----------
    base, ours, theirs:
        Lists of row dicts representing the three versions of the CSV.
    key_col:
        Name of the primary-key column.
    conflict_strategy:
        One of ``"error"`` (default), ``"ours_wins"``, or ``"theirs_wins"``.
    """
    if conflict_strategy not in ("error", "ours_wins", "theirs_wins"):
        raise MergeConflictError(
            f"Unknown conflict strategy: '{conflict_strategy}'"
        )

    base_map: Dict[str, Dict[str, Any]] = {
        row[key_col]: row for row in base if key_col in row
    }
    ours_map: Dict[str, Dict[str, Any]] = {
        row[key_col]: row for row in ours if key_col in row
    }
    theirs_map: Dict[str, Dict[str, Any]] = {
        row[key_col]: row for row in theirs if key_col in row
    }

    all_keys = _ordered_unique_keys(base + ours + theirs, key_col)

    result = MergeResult()

    for k in all_keys:
        in_ours = k in ours_map
        in_theirs = k in theirs_map

        if not in_ours and not in_theirs:
            continue

        if in_ours and not in_theirs:
            result.rows.append(ours_map[k])
            result.merged_count += 1
            continue

        if in_theirs and not in_ours:
            result.rows.append(theirs_map[k])
            result.merged_count += 1
            continue

        base_row = base_map.get(k, {})
        ours_row = ours_map[k]
        theirs_row = theirs_map[k]

        all_fields = (
            set(base_row.keys()) | set(ours_row.keys()) | set(theirs_row.keys())
        )
        merged_row: Dict[str, Any] = {}
        row_conflicts: List[MergeConflict] = []

        for f in sorted(all_fields):
            base_val = str(base_row.get(f, ""))
            ours_val = str(ours_row.get(f, ""))
            theirs_val = str(theirs_row.get(f, ""))

            ours_changed = ours_val != base_val
            theirs_changed = theirs_val != base_val

            if not ours_changed and not theirs_changed:
                merged_row[f] = base_val
            elif ours_changed and not theirs_changed:
                merged_row[f] = ours_val
            elif not ours_changed and theirs_changed:
                merged_row[f] = theirs_val
            elif ours_val == theirs_val:
                merged_row[f] = ours_val
            else:
                conflict = MergeConflict(
                    key=k,
                    field=f,
                    base_value=base_val,
                    ours_value=ours_val,
                    theirs_value=theirs_val,
                )
                row_conflicts.append(conflict)

                if conflict_strategy == "error":
                    raise MergeConflictError(
                        f"ours='{ours_val}', theirs='{theirs_val}', "
                        f"base='{base_val}'",
                        key=k,
                        field=f,
                    )
                elif conflict_strategy == "ours_wins":
                    merged_row[f] = ours_val
                else:
                    merged_row[f] = theirs_val

        if row_conflicts:
            result.conflicts.extend(row_conflicts)
            result.conflict_count += len(row_conflicts)

        result.rows.append(merged_row)
        result.merged_count += 1

    return result
