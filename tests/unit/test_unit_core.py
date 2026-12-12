"""Unit tests for hook_guard core functionality."""

from __future__ import annotations

import json

import pytest

from hook_guard import (
    MAX_HOOK_OUTPUT_CHARS,
    WARNING_THRESHOLD_CHARS,
    GuardResult,
    HookGuard,
    __version__,
    enforce_hook_budget,
)
from hook_guard.rust_core import find_rust_binary, pipe_guard_py


def test_version_and_constants() -> None:
    assert __version__ == "1.1.2"
    assert MAX_HOOK_OUTPUT_CHARS == 8000
    assert WARNING_THRESHOLD_CHARS == 7000


def test_guard_rejects_non_positive_max_chars() -> None:
    with pytest.raises(ValueError, match="max_chars must be >= 1"):
        HookGuard(max_chars=0)


def test_pipe_under_ceiling_is_unmodified() -> None:
    guard = HookGuard(max_chars=100)
    res = guard.pipe("hello world")
    assert isinstance(res, GuardResult)
    assert res.truncated is False
    assert res.text == "hello world"
    assert res.final_length == 11
    assert res.to_dict()["truncated"] is False


def test_pipe_over_ceiling_preserves_prefix_and_digest() -> None:
    guard = HookGuard(max_chars=300)
    res = guard.pipe("X" * 1000, critical_prefix="[CRITICAL: KEEP ME]")
    assert res.truncated is True
    assert res.final_length <= 300
    assert res.text.startswith("[CRITICAL: KEEP ME]")
    assert res.digest in res.text


def test_pipe_rust_python_parity() -> None:
    assert find_rust_binary() is not None
    text = "😀" * 300 + "tail"
    guard = HookGuard(max_chars=250)
    rs = guard.pipe(text, critical_prefix="[PREFIX]")
    py = pipe_guard_py(text, max_chars=250, critical_prefix="[PREFIX]")
    assert rs.text == py["text"]
    assert rs.digest == py["digest"]
    assert rs.final_length == py["final_length"]


def test_stream_under_ceiling_no_trailer() -> None:
    guard = HookGuard(max_chars=200)
    out = "".join(guard.stream(["hello ", "world"]))
    assert out == "hello world"
    assert "HOOK_GUARD" not in out


def test_stream_over_ceiling_strictly_bounded_and_honors_prefix() -> None:
    guard = HookGuard(max_chars=120)
    chunks = ["A" * 40, "B" * 40, "C" * 40, "D" * 40]
    out = "".join(guard.stream(chunks, critical_prefix="[GATE0]"))
    assert len(out) <= 120
    assert out.startswith("[GATE0]\n")
    assert "Stream capped at 120 chars" in out


def test_stream_tiny_ceiling_never_exceeds_max_chars() -> None:
    guard = HookGuard(max_chars=20)
    out = "".join(guard.stream(["X" * 50], critical_prefix="[PREFIX]"))
    assert len(out) <= 20


def test_sanitize_steps_measures_json_dumps_and_stays_under_ceiling() -> None:
    guard = HookGuard(max_chars=180)
    steps = [
        {"type": "TOOL", "content": "x" * 50},
        {"type": "TOOL", "content": "y" * 50},
        {"type": "TOOL", "content": "z" * 50},
    ]
    safe = guard.sanitize_steps(steps)
    serialized = json.dumps(safe, ensure_ascii=False)
    assert len(serialized) <= 180
    assert safe[-1]["type"] == "USER_INPUT"


def test_sanitize_steps_all_fit() -> None:
    guard = HookGuard(max_chars=500)
    steps = [{"a": 1}, {"b": 2}]
    assert guard.sanitize_steps(steps) == steps


def test_enforce_hook_budget_helper() -> None:
    text, trunc = enforce_hook_budget("A" * 500, max_chars=200, critical_prefix="[P]")
    assert trunc is True
    assert len(text) <= 200
    assert text.startswith("[P]")


def test_stream_skips_empty_chunks() -> None:
    guard = HookGuard(max_chars=100)
    out = "".join(guard.stream(["", "abc", "", "def"]))
    assert out == "abcdef"
