"""Pure-Python 1:1 fallback implementation for hook_guard.rust_core."""

from __future__ import annotations

import hashlib
from typing import Any


def pipe_guard_py(text: str, max_chars: int, critical_prefix: str = "") -> dict[str, Any]:
    """Enforce exact max_chars ceiling with critical prefix and SHA-256 digest warning."""
    total_len = len(text)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    if total_len <= max_chars:
        return {
            "text": text,
            "truncated": False,
            "original_length": total_len,
            "final_length": total_len,
            "digest": digest,
        }

    warning = (
        f"\n\n⚠️ [HOOK_GUARD_ACTIVE]: Output was {total_len} chars, truncated to safety ceiling "
        f"(sha256:{digest})."
    )

    prefix_clean = critical_prefix.strip()
    if prefix_clean:
        prefix_clean = prefix_clean[: max(0, max_chars - len(warning) - 50)]

    avail_for_body = (
        max_chars - len(prefix_clean) - len(warning) - 2
        if prefix_clean
        else max_chars - len(warning)
    )

    if avail_for_body > 20:
        pruned_body = text[:avail_for_body]
        result = (
            f"{prefix_clean}\n{pruned_body}{warning}"
            if prefix_clean
            else f"{pruned_body}{warning}"
        )
    else:
        combined = f"{prefix_clean}\n{warning}" if prefix_clean else warning
        result = combined[:max_chars]

    if len(result) > max_chars:
        result = result[:max_chars]

    return {
        "text": result,
        "truncated": True,
        "original_length": total_len,
        "final_length": len(result),
        "digest": digest,
    }
