"""Row normalization helpers for csvdiff."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from csvdiff.errors import NormalizationError

_KNOWN_OPTIONS = frozenset(
    {
        "trim_whitespace",
        "lowercase_fields",
        "normalize_line_endings",
        "parse_numbers",
        "collapse_whitespace",
    }
)

DEFAULT_OPTIONS: Dict[str, bool] = {
    "trim_whitespace": True,
    "lowercase_fields": False,
    "normalize_line_endings": True,
    "parse_numbers": False,
    "collapse_whitespace": False,
}

_MULTI_SPACE_RE = re.compile(r"[ \t]+")


def normalize_line_endings(text: str) -> str:
    """Convert CRLF and old Mac CR line endings to LF."""
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")
    return text


def try_parse_number(value: str) -> str:
    """
    Try to coerce *value* to a canonical numeric string.

    Integers are returned without trailing zeros; floats are formatted
    with ``%g`` so that ``1.0`` becomes ``"1"`` and ``3.14`` stays ``"3.14"``.
    Non-numeric strings are returned unchanged.
    """
    stripped = value.strip()
    if not stripped:
        return value
    try:
        return str(int(stripped))
    except ValueError:
        pass
    try:
        float_val = float(stripped)
        return f"{float_val:g}"
    except ValueError:
        pass
    return value


def normalize_row(row: Dict[str, Any], options: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
    """
    Normalize a single CSV row dict according to *options*.

    Returns a new dict; the original is not mutated.  Raises
    :class:`~csvdiff.errors.NormalizationError` for unknown option keys.
    """
    opts: Dict[str, bool] = {**DEFAULT_OPTIONS, **(options or {})}

    unknown = set(opts) - _KNOWN_OPTIONS
    if unknown:
        raise NormalizationError(
            f"Unknown normalization option(s): {', '.join(sorted(unknown))}"
        )

    result: Dict[str, Any] = {}
    for field_name, value in row.items():
        out_field = field_name.lower() if opts["lowercase_fields"] else field_name

        if isinstance(value, str):
            if opts["normalize_line_endings"]:
                value = normalize_line_endings(value)
            if opts["trim_whitespace"]:
                value = value.strip()
            if opts["collapse_whitespace"]:
                value = _MULTI_SPACE_RE.sub(" ", value).strip()
            if opts["parse_numbers"]:
                value = try_parse_number(value)

        result[out_field] = value
    return result


def normalize_rows(
    rows: List[Dict[str, Any]], options: Optional[Dict[str, bool]] = None
) -> List[Dict[str, Any]]:
    """Apply :func:`normalize_row` to every row in *rows*."""
    return [normalize_row(row, options) for row in rows]


def validate_options(options: Dict[str, Any]) -> List[str]:
    """
    Check *options* for unknown keys.

    Returns a (possibly empty) list of human-readable error strings.
    """
    unknown = set(options) - _KNOWN_OPTIONS
    if unknown:
        return [f"Unknown normalization option: '{k}'" for k in sorted(unknown)]
    return []
