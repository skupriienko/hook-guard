"""hook_guard — Silent Truncation Defense for AI Agent Hooks."""
from __future__ import annotations

import hashlib
import sys
from typing import Tuple

MAX_HOOK_OUTPUT_CHARS = 8000
WARNING_THRESHOLD_CHARS = 7000

def enforce_hook_budget(
    text: str,
    max_chars: int = MAX_HOOK_OUTPUT_CHARS,
    critical_prefix: str = "",
) -> Tuple[str, bool]:
    """Ensures hook output stays strictly below the platform's silent truncation limit (8,000 chars)."""
    total_len = len(text)
    if total_len <= max_chars:
        return text, False

    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    budget_remaining = max_chars - len(critical_prefix) - 300
    pruned_body = text[: max(100, budget_remaining)]

    warning = (
        f"\n\n⚠️ [HOOK_GUARD_ACTIVE]: Output was {total_len} chars, exceeding safety ceiling "
        f"of {max_chars} chars. Pruned safely to avoid platform silent truncation (sha256:{digest})."
    )

    result = f"{critical_prefix}\n{pruned_body}{warning}" if critical_prefix else f"{pruned_body}{warning}"
    return result, True
