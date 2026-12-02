"""CLI interface for hook-guard."""

from __future__ import annotations

import argparse
import json
import sys

from hook_guard.guard import MAX_HOOK_OUTPUT_CHARS, HookGuard, enforce_hook_budget
from hook_guard.rust_core import find_rust_binary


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
    parser.add_argument(
        "--check",
        action="store_true",
        help="Run self-diagnostic check and exit",
    )
    parser.add_argument("file", nargs="?", help="File to guard (reads from stdin if omitted)")

    args = parser.parse_args()

    if args.check:
        guard = HookGuard(max_chars=args.ceiling)
        probe = guard.pipe("A" * (args.ceiling + 100), critical_prefix=args.prefix)
        status = {
            "ok": probe.truncated and probe.final_length <= args.ceiling,
            "ceiling": args.ceiling,
            "rust_binary": find_rust_binary(),
        }
        print(json.dumps(status))
        sys.exit(0 if status["ok"] else 1)

    if args.file:
        with open(args.file, encoding="utf-8", errors="ignore") as f:
            content = f.read()
    else:
        content = sys.stdin.read()

    sanitized, _was_truncated = enforce_hook_budget(
        content,
        max_chars=args.ceiling,
        critical_prefix=args.prefix,
    )

    sys.stdout.write(sanitized)
    sys.exit(0)


if __name__ == "__main__":
    main()
