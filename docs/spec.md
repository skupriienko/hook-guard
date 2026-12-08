# hook-guard Technical Specification

## 1. Purpose and Scope
`hook-guard` protects AI agent hook pipelines against silent stdout truncation above ~10,000 characters. It enforces a strict character ceiling (default `MAX_HOOK_OUTPUT_CHARS = 8000`, warning threshold `WARNING_THRESHOLD_CHARS = 7000`) across single-shot payloads, chunked streams, and JSON step lists.

## 2. Public Interfaces

### Python API (`hook_guard`)
- `HookGuard(max_chars: int = 8000, warn_chars: int = 7000)`: Validates `max_chars >= 1` (raises `ValueError` otherwise).
- `HookGuard.pipe(text: str, critical_prefix: str = "") -> GuardResult`: Guards a complete string via `pipe_guard_fast`, preserving `critical_prefix` and appending a truncation notice with a SHA-256 digest when truncated.
- `HookGuard.stream(chunks: Iterable[str], critical_prefix: str = "") -> Iterator[str]`: Reserves the truncation trailer budget upfront using a tail buffer so non-truncating streams emit chunks with zero overhead and truncating streams never exceed `max_chars`.
- `HookGuard.sanitize_steps(steps: list[dict[str, Any]]) -> list[dict[str, Any]]`: Measures `json.dumps(step, ensure_ascii=False)` and caps serialized JSON array output within `max_chars`.
- `enforce_hook_budget(text: str, max_chars: int = 8000, critical_prefix: str = "") -> tuple[str, bool]`: Convenience wrapper returning `(guarded_text, truncated)`.
- `GuardResult`: Frozen dataclass with `text`, `truncated`, `original_length`, `final_length`, `digest`, and `to_dict()`.

### CLI (`hook-guard`)
- `hook-guard [--ceiling N] [--prefix STR] [FILE]`: Reads `FILE` or `stdin` and writes guarded output to `stdout`.
- `hook-guard --check`: Runs a self-diagnostic ceiling check and prints JSON status.

## 3. Rust Core & Fallback (`hook-guard-rs`)
- `rust/src/lib.rs` uses `#![forbid(unsafe_code)]` with zero external crate dependencies.
- Implements pure-Rust FIPS 180-4 SHA-256 hashing and exact Unicode scalar character-count slicing.
- Runs as a persistent `--worker` subprocess over length-prefixed UTF-8 frames, with a 1:1 pure-Python fallback in `hook_guard.rust_core.fallback`.

## 4. Invariants
- `len(result.text) <= max_chars` for all `pipe()`, `stream()`, and `sanitize_steps()` outputs.
- `critical_prefix` is preserved whenever `max_chars` permits.
- Zero `unsafe` code in Rust sources.
