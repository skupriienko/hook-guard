"""Quickstart example: guard an oversized hook output with a critical prefix."""

from __future__ import annotations

from hook_guard import HookGuard


def main() -> None:
    guard = HookGuard(max_chars=8000)
    raw = "System status: OK\n" + ("Log entry line\n" * 2000)
    res = guard.pipe(raw, critical_prefix="[CRITICAL: Do not leak bot tokens]")
    print(f"Truncated: {res.truncated}, final_length: {res.final_length}, digest: {res.digest}")


if __name__ == "__main__":
    main()
