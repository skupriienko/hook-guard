"""Integration tests for hook_guard CLI and Rust binary."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from hook_guard.rust_core import find_rust_binary


def _run_cli(
    args: list[str], cwd: Path, stdin_data: str | None = None
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    src_dir = str(Path(__file__).resolve().parents[2] / "src")
    env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{env.get('PYTHONPATH', '')}"
    return subprocess.run(
        [sys.executable, "-m", "hook_guard.cli", *args],
        cwd=str(cwd),
        env=env,
        input=stdin_data,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_check_flag_and_rust_version(tmp_path: Path) -> None:
    chk = _run_cli(["--check"], tmp_path)
    assert chk.returncode == 0
    payload = json.loads(chk.stdout)
    assert payload["ok"] is True
    assert payload["ceiling"] == 8000

    binary = find_rust_binary()
    assert binary is not None
    ver = subprocess.run([binary, "--version"], capture_output=True, text=True, check=False)
    assert ver.returncode == 0
    assert "hook-guard-rs" in ver.stdout


def test_cli_stdin_and_file_guarding(tmp_path: Path) -> None:
    res = _run_cli(
        ["--ceiling", "200", "--prefix", "[SAFE]"],
        tmp_path,
        stdin_data="Z" * 1000,
    )
    assert res.returncode == 0
    assert len(res.stdout) <= 200
    assert res.stdout.startswith("[SAFE]")

    f = tmp_path / "hook.log"
    f.write_text("small log", encoding="utf-8")
    f_res = _run_cli([str(f)], tmp_path)
    assert f_res.returncode == 0
    assert f_res.stdout == "small log"
