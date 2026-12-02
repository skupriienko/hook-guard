"""hook_guard — Silent Truncation Defense for AI Agent Hooks."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any

from hook_guard.rust_core import pipe_guard_fast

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
        if max_chars < 1:
            raise ValueError("max_chars must be >= 1")
        self.max_chars = max_chars
        self.warn_chars = warn_chars

    def pipe(self, text: str, critical_prefix: str = "") -> GuardResult:
        """Ensures text payload stays safely below the platform's silent truncation limit."""
        outcome = pipe_guard_fast(text, max_chars=self.max_chars, critical_prefix=critical_prefix)
        return GuardResult(
            text=str(outcome["text"]),
            truncated=bool(outcome["truncated"]),
            original_length=int(outcome["original_length"]),
            final_length=int(outcome["final_length"]),
            digest=str(outcome["digest"]),
        )

    def stream(self, chunks: Iterable[str], critical_prefix: str = "") -> Iterator[str]:
        """Streams text chunks while strictly honoring critical_prefix and max_chars."""
        trailer = f"\n[HOOK_GUARD: Stream capped at {self.max_chars} chars]"
        if len(trailer) > self.max_chars:
            trailer = trailer[: self.max_chars]

        emitted = 0
        prefix_clean = critical_prefix.strip()
        if prefix_clean:
            prefix_cap = max(0, self.max_chars - len(trailer) - 1)
            if prefix_cap > 0:
                header = f"{prefix_clean[:prefix_cap]}\n"
                emitted += len(header)
                yield header

        tail_limit = max(0, self.max_chars - len(trailer))
        tail_buffer: list[str] = []
        tail_len = 0
        truncated = False

        for chunk in chunks:
            if not chunk:
                continue
            if emitted + tail_len + len(chunk) <= tail_limit:
                # Flush any buffered tail if we are still below safe_body_cap
                if tail_buffer:
                    flushed = "".join(tail_buffer)
                    tail_buffer.clear()
                    tail_len = 0
                    emitted += len(flushed)
                    yield flushed
                emitted += len(chunk)
                yield chunk
            elif emitted + tail_len + len(chunk) <= self.max_chars:
                tail_buffer.append(chunk)
                tail_len += len(chunk)
            else:
                # Exceeds max_chars: emit up to safe_body_cap total body, then trailer
                combined_tail = "".join(tail_buffer) + chunk
                tail_buffer.clear()
                tail_len = 0
                remaining_for_body = max(0, self.max_chars - len(trailer) - emitted)
                if remaining_for_body > 0:
                    piece = combined_tail[:remaining_for_body]
                    emitted += len(piece)
                    yield piece
                if trailer:
                    yield trailer
                truncated = True
                break

        if not truncated and tail_buffer:
            yield "".join(tail_buffer)

    def sanitize_steps(self, steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Sanitizes injectSteps arrays to ensure json.dumps(result) <= max_chars."""
        notice: dict[str, Any] = {
            "type": "USER_INPUT",
            "content": (
                f"[HOOK_GUARD: Dropped further steps to remain within "
                f"{self.max_chars} chars safety limit.]"
            ),
        }
        notice_len = len(json.dumps(notice, ensure_ascii=False))
        safe_steps: list[dict[str, Any]] = []

        # Account for outer JSON array brackets "[]" (2 chars) and ", " separators (2 chars)
        current_chars = 2
        for idx, step in enumerate(steps):
            step_str = json.dumps(step, ensure_ascii=False)
            sep_len = 2 if safe_steps else 0
            reserve_notice = (2 + notice_len) if idx < len(steps) - 1 else 0
            if current_chars + sep_len + len(step_str) + reserve_notice <= self.max_chars:
                safe_steps.append(step)
                current_chars += sep_len + len(step_str)
            else:
                sep_notice = 2 if safe_steps else 0
                if current_chars + sep_notice + notice_len <= self.max_chars:
                    safe_steps.append(notice)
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
