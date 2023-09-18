import json
import sys

from csvdiff.cli_parser import parse_args
from csvdiff.diff import compute_diff
from csvdiff.errors import CSVDiffError
from csvdiff.loader import load_csv
from csvdiff.merge import three_way_merge
from csvdiff.patch import apply_patch, validate_patch
from csvdiff.stats import compute_stats, format_summary, stats_to_dict
from csvdiff.utils import format_output


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------

def _run_diff(args) -> int:
    result = compute_diff(args.base, args.delta, args.key)
    sys.stdout.write(format_output(result))
    return 0


def _load_rows(path: str, key: str):
    row_map, ordered_keys, fields = load_csv(path, key)
    return [row_map[k] for k in ordered_keys], ordered_keys, fields


def _run_patch(args) -> int:
    try:
        with open(args.patch_file, "r", encoding="utf-8") as fh:
            diff = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise CSVDiffError(f"Cannot read patch file: {exc}") from exc

    validation_errors = validate_patch(diff)
    if validation_errors:
        for msg in validation_errors:
            sys.stderr.write(f"csvdiff: error: {msg}\n")
        return 1

    base_rows, _, _ = _load_rows(args.base, args.key)
    strategy = getattr(args, "conflict_strategy", "error")
    patch_result = apply_patch(base_rows, diff, args.key, conflict_strategy=strategy)

    output = {
        "rows": patch_result.rows,
        "applied": patch_result.applied,
        "skipped": patch_result.skipped,
    }
    sys.stdout.write(format_output(output))
    return 0


def _run_stats(args) -> int:
    diff_result = compute_diff(args.base, args.delta, args.key)
    _, base_keys, _ = load_csv(args.base, args.key)
    stats = compute_stats(diff_result, base_row_count=len(base_keys))
    if getattr(args, "json_output", False):
        sys.stdout.write(format_output(stats_to_dict(stats)))
    else:
        sys.stdout.write(format_summary(stats) + "\n")
    return 0


def _run_merge(args) -> int:
    base_rows, _, _ = _load_rows(args.base, args.key)
    ours_rows, _, _ = _load_rows(args.ours, args.key)
    theirs_rows, _, _ = _load_rows(args.theirs, args.key)

    strategy = getattr(args, "conflict_strategy", "error")
    merge_result = three_way_merge(
        base_rows, ours_rows, theirs_rows, args.key,
        conflict_strategy=strategy,
    )

    output = {
        "rows": merge_result.rows,
        "conflicts": merge_result.conflict_count,
    }
    sys.stdout.write(format_output(output))
    return 0


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    try:
        args = parse_args()
        command = getattr(args, "command", None)

        if command == "patch":
            rc = _run_patch(args)
        elif command == "stats":
            rc = _run_stats(args)
        elif command == "merge":
            rc = _run_merge(args)
        else:
            rc = _run_diff(args)

        sys.exit(rc)

    except CSVDiffError as exc:
        sys.stderr.write(f"csvdiff: error: {exc}\n")
        sys.exit(1)
    except Exception as exc:
        sys.stderr.write(f"csvdiff: error: {exc}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
