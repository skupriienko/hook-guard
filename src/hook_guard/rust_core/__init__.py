"""Pure safe Rust core bridge with 1:1 Python fallback for hook_guard."""

from .fallback import pipe_guard_py
from .worker import find_rust_binary, pipe_guard_fast

__all__ = ["find_rust_binary", "pipe_guard_fast", "pipe_guard_py"]
