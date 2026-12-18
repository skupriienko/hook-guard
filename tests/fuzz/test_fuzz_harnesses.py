"""Dual-mode fuzz harness (atheris + pytest deterministic adversarial corpus)."""

from __future__ import annotations

import json
import sys

import pytest

from hook_guard import HookGuard

try:
    import atheris  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    atheris = None


def fuzz_one_input(data: bytes) -> None:
    """Fuzz target for HookGuard.pipe, stream, and sanitize_steps."""
    if atheris is not None:
        fdp = atheris.FuzzedDataProvider(data)
        text = fdp.ConsumeUnicodeNoSurrogates(600)
        prefix = fdp.ConsumeUnicodeNoSurrogates(32)
    else:
        raw = data.decode("utf-8", errors="ignore")
        prefix = raw[:16]
        text = raw

    guard = HookGuard(max_chars=200)
    res = guard.pipe(text, critical_prefix=prefix)
    assert res.final_length <= 200

    streamed = "".join(
        guard.stream([text[:100], text[100:250], text[250:]], critical_prefix=prefix)
    )
    assert len(streamed) <= 200

    steps = [
        {"type": "TOOL", "content": text[i : i + 40]} for i in range(0, min(len(text), 200), 40)
    ]
    safe = guard.sanitize_steps(steps)
    assert len(json.dumps(safe, ensure_ascii=False)) <= 200


def _build_adversarial_corpus() -> list[bytes]:
    seeds: list[bytes] = [
        b"",
        b"A" * 1000,
        b"\xf0\x9f\x9a\x80" * 120,
        b'{"key":"val"}\n\\"',
    ]
    for i in range(300):
        seeds.append(bytes([(i * 43 + j * 29) % 256 for j in range((i % 80) + 1)]))
    return seeds


def test_fuzz_corpus_regression() -> None:
    corpus = _build_adversarial_corpus()
    assert len(corpus) >= 300
    for sample in corpus:
        fuzz_one_input(sample)


@pytest.mark.fuzz_long
def test_atheris_smoke_skip_unless_available() -> None:
    if atheris is None:
        pytest.skip("atheris not installed in current environment")
    atheris.Setup(sys.argv[:1], fuzz_one_input)
