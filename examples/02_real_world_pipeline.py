"""Real-world pipeline: streaming chunks and injectSteps JSON budget enforcement."""

from __future__ import annotations

import json

from hook_guard import HookGuard


def main() -> None:
    guard = HookGuard(max_chars=240)
    chunks = ["Chunk 1: init\n", "Chunk 2: " + ("data " * 30), "Chunk 3: tail\n"]
    streamed = "".join(guard.stream(chunks, critical_prefix="[GATE0]"))
    print(f"Streamed len={len(streamed)} <= 240")

    steps = [
        {"type": "TOOL", "content": "step one " + ("x" * 60)},
        {"type": "TOOL", "content": "step two " + ("y" * 60)},
        {"type": "TOOL", "content": "step three " + ("z" * 60)},
    ]
    safe_steps = guard.sanitize_steps(steps)
    print(f"Sanitized steps JSON len={len(json.dumps(safe_steps))} <= 240, count={len(safe_steps)}")


if __name__ == "__main__":
    main()
