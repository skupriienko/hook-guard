"""hook_guard: Silent Truncation Defense & 8k Character Ceiling Protector."""

from hook_guard.guard import (
    MAX_HOOK_OUTPUT_CHARS,
    WARNING_THRESHOLD_CHARS,
    GuardResult,
    HookGuard,
    enforce_hook_budget,
)

__version__ = "1.1.1"

__all__ = [
    "MAX_HOOK_OUTPUT_CHARS",
    "WARNING_THRESHOLD_CHARS",
    "GuardResult",
    "HookGuard",
    "__version__",
    "enforce_hook_budget",
]
