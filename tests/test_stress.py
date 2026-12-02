import time
from pathlib import Path

from hook_guard.guard import MAX_HOOK_OUTPUT_CHARS, enforce_hook_budget


def test_stress_hook_guard() -> None:
    # 1,000,000 chars payload
    huge_text = "A" * 1_000_000
    prefix = "[CRITICAL_GATE_0_INVARIANT]"

    t0 = time.perf_counter()
    sanitized, was_truncated = enforce_hook_budget(huge_text, critical_prefix=prefix)
    duration = time.perf_counter() - t0

    assert was_truncated is True
    assert len(sanitized) <= MAX_HOOK_OUTPUT_CHARS
    assert prefix in sanitized
    in_mutmut = Path(__file__).resolve().parent.parent.name == "mutants"
    ceiling = 0.5 if in_mutmut else 0.05
    assert duration < ceiling, f"Guarding 1M chars took {duration}s (expected <{ceiling}s)"
