"""CLI interface for hook-guard."""

import argparse
import sys

from hook_guard.guard import MAX_HOOK_OUTPUT_CHARS, enforce_hook_budget


def main() -> None:
    parser = argparse.ArgumentParser(
        description="hook-guard: Silent Truncation Defense for AI Agent Hooks & CLI Outputs"
    )
    parser.add_argument(
        "--ceiling",
        type=int,
        default=MAX_HOOK_OUTPUT_CHARS,
        help="Max characters limit (default: 8000)",
    )
    parser.add_argument("--prefix", default="", help="Critical prefix to preserve at all costs")
    parser.add_argument("file", nargs="?", help="File to guard (reads from stdin if omitted)")

    args = parser.parse_args()

    if args.file:
        with open(args.file, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
    else:
        content = sys.stdin.read()

    sanitized, was_truncated = enforce_hook_budget(
        content,
        max_chars=args.ceiling,
        critical_prefix=args.prefix,
    )

    sys.stdout.write(sanitized)
    if was_truncated:
        sys.exit(0)


if __name__ == "__main__":
    main()
