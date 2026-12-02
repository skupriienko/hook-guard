"""Property-based tests using Hypothesis for hook_guard."""

from __future__ import annotations

import json

from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule

from hook_guard import HookGuard
from hook_guard.rust_core import pipe_guard_py


@given(
    text=st.text(min_size=0, max_size=1200),
    max_chars=st.integers(min_value=50, max_value=500),
    prefix=st.text(min_size=0, max_size=40),
)
@settings(max_examples=15)
def test_pipe_rust_python_parity_and_ceiling(text: str, max_chars: int, prefix: str) -> None:
    guard = HookGuard(max_chars=max_chars)
    rs = guard.pipe(text, critical_prefix=prefix)
    py = pipe_guard_py(text, max_chars=max_chars, critical_prefix=prefix)
    assert rs.text == py["text"]
    assert rs.digest == py["digest"]
    assert rs.final_length <= max_chars
    assert len(rs.text) == rs.final_length


@given(
    chunks=st.lists(st.text(min_size=0, max_size=80), min_size=0, max_size=25),
    max_chars=st.integers(min_value=40, max_value=300),
    prefix=st.text(min_size=0, max_size=30),
)
@settings(max_examples=15)
def test_stream_never_exceeds_max_chars(
    chunks: list[str], max_chars: int, prefix: str
) -> None:
    guard = HookGuard(max_chars=max_chars)
    out = "".join(guard.stream(chunks, critical_prefix=prefix))
    assert len(out) <= max_chars


class StepsStateMachine(RuleBasedStateMachine):
    def __init__(self) -> None:
        super().__init__()
        self.guard = HookGuard(max_chars=240)
        self.steps: list[dict[str, str]] = []

    @rule(content=st.text(min_size=1, max_size=60))
    def add_step(self, content: str) -> None:
        self.steps.append({"type": "TOOL", "content": content})

    @invariant()
    def sanitized_json_fits_ceiling(self) -> None:
        safe = self.guard.sanitize_steps(self.steps)
        assert len(json.dumps(safe, ensure_ascii=False)) <= self.guard.max_chars


TestStepsStateMachine = StepsStateMachine.TestCase
TestStepsStateMachine.settings = settings(max_examples=10, stateful_step_count=10)
