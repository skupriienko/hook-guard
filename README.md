# hook-guard

[![Version](https://img.shields.io/badge/version-1.1.1-blue.svg)](https://github.com/skupriienko/hook-guard/releases/tag/v1.1.1)
[![CI](https://github.com/skupriienko/hook-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/hook-guard/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Prevent silent 10,000-character agent hook truncation with a deterministic 8,000-character budget gate and SHA-256 truncation digest.**

## The Problem

Agent platforms silently drop hook stdout past 10,000 characters without warning the model, stripping trailing errors or critical instructions. `hook-guard` enforces an explicit 8,000-character ceiling across `pipe()`, `stream()`, and `sanitize_steps()`, keeping critical prefixes intact and appending a SHA-256 truncation digest via a `#![forbid(unsafe_code)]` Rust worker with a pure-Python fallback.

## Quickstart

```bash
pip install -e . --no-build-isolation --no-deps
cat large_log.txt | hook-guard --prefix "[CRITICAL: Zero PII Leakage]"
hook-guard --check
```

```python
from hook_guard import HookGuard

guard = HookGuard(max_chars=8000)
result = guard.pipe("Log entry\n" * 5000, critical_prefix="[CRITICAL: Keep me]")
print(result.truncated, result.final_length, result.digest)
```

Runnable examples in `examples/`:

```bash
python examples/01_quickstart.py
python examples/02_real_world_pipeline.py
python examples/03_edge_cases_and_benchmark.py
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

## Technical Architecture & Specialist Reference

- **Spec & Architecture:** See [docs/spec.md](docs/spec.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/ARCHITECTURE_AND_RATIONALE.md](docs/ARCHITECTURE_AND_RATIONALE.md), and [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md).
- **Rust Worker (`hook-guard-rs`):** `#![forbid(unsafe_code)]`, zero external crates, FIPS 180-4 SHA-256, and exact character-count slicing over a persistent length-prefixed stdin/stdout pipe, with a 1:1 pure-Python fallback in `hook_guard.rust_core.fallback`.
- **Streaming & JSON Budgets:** `HookGuard.stream()` reserves the trailer budget upfront with a tail buffer so non-truncating streams add zero overhead; `HookGuard.sanitize_steps()` measures `json.dumps(step, ensure_ascii=False)` to account for escaped characters.

## Testing & Verification

```bash
cargo test --manifest-path rust/Cargo.toml
cargo build --release --manifest-path rust/Cargo.toml
pytest -q -W error --cov=hook_guard --cov-branch tests/
ruff check src tests examples
mypy --strict src/hook_guard
```

## Competitive Comparison Matrix

| Tool / Ecosystem | Hard Ceiling | Prefix Preserve | SHA-256 Digest | Rust Core | Runtime Deps |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`hook-guard`** | Yes (`8,000` chars) | Yes | Yes (FIPS 180-4) | Yes (`forbid(unsafe_code)`) | 0 (stdlib) |
| **Shell `head -c`** | Byte-only | No | No | No | Coreutils |
| **Unbounded Stdout** | No (silent drop) | No | No | No | N/A |

See [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for full details and verified citations.

## When NOT to Use

- Do not use `hook-guard` when downstream consumers require lossless, untruncated payloads above 8,000 characters.
- Do not use it as a secret-redaction scanner; it enforces length ceilings, not PII detection.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)
