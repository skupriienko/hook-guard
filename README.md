# hook-guard

[![CI](https://github.com/skupriienko/hook-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/hook-guard/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Agent platforms silently drop hook stdout beyond 10,000 characters without notifying the model. `hook-guard` enforces an 8,000-character ceiling across `pipe()`, `stream()`, and `sanitize_steps()`, preserving critical prefixes and appending a SHA-256 truncation digest via a `#![forbid(unsafe_code)]` Rust worker with pure-Python fallback.

## Quickstart

```bash
pip install -e .
cat large_log.txt | hook-guard --prefix "[CRITICAL: Zero PII Leakage]"
hook-guard --check
```

```python
from hook_guard import HookGuard

guard = HookGuard(max_chars=8000)
result = guard.pipe("Log entry\n" * 5000, critical_prefix="[CRITICAL: Keep me]")
print(result.truncated, result.final_length, result.digest)
```

## CLI & Python API

| Surface | Signature / Command | Purpose |
| :--- | :--- | :--- |
| CLI | `hook-guard [--ceiling N] [--prefix STR] [FILE]` | Guard stdin or file output below `N` chars |
| CLI | `hook-guard --check` | Run self-diagnostic check and print JSON status |
| Python | `HookGuard.pipe(text, critical_prefix="")` | Return `GuardResult` within `max_chars` |
| Python | `HookGuard.stream(chunks, critical_prefix="")` | Stream chunks with reserved trailer budget |
| Python | `HookGuard.sanitize_steps(steps)` | Cap `json.dumps(steps)` within `max_chars` |
| Python | `enforce_hook_budget(text, max_chars=8000, ...)` | Convenience wrapper returning `(text, truncated)` |

## Testing & Verification

```bash
cargo test --manifest-path rust/Cargo.toml
cargo build --release --manifest-path rust/Cargo.toml
pytest -q -W error --cov=hook_guard --cov-branch tests/
ruff check src tests examples
mypy --strict src/hook_guard
bandit -q -r src/hook_guard
```

## When NOT to Use

- Do not use `hook-guard` when downstream consumers require lossless, untruncated payloads above 8,000 characters.
- Do not use it as a secret-redaction scanner; it enforces length ceilings, not PII detection.

## License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)
