"""Mutation testing readiness and sharp boundary tests for hook_guard."""

from __future__ import annotations

import json
from pathlib import Path

import tomllib

from hook_guard import HookGuard


def test_mutmut_configuration_present() -> None:
    pyproj_path = Path(__file__).resolve().parents[2] / "pyproject.toml"
    cfg = tomllib.loads(pyproj_path.read_text(encoding="utf-8"))
    mut = cfg["tool"]["mutmut"]
    assert isinstance(mut["paths_to_mutate"], list)
    assert len(mut["paths_to_mutate"]) >= 1
    assert all((pyproj_path.parent / p).exists() for p in mut["paths_to_mutate"])
    assert mut["tests_dir"] == ["tests/"]
    assert "-m" in mut["pytest_add_cli_args_test_selection"]


def test_boundary_killers_for_exact_ceiling() -> None:
    guard = HookGuard(max_chars=100)
    exact = "a" * 100
    res_exact = guard.pipe(exact)
    assert res_exact.truncated is False
    assert res_exact.final_length == 100

    over = "a" * 101
    res_over = guard.pipe(over)
    assert res_over.truncated is True
    assert res_over.final_length <= 100

    streamed = "".join(guard.stream(["a" * 50, "b" * 50]))
    assert len(streamed) == 100

    safe = guard.sanitize_steps([{"k": "v" * 20}, {"k": "v" * 80}])
    assert len(json.dumps(safe, ensure_ascii=False)) <= 100
