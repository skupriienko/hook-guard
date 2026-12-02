"""Edge cases and benchmark: 1,000,000-character payload guarding latency."""

from __future__ import annotations

import time

from hook_guard import MAX_HOOK_OUTPUT_CHARS, enforce_hook_budget


def main() -> None:
    huge = "A" * 1_000_000
    t0 = time.perf_counter()
    sanitized, truncated = enforce_hook_budget(
        huge,
        max_chars=MAX_HOOK_OUTPUT_CHARS,
        critical_prefix="[CRITICAL_GATE_0_INVARIANT]",
    )
    elapsed = time.perf_counter() - t0
    print(
        f"Guarded 1,000,000 chars in {elapsed:.4f}s "
        f"(truncated={truncated}, final_len={len(sanitized)})"
    )


if __name__ == "__main__":
    main()
