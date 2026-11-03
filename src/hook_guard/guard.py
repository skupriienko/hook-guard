"""hook_guard — Silent Truncation Defense for AI Agent Hooks."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any

MAX_HOOK_OUTPUT_CHARS = 8000
WARNING_THRESHOLD_CHARS = 7000


@dataclass(frozen=True)
class GuardResult:
    """Outcome of hook output enforcement."""

    text: str
    truncated: bool
    original_length: int
    final_length: int
    digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "truncated": self.truncated,
            "original_length": self.original_length,
            "final_length": self.final_length,
            "digest": self.digest,
        }


class HookGuard:
    """Enforces byte and character safety ceilings on agent hook payloads."""

    def __init__(
        self,
        max_chars: int = MAX_HOOK_OUTPUT_CHARS,
        warn_chars: int = WARNING_THRESHOLD_CHARS,
    ) -> None:
        self.max_chars = max_chars
        self.warn_chars = warn_chars

    def pipe(self, text: str, critical_prefix: str = "") -> GuardResult:
        """Ensures text payload stays safely below the platform's silent truncation limit."""
        total_len = len(text)
        if total_len <= self.max_chars:
            return GuardResult(
                text=text,
                truncated=False,
                original_length=total_len,
                final_length=total_len,
                digest=hashlib.sha256(text.encode("utf-8")).hexdigest()[:12],
            )

        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
        warning = (
            f"\n\n⚠️ [HOOK_GUARD_ACTIVE]: Output was {total_len} chars, truncated to safety ceiling "
            f"(sha256:{digest})."
        )

        prefix_clean = critical_prefix.strip()
        if prefix_clean:
            prefix_clean = prefix_clean[: max(0, self.max_chars - len(warning) - 50)]

        avail_for_body = (
            self.max_chars - len(prefix_clean) - len(warning) - 2
            if prefix_clean
            else self.max_chars - len(warning)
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
            result = combined[: self.max_chars]

        if len(result) > self.max_chars:
            result = result[: self.max_chars]

        return GuardResult(
            text=result,
            truncated=True,
            original_length=total_len,
            final_length=len(result),
            digest=digest,
        )

    def stream(self, chunks: Iterable[str], critical_prefix: str = "") -> Iterator[str]:
        """Streams text chunks while enforcing the ceiling in real time."""
        curr_len = 0
        for chunk in chunks:
            if curr_len + len(chunk) <= self.max_chars:
                curr_len += len(chunk)
                yield chunk
            else:
                remaining_budget = max(0, self.max_chars - curr_len)
                if remaining_budget > 0:
                    yield chunk[:remaining_budget]
                yield (f"\n[HOOK_GUARD: Stream capped at {self.max_chars} chars]")
                break

    def sanitize_steps(self, steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Sanitizes injectSteps arrays to ensure total payload < max_chars."""
        current_chars = 0
        safe_steps = []

        for step in steps:
            step_str = str(step)
            step_len = len(step_str)
            if current_chars + step_len < self.max_chars:
                safe_steps.append(step)
                current_chars += step_len
            else:
                safe_steps.append(
                    {
                        "type": "USER_INPUT",
                        "content": (
                            f"[HOOK_GUARD: Dropped further steps to remain within "
                            f"{self.max_chars} chars safety limit.]"
                        ),
                    }
                )
                break

        return safe_steps


_DEFAULT_GUARD = HookGuard()


def enforce_hook_budget(
    text: str,
    max_chars: int = MAX_HOOK_OUTPUT_CHARS,
    critical_prefix: str = "",
) -> tuple[str, bool]:
    guard = _DEFAULT_GUARD if max_chars == MAX_HOOK_OUTPUT_CHARS else HookGuard(max_chars=max_chars)
    res = guard.pipe(text, critical_prefix=critical_prefix)
    return res.text, res.truncated
