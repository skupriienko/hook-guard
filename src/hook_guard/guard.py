"""hook_guard — Silent Truncation Defense for AI Agent Hooks."""

from __future__ import annotations

import hashlib

MAX_HOOK_OUTPUT_CHARS = 8000
WARNING_THRESHOLD_CHARS = 7000


def enforce_hook_budget(
    text: str,
    max_chars: int = MAX_HOOK_OUTPUT_CHARS,
    critical_prefix: str = "",
) -> tuple[str, bool]:
    """Ensures hook output stays strictly below the platform's silent truncation limit (default 8,000 chars).

    Guarantees len(result) <= max_chars under all conditions, preventing buffer overflows.
    """
    total_len = len(text)
    if total_len <= max_chars:
        return text, False

    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    warning = (
        f"\n\n⚠️ [HOOK_GUARD_ACTIVE]: Output was {total_len} chars, truncated to safety ceiling "
        f"(sha256:{digest})."
    )

    # Calculate safe prefix and body allocation
    prefix_clean = critical_prefix.strip()
    if prefix_clean:
        prefix_clean = prefix_clean[: max(0, max_chars - len(warning) - 50)]

    avail_for_body = max_chars - len(prefix_clean) - len(warning) - 2
    if avail_for_body > 20:
        pruned_body = text[:avail_for_body]
        result = (
            f"{prefix_clean}\n{pruned_body}{warning}" if prefix_clean else f"{pruned_body}{warning}"
        )
    else:
        # Extreme constraint: prioritize warning and prefix
        combined = f"{prefix_clean}\n{warning}" if prefix_clean else warning
        result = combined[:max_chars]

    # Hard ceiling invariant check
    if len(result) > max_chars:
        result = result[:max_chars]

    return result, True
