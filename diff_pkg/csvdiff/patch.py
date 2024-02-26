"""Apply a csvdiff patch back to a base CSV dataset."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from csvdiff.errors import PatchError


@dataclass
class PatchConflict:
    """Describes a single field-level conflict encountered during patching."""

    key: str
    field: str
    expected_from: str
    actual_value: str
    patch_to: str

    def __str__(self) -> str:
        return (
            f"key='{self.key}' field='{self.field}': "
            f"expected '{self.expected_from}', got '{self.actual_value}', "
            f"patch wanted '{self.patch_to}'"
        )


@dataclass
class PatchResult:
    """Summary of an :func:`apply_patch` run."""

    applied: int = 0
    skipped: int = 0
    conflicts: List[PatchConflict] = field(default_factory=list)
    rows: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def has_conflicts(self) -> bool:
        return bool(self.conflicts)

    def conflict_summary(self) -> str:
        if not self.conflicts:
            return "No conflicts."
        lines = [f"{len(self.conflicts)} conflict(s):"]
        for c in self.conflicts:
            lines.append(f"  {c}")
        return "\n".join(lines)


def validate_patch(diff: Dict[str, Any]) -> List[str]:
    """
    Validate the structure of *diff*.

    Returns a (possibly empty) list of human-readable error strings.
    """
    errors: List[str] = []
    if not isinstance(diff, dict):
        errors.append("patch must be a JSON object")
        return errors
    for required_key in ("added", "removed", "modified"):
        if required_key not in diff:
            errors.append(f"missing required key '{required_key}'")
    if "added" in diff and not isinstance(diff["added"], list):
        errors.append("'added' must be a list")
    if "removed" in diff and not isinstance(diff["removed"], list):
        errors.append("'removed' must be a list")
    if "modified" in diff and not isinstance(diff["modified"], dict):
        errors.append("'modified' must be a dict")
    return errors


def apply_patch(
    base_rows: List[Dict[str, Any]],
    diff: Dict[str, Any],
    key_col: str,
    conflict_strategy: str = "error",
) -> PatchResult:
    """
    Apply *diff* to *base_rows* and return a :class:`PatchResult`.

    Parameters
    ----------
    base_rows:
        Original rows (list of dicts) from the base CSV.
    diff:
        Diff dict with keys ``"added"``, ``"removed"``, ``"modified"``
        as produced by :func:`csvdiff.diff.compute_diff`.
    key_col:
        Name of the primary-key column.
    conflict_strategy:
        One of ``"error"`` (default) — raise :class:`~csvdiff.errors.PatchError`
        on the first conflict; ``"skip"`` — keep the original row and record
        the conflict; ``"force"`` — apply the patch value regardless of the
        current value.
    """
    if conflict_strategy not in ("error", "skip", "force"):
        raise PatchError(f"Unknown conflict strategy: '{conflict_strategy}'")

    added: List[Dict[str, Any]] = diff.get("added", [])
    removed: List[Dict[str, Any]] = diff.get("removed", [])
    modified: Dict[str, Any] = diff.get("modified", {})

    removed_keys = {row[key_col] for row in removed if key_col in row}
    added_map: Dict[str, Dict[str, Any]] = {
        row[key_col]: row for row in added if key_col in row
    }

    result_rows: List[Dict[str, Any]] = []
    applied = 0
    skipped = 0
    all_conflicts: List[PatchConflict] = []

    for row in base_rows:
        k = row.get(key_col, "")

        if k in removed_keys:
            applied += 1
            continue

        if k in modified:
            new_row = dict(row)
            row_changes: Dict[str, Any] = modified[k]
            row_conflicts: List[PatchConflict] = []

            for fname, change in row_changes.items():
                expected_from = change.get("from", "")
                patch_to = change.get("to", "")
                actual = new_row.get(fname, "")

                if actual != expected_from:
                    conflict = PatchConflict(
                        key=k,
                        field=fname,
                        expected_from=expected_from,
                        actual_value=actual,
                        patch_to=patch_to,
                    )
                    row_conflicts.append(conflict)
                else:
                    new_row[fname] = patch_to

            if row_conflicts:
                all_conflicts.extend(row_conflicts)
                if conflict_strategy == "error":
                    c = row_conflicts[0]
                    raise PatchError(
                        f"expected '{c.expected_from}' but got '{c.actual_value}' "
                        f"for field '{c.field}'",
                        key=k,
                    )
                elif conflict_strategy == "skip":
                    skipped += 1
                    result_rows.append(row)
                    continue
                else:
                    for fname, change in row_changes.items():
                        new_row[fname] = change.get("to", "")

            result_rows.append(new_row)
            applied += 1
        else:
            result_rows.append(row)

    for k, new_row in added_map.items():
        result_rows.append(new_row)
        applied += 1

    return PatchResult(
        applied=applied,
        skipped=skipped,
        conflicts=all_conflicts,
        rows=result_rows,
    )
