# Architecture and Rationale

## 1. CS / OS / Protocol Fundamentals
Agent harnesses silently truncate hook stdout past ~10,000 characters (DOU-62577), dropping critical instructions or trailing diagnostics without warning. `hook-guard` enforces an explicit `8,000`-character ceiling (`MAX_HOOK_OUTPUT_CHARS`) with a deterministic SHA-256 digest trailer.

## 2. Threat Model & Failure Modes
1. **Silent Platform Truncation:** Oversized hook output loses end-of-stream status or critical Gate 0 directives.
2. **Streaming Budget Overrun:** Appending a truncation trailer after already yielding `max_chars` overflows the ceiling.
3. **JSON Step Inflation:** Measuring `str(step)` instead of `json.dumps(step)` underestimates escaped JSON length.

## 3. Engineering Trade-off & Design Choice
We implemented a `#![forbid(unsafe_code)]` Rust worker (`hook-guard-rs`) with pure-Rust FIPS 180-4 SHA-256 and exact character-count slicing over a persistent length-prefixed pipe, paired with a 1:1 pure-Python fallback (`fallback.py`).

## 4. Language Runtime & Stdlib Implementation
- `HookGuard.stream()` reserves the trailer budget upfront using a tail buffer so non-truncating streams emit zero overhead while truncating streams never exceed `max_chars`.
- `HookGuard.sanitize_steps()` measures `json.dumps(step, ensure_ascii=False)` and reserves array-bracket/notice budget upfront.

## 5. Use Cases & Edge Cases
- `hook-guard --check` verifies ceiling enforcement and reports the active Rust binary path.
- `max_chars < 1` raises `ValueError` at `HookGuard.__init__`.
