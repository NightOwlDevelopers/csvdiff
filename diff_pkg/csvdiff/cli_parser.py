import argparse
from csvdiff.config import APP_NAME, APP_DESC


def _add_key_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument("-k", "--key", required=True, help="Primary key column name")


def _add_base_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument("-b", "--base", required=True, help="Base CSV file path")


def _add_delta_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument("-d", "--delta", required=True, help="Delta CSV file path")


def _build_diff_subparser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("diff", help="Compute the diff between two CSV files")
    _add_base_arg(p)
    _add_delta_arg(p)
    _add_key_arg(p)
    p.add_argument(
        "--ignore-whitespace",
        action="store_true",
        default=False,
        help="Ignore leading/trailing whitespace when comparing values",
    )


def _build_patch_subparser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("patch", help="Apply a diff patch to a base CSV file")
    _add_base_arg(p)
    _add_key_arg(p)
    p.add_argument(
        "-p",
        "--patch-file",
        required=True,
        help="Path to the diff JSON patch file",
    )
    p.add_argument(
        "--conflict-strategy",
        choices=["error", "skip", "force"],
        default="error",
        help="How to handle patch conflicts (default: error)",
    )


def _build_stats_subparser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("stats", help="Show statistics for a diff")
    _add_base_arg(p)
    _add_delta_arg(p)
    _add_key_arg(p)
    p.add_argument(
        "--json",
        dest="json_output",
        action="store_true",
        default=False,
        help="Output statistics as JSON instead of human-readable text",
    )


def _build_merge_subparser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("merge", help="Three-way merge of CSV files")
    _add_base_arg(p)
    _add_key_arg(p)
    p.add_argument("--ours", required=True, help="Our version CSV file path")
    p.add_argument("--theirs", required=True, help="Their version CSV file path")
    p.add_argument(
        "--conflict-strategy",
        choices=["error", "ours_wins", "theirs_wins"],
        default="error",
        help="Conflict resolution strategy (default: error)",
    )


def parse_args(argv=None):
    """
    Parse CLI arguments.

    Supports an optional subcommand (diff / patch / stats / merge).
    When no subcommand is provided the legacy flat interface is used so
    that existing callers remain compatible.
    """
    top = argparse.ArgumentParser(prog=APP_NAME, description=APP_DESC, add_help=True)
    sub = top.add_subparsers(dest="command")

    _build_diff_subparser(sub)
    _build_patch_subparser(sub)
    _build_stats_subparser(sub)
    _build_merge_subparser(sub)

    args, remainder = top.parse_known_args(argv)

    if args.command is None:
        flat = argparse.ArgumentParser(prog=APP_NAME, description=APP_DESC)
        _add_base_arg(flat)
        _add_delta_arg(flat)
        _add_key_arg(flat)
        flat.add_argument(
            "--ignore-whitespace",
            action="store_true",
            default=False,
        )
        return flat.parse_args(argv)

    return args
