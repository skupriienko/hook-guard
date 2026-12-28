# Architecture — `hook-guard`

**`hook-guard`** (`v1.1.3`, `MIT`, `requires-python = ">=3.10"`, `dependencies = []`) prevents AI agent platforms (such as Claude Code, Cursor, and Kilo Code) from silently dropping hook `stdout` past the 10,000-character hard cap. It enforces an explicit **8,000-character ceiling** across `pipe()`, `stream()`, and `sanitize_steps()`, preserving critical prefixes and appending a **FIPS 180-4 SHA-256 truncation digest** via a **`#![forbid(unsafe_code)]` Pure Safe Rust worker** (`hook-guard-rs`) with a 1:1 pure-Python fallback (`src/hook_guard/rust_core/fallback.py`).

## Dual-Plane System Topology

```text
+------------------------------------------------------------------------------+
|                       Agent Hook & CLI Entrypoints                           |
|   CLI: hook-guard [--ceiling N] [--prefix STR] [FILE] | --check              |
|   SDK: HookGuard(max_chars=8000) | enforce_hook_budget(...)                  |
+--------------------------------------+---------------------------------------+
                                       |
                                       v
+------------------------------------------------------------------------------+
|                  Python Control Plane (src/hook_guard/)                      |
|   guard.py     — pipe(), stream() (tail buffer), sanitize_steps() (JSON)     |
|   cli.py       — stdin/file/check CLI entrypoint (`hook_guard.cli:main`)     |
|   rust_core/   — persistent length-prefixed stdin/stdout pipe to worker      |
|                  + 1:1 pure-Python fallback (`fallback.py`)                  |
+--------------------+----------------------------------+----------------------+
                     |                                  |
                     v                                  v
+------------------------------------+  +--------------------------------------+
|   Pure Safe Rust Worker (rust/)    |  |   FIPS 180-4 SHA-256 Trailer Engine  |
|   hook-guard-rs                    |  |   Exact character-count slicing      |
|   #![forbid(unsafe_code)]          |  |   Preserves critical_prefix intact   |
|   Zero external Rust crates        |  |   Appends truncation digest marker   |
+--------------------+---------------+  +------------------+-------------------+
                     |                                     |
                     +------------------+------------------+
                                        v
+------------------------------------------------------------------------------+
|              Bounded Hook Output (<= 8,000 chars, UTF-8 safe)                |
|   Never silently dropped by Claude Code's 10,000-char inline hook ceiling    |
+------------------------------------------------------------------------------+
```

## Core Guarding Planes

### 1. Single-Shot Guard (`HookGuard.pipe`)
- Accepts raw text and an optional `critical_prefix` (e.g., `"[CRITICAL: Zero PII Leakage]"`).
- Guarantees the returned `GuardResult` stays strictly within `max_chars` (default `8,000`), setting `truncated=True` and appending a SHA-256 digest of the full original content when truncated.

### 2. Streaming Tail Buffer (`HookGuard.stream`)
- Reserves the trailer budget upfront with a bounded tail buffer.
- Non-truncating streams pass through with zero extra overhead, while oversized streams keep the critical prefix and most recent tail context alongside the SHA-256 digest.

### 3. JSON Step Sanitizer (`HookGuard.sanitize_steps`)
- Measures `json.dumps(step, ensure_ascii=False)` character lengths rather than raw Python strings so escaped characters cannot silently push hook payloads past 8,000 characters.

### 4. Pure Safe Rust Worker (`hook-guard-rs`) & 1:1 Fallback
- Compiled with `#![forbid(unsafe_code)]` and zero external Rust crates.
- Implements FIPS 180-4 SHA-256 and exact Unicode scalar character slicing over a persistent length-prefixed stdin/stdout pipe.
- Automatically falls back to `src/hook_guard/rust_core/fallback.py` when the compiled binary is unavailable.

## Key Source Modules & Symbols

| Module / Path | Primary Responsibility | Key Symbols / Contracts |
| :--- | :--- | :--- |
| `src/hook_guard/guard.py` | Core budget enforcement | `HookGuard`, `GuardResult`, `pipe()`, `stream()`, `sanitize_steps()`, `enforce_hook_budget()`, `mutmut` target |
| `src/hook_guard/rust_core/fallback.py` | Exact 1:1 pure-Python fallback | FIPS 180-4 SHA-256 + char slicing, `mutmut` target |
| `src/hook_guard/cli.py` | CLI entrypoint | `hook_guard.cli:main` (`--ceiling`, `--prefix`, `--check`) |
| `rust/` | Zero-crate Pure Safe Rust worker | `hook-guard-rs`, `#![forbid(unsafe_code)]` |
| `examples/` | Runnable demos | `01_quickstart.py`, `02_real_world_pipeline.py`, `03_edge_cases_and_benchmark.py` |
| `tests/` | Unit, property & fuzz suites | `pytest -W error`, `hypothesis>=6.100.0`, `fuzz_long` |

## AIAG-VDA FMEA Failure Mode Matrix

| Failure Mode | Potential Effect | Severity | Occurrence | Detection | Mitigation |
| :--- | :--- | :---: | :---: | :---: | :--- |
| Hook stdout exceeds 10,000 chars | Claude Code silently drops inline payload | High | High | High | Default `8,000`-char ceiling with explicit trailer |
| Critical directive cut off by `head` | Agent loses safety or error header | High | High | High | `critical_prefix` reserved before slicing |
| Byte-count slicing splits UTF-8 codepoint | Corrupted Unicode / `UnicodeDecodeError` | High | Medium | High | Exact character-count slicing in Rust & Python |
| JSON escaping inflates payload past cap | Silent truncation of JSON hook payloads | Medium | Medium | High | `sanitize_steps()` measures `json.dumps(..., ensure_ascii=False)` |
| Missing `hook-guard-rs` binary | Broken CI/hook invocation | Low | Medium | High | Automatic pure-Python fallback (`fallback.py`) |
| Divergent Rust vs Python SHA-256 digest | Parity mismatch across environments | High | Low | High | `mutmut` + `hypothesis` differential testing |
| Non-truncating stream stalls on buffer | Unnecessary latency overhead | Low | Low | High | Upfront trailer reservation in `stream()` |
| Misuse as PII/secret redactor | Unredacted token passed in prefix | High | Low | Medium | Explicit `When NOT to Use` boundary; pair with secret scanner |

## Verification & Quality Gates

- **Tests:** `pytest` (`minversion = "7.0"`, `testpaths = ["tests"]`, `addopts = "-W error"`, `pythonpath = ["src"]`, `hypothesis>=6.100.0`, `fuzz_long` marker).
- **Mutation Testing:** `mutmut` targeting `src/hook_guard/guard.py` and `src/hook_guard/rust_core/fallback.py`.
- **Static Checks:** `mypy` (`strict = true`, `python_version = "3.10"`), `ruff` (`line-length = 100`, `target-version = "py310"`).
- **Rust Tests:** `cargo test --manifest-path rust/Cargo.toml`.
- **License:** `MIT` (`LICENSE`).

## Operational & Scope Boundaries

- `hook-guard` enforces **character-budget ceilings, prefix preservation, and SHA-256 truncation digests** for agent hook outputs.
- It does **not** perform semantic summarization, secret/PII redaction, or lossless transport above 8,000 characters.

## Appendix: Package Metadata

- **Version:** `1.1.3` (`Development Status :: 5 - Production/Stable`).
- **Python Support:** `3.10`, `3.11`, `3.12`, `3.13` (`dependencies = []`).
- **CLI Entrypoint:** `hook-guard = "hook_guard.cli:main"`.
- **Repository:** `https://github.com/skupriienko/hook-guard`.
- **Issue Tracker:** `https://github.com/skupriienko/hook-guard/issues`.
- **Keywords:** `ai-agents`, `developer-tools`, `kilo-code`, `claude-code`, `cursor`, `ast`, `automation`.
- **Package Data:** `py.typed`, `*.json`, `*.md`.
- **Build System:** `setuptools>=75.0.0`, `wheel`.
- **Default Ceiling:** `8,000` characters (2,000-char safety margin below Claude Code's 10,000-char cap).
- **Digest Standard:** NIST FIPS 180-4 SHA-256.
- **Maintainer:** Serhii Kupriienko (`@skupriienko`).
- **Documentation Sync:** Keep `README.md` matrix aligned with `docs/COMPETITIVE_RESEARCH.md`.
- **Review Cadence:** Re-check Claude Code / Cursor / Kilo Code hook stdout limits on major releases.
- **CI Discipline:** Strict `-W error` catches warnings and deprecations early.
- **Portability:** Zero mandatory runtime dependencies; runs anywhere Python 3.10+ is installed.
