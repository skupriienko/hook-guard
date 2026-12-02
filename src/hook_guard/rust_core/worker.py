"""Persistent length-prefixed pipe worker for hook-guard-rs."""

from __future__ import annotations

import atexit
import json
import os
import shutil
import subprocess  # nosec B404
import threading
from pathlib import Path
from typing import Any

from .fallback import pipe_guard_py

_LOCK = threading.Lock()
_PROC: subprocess.Popen[bytes] | None = None


def find_rust_binary() -> str | None:
    """Locate the hook-guard-rs binary via env var, repo target/, or PATH."""
    env_bin = os.environ.get("HOOK_GUARD_RS_BIN")
    if env_bin and os.path.isfile(env_bin) and os.access(env_bin, os.X_OK):
        return env_bin

    exe_name = "hook-guard-rs.exe" if os.name == "nt" else "hook-guard-rs"
    for base in Path(__file__).resolve().parents:
        for profile in ("release", "debug"):
            candidate = base / "rust" / "target" / profile / exe_name
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)

    return shutil.which("hook-guard-rs")


def _shutdown_worker() -> None:
    global _PROC
    proc = _PROC
    _PROC = None
    if proc is not None and proc.poll() is None:
        try:
            if proc.stdin:
                proc.stdin.close()
            proc.wait(timeout=2)
        except (OSError, subprocess.SubprocessError):
            proc.kill()


atexit.register(_shutdown_worker)


def _get_worker() -> subprocess.Popen[bytes] | None:
    global _PROC
    if _PROC is not None and _PROC.poll() is None:
        return _PROC
    binary = find_rust_binary()
    if not binary:
        return None
    _PROC = subprocess.Popen(  # nosec B603
        [binary, "--worker"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return _PROC


def _call_worker(payload: dict[str, Any]) -> dict[str, Any] | None:
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    header = f"{len(raw)}\n".encode("ascii")
    with _LOCK:
        proc = _get_worker()
        if proc is None or proc.stdin is None or proc.stdout is None:
            return None
        try:
            proc.stdin.write(header + raw)
            proc.stdin.flush()
            resp_header = proc.stdout.readline()
            if not resp_header:
                _shutdown_worker()
                return None
            resp_len = int(resp_header.decode("ascii").strip())
            resp_bytes = proc.stdout.read(resp_len)
            proc.stdout.read(1)
            data = json.loads(resp_bytes.decode("utf-8"))
            if isinstance(data, dict) and data.get("ok"):
                return data
            return None
        except (OSError, ValueError, json.JSONDecodeError, subprocess.SubprocessError):
            _shutdown_worker()
            return None


def pipe_guard_fast(
    text: str,
    max_chars: int,
    critical_prefix: str = "",
) -> dict[str, Any]:
    """Enforce ceiling via Rust worker if available, else pure-Python fallback."""
    if len(text) > 100_000:
        return pipe_guard_py(text, max_chars=max_chars, critical_prefix=critical_prefix)
    resp = _call_worker(
        {
            "op": "pipe",
            "text": text,
            "max_chars": max_chars,
            "critical_prefix": critical_prefix,
        }
    )
    if resp is not None:
        return resp
    return pipe_guard_py(text, max_chars=max_chars, critical_prefix=critical_prefix)
