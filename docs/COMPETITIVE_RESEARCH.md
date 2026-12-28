# Competitive Research — `hook-guard`

## Executive Summary

Coding-agent platforms impose hard, often silent hook output ceilings—most notably **Claude Code's 10,000-character cap**, where `SessionStart` or `UserPromptSubmit` hooks exit `0` while their inline payload is silently replaced with a file path and a 2,000-character preview. Existing workarounds split across (1) **raw POSIX tools** (`head -c`, `tail -c`), (2) **CLI output compression proxies** (**`rtk`**), and (3) **LLM tool-output compressors** (**`llmtrim`**, **`fastsh`**).

**`hook-guard`** (`v1.1.3`, `MIT`, `dependencies = []`) targets the exact deterministic hook-boundary gap: enforcing an **8,000-character ceiling** with **critical-prefix preservation**, **JSON-escaped step measurement (`sanitize_steps`)**, **bounded streaming tail buffers**, and **FIPS 180-4 SHA-256 truncation digests** via a `#![forbid(unsafe_code)]` Rust worker with a 1:1 pure-Python fallback.

## Key Research Findings (With Verified Primary Citations)

1. **Claude Code Silently Truncates Hook Stdout Past 10,000 Characters:** Unlike `BASH_MAX_OUTPUT_LENGTH` or `MAX_MCP_OUTPUT_TOKENS`, hook `additionalContext`/`systemMessage`/`stdout` caps have no override environment variable; overflow is replaced by a temp-file path and 2,000-char preview that models frequently miss ([Claude Code truncation issue](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHqNnzzH1Hs88jx-lUT9NKpc-uCx8jZ7puXGJrnWLbrMEFdF2-1Hs-NnZWnWGY_v5wPv2u5rvKRHpw8ZPz0sp5R2smyc1qKyHt6UCfHDgye9cljwx4rs_vVkBGxZJGAQNco_mS0Z-xTnlmtQQPe); [Claude Code Hooks docs](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGb-g6f-C1fkQRoeyaDv5lBDVfHkv7TwHOEja515rGqszdXWjjw_ABafWMELjbiSmSLpUObXQGKxcI0yX2-SdQCTHcyQJ5q_NywqfcRiDyltZnhq8z__ShWggzr_1sYiXyXq6KvOg==); [DEV.to analysis](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG1jy5m0ta3PSetRH4oXwfHqSnoiS1YZUNQDBP5lTTK72fBjjArhwAHOi11_FDykctK4dNtUzI44s--x8k1CnKxiO0-OgIUi0VYemtFfplMpYcRkakWadV2fxBUhoFn8GQFil_emvfe31_voc1hxbkTRDyhgp9JVBeFI-OpDag46v14HjjYFPRn-RIF3zUR19OHeOPfm-PHOgIesAWz1cD6CHCvpNo1DiaEjNfqL-PBi3YYbR_qSyoB6w==)).
2. **CLI Compression Proxies (`rtk`) Cut Verbose Tool Output by 80%+:** Rust-based command interceptors strip ANSI noise and passing test chatter from `git`, `npm`, and `docker` outputs before they enter context windows ([rtk GitHub](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF6xLR9beaNYJ2X1UPwmES717opJWdXiR08pO3g5t26gZ2dDFOYVDKCBcDJespn8Csy2ty_1Vq8aZxZC6lL0W5JC4L38pkHVJYbr6KkIJbpXdyNEanDqBid_2tU1Ml0G9OYJWcx2eQ=)).
3. **Aggressive Compressors Risk "Silent-Green" False Positives:** Community validation benchmarks (`comp-guard`) show unchecked output filters can strip critical stack traces or mask non-zero exit codes ([comp-guard discussion](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGoB5apcZt4exnMnd8VFKfSwN6TaNTFa4xMPEdLYCeueIV_R4Xkj9_1MI7sONxgYI7KptcjGaegMGZj4NLtIhM4fQB9THKrP9RFLoc9KHaI3Xq9J_RubZHNhnwJ_QR-4HK482qP0RPfnVYPqdKIYt0s8uIkr2AaQdHXt3_nJYKfplDPTIdE8YjMAc8TiXiMTTjpDM8MSi8g9QxQkDXlHOI=)).
4. **Streaming Tail Buffers + FIPS 180-4 SHA-256 Preserve Verifiability:** Computing an incremental SHA-256 digest while retaining head/tail windows gives agents an immutable integrity anchor for truncated logs ([llmtrim GitHub](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH-fHLpb3y2kP8cVQlZsYxiPWEProTVs7uowF9LCWbbPkK8PoXdxNJgIii67lIfeoLAOYS8rp1ITzyRmcUxT1Fs2kEniE6EUFGssRB3a2GeAL4v-iSFps=); [fastsh GitHub](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH3mAUSmP6cmYWUl4KICUaWVf2pP-rJ3XwaWSvDnp4FV-yB3Gpjf--s4hq5SGd8Zp8kqczlSbrhQyWkJhsBC5DlN0ip25GajXtYBIdQqtK1nIn8_Q-fhBEDEeEAeUq9API-xbxw-VRoBucTFw5j); [FIPS 180-4 reference](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF5jOi7fhcSLTUhUGdlSy0_oaeO0plfZBx7mGgmIhNrWD7ZX_PW69eXxi5Y16ENkWkRJhy9N6DQr-QO4XaKtzA1rAy7jW_T5q1KbzkQ6NSJ7vVNwdI=)).
5. **Byte-Based POSIX Slicing (`head -c` / `tail -c`) Corrupts Multi-Byte UTF-8 & JSON:** Truncating raw bytes splits Unicode codepoints and breaks JSON-escaped hook envelopes (`sanitize_steps()` solves this directly).
6. **Exit Code `0` vs `2` Semantics Matter in Agent Hooks:** Hook guards must preserve deterministic control signaling without hiding errors ([Claude Code hook exit codes](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE4SQQqS4vHUCc9--toK9YvKjdxv4rVxyu4nwluosIzFf52i8-k7T95YQLM80TfnE03st-jwGST1Sap1YLT7r42-IDeXJXRsl_vFzfxo0E2VAVrQGzHGnUkt25Zcphqv72YWdJZQDU=)).

## Named Competitor Profiles

### 1. `rtk` (Rust CLI Output Compressor)
- **Architecture:** Single-binary Rust proxy intercepting shell commands (`git`, `npm`, `docker`, test runners) to compress noisy stdout.
- **Strengths:** Massive token savings (80%+) across long coding sessions; fast native execution.
- **Weaknesses:** Command-specific output rewriting rather than a generic 8,000-char hook ceiling with `critical_prefix` reservation and FIPS 180-4 SHA-256 truncation digest.

### 2. `llmtrim` / `fastsh`
- **Architecture:** Tool-output compaction utilities trimming redundant lines/tokens before feeding results into LLM context windows.
- **Strengths:** Reduces token spend on verbose compiler and terminal outputs.
- **Weaknesses:** Does not specifically guard Claude Code's 10,000-char `JSON` hook envelope (`sanitize_steps`) with 1:1 Python+Rust parity.

### 3. `comp-guard`
- **Architecture:** Evaluation benchmark measuring whether output compressors preserve error signals and exit codes without "silent-green" false positives.
- **Strengths:** Quantifies failure-signal recall and exit-code preservation.
- **Weaknesses:** Benchmarking harness rather than an inline runtime hook guard library.

### 4. POSIX `head -c` / `tail -c`
- **Architecture:** Standard GNU/BSD coreutils byte-level stream slicers.
- **Strengths:** Pre-installed everywhere with zero setup.
- **Weaknesses:** Byte-based (splits UTF-8 characters), no `critical_prefix` reservation, no JSON-escape awareness, and no SHA-256 truncation digest.

## 10-Dimension Competitive Comparison Matrix

| Dimension | **`hook-guard` (`v1.1.3`)** | **`rtk`** | **`llmtrim` / `fastsh`** | **`comp-guard`** | **POSIX `head`/`tail`** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Exact 8,000-Char Ceiling** | Yes (default) | Command-dep. | Configurable | Benchmark | Byte-only |
| **2. `critical_prefix` Preservation** | Yes (reserved) | No | Partial | Evaluates | No |
| **3. FIPS 180-4 SHA-256 Trailer** | Yes (built-in) | No | No | No | No |
| **4. JSON-Escaped `sanitize_steps()`** | Yes (built-in) | No | No | No | No |
| **5. Streaming Tail Buffer (`stream()`)** | Yes (O(1) overhead) | Partial | Partial | No | `tail` only |
| **6. Multi-Byte UTF-8 Safety** | Yes (char-level) | Yes | Yes | N/A | No (`-c` splits) |
| **7. Command-Specific Log Compaction** | No (generic cap) | Yes (core) | Yes | Evaluates | No |
| **8. Pure Safe Rust + Python Parity** | Yes (`forbid(unsafe)`) | Rust only | Rust/Py | Python | C coreutils |
| **9. Runtime Python Dependencies** | `0` (stdlib) | Binary | Tool-dep. | Test deps | Coreutils |
| **10. License** | `MIT` | Open Source | Open Source | Open Source | GPL/BSD |

## Detailed Trade-Off Analysis

### 1. Hard Character Budget vs. Semantic Log Compression
- **`rtk` / `llmtrim`** aggressively shrink *specific* command outputs (`git log`, `pytest`) to save tokens.
- **`hook-guard`** acts as the **final deterministic safety net** right before hook stdout leaves your process—guaranteeing the output *never* crosses Claude Code's 10,000-character silent-truncation cliff while keeping your `critical_prefix` intact.

### 2. Integrity Verification via SHA-256 Trailer
- When truncation occurs, appending a FIPS 180-4 SHA-256 digest of the *full* original payload lets downstream audit systems verify exactly what was compacted.

## When Competitors Are Strictly Superior

- **Choose `rtk`** when you want command-aware compression of `git`, `npm`, `docker`, and test-runner stdout to reduce session token spend by 80%+.
- **Choose `llmtrim` or `fastsh`** when compacting verbose shell outputs interactively for tool-call responses.
- **Choose `comp-guard`** when benchmarking whether an output compressor introduces "silent-green" false positives.
- **Choose raw `head`/`tail`** only for quick ad-hoc terminal inspection where UTF-8 safety, JSON escaping, prefix preservation, and SHA-256 digests do not matter.

## References Index

- [Claude Code Hook Truncation Issue (GitHub)](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHqNnzzH1Hs88jx-lUT9NKpc-uCx8jZ7puXGJrnWLbrMEFdF2-1Hs-NnZWnWGY_v5wPv2u5rvKRHpw8ZPz0sp5R2smyc1qKyHt6UCfHDgye9cljwx4rs_vVkBGxZJGAQNco_mS0Z-xTnlmtQQPe)
- [Claude Code Hooks Documentation](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGb-g6f-C1fkQRoeyaDv5lBDVfHkv7TwHOEja515rGqszdXWjjw_ABafWMELjbiSmSLpUObXQGKxcI0yX2-SdQCTHcyQJ5q_NywqfcRiDyltZnhq8z__ShWggzr_1sYiXyXq6KvOg==)
- [DEV.to — Surviving Claude Code 10k Hook Truncation](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG1jy5m0ta3PSetRH4oXwfHqSnoiS1YZUNQDBP5lTTK72fBjjArhwAHOi11_FDykctK4dNtUzI44s--x8k1CnKxiO0-OgIUi0VYemtFfplMpYcRkakWadV2fxBUhoFn8GQFil_emvfe31_voc1hxbkTRDyhgp9JVBeFI-OpDag46v14HjjYFPRn-RIF3zUR19OHeOPfm-PHOgIesAWz1cD6CHCvpNo1DiaEjNfqL-PBi3YYbR_qSyoB6w==)
- [rtk CLI Output Compressor](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF6xLR9beaNYJ2X1UPwmES717opJWdXiR08pO3g5t26gZ2dDFOYVDKCBcDJespn8Csy2ty_1Vq8aZxZC6lL0W5JC4L38pkHVJYbr6KkIJbpXdyNEanDqBid_2tU1Ml0G9OYJWcx2eQ=)
- [llmtrim (GitHub)](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH-fHLpb3y2kP8cVQlZsYxiPWEProTVs7uowF9LCWbbPkK8PoXdxNJgIii67lIfeoLAOYS8rp1ITzyRmcUxT1Fs2kEniE6EUFGssRB3a2GeAL4v-iSFps=)
- [fastsh (GitHub)](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH3mAUSmP6cmYWUl4KICUaWVf2pP-rJ3XwaWSvDnp4FV-yB3Gpjf--s4hq5SGd8Zp8kqczlSbrhQyWkJhsBC5DlN0ip25GajXtYBIdQqtK1nIn8_Q-fhBEDEeEAeUq9API-xbxw-VRoBucTFw5j)
- [comp-guard Silent-Green Benchmark](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGoB5apcZt4exnMnd8VFKfSwN6TaNTFa4xMPEdLYCeueIV_R4Xkj9_1MI7sONxgYI7KptcjGaegMGZj4NLtIhM4fQB9THKrP9RFLoc9KHaI3Xq9J_RubZHNhnwJ_QR-4HK482qP0RPfnVYPqdKIYt0s8uIkr2AaQdHXt3_nJYKfplDPTIdE8YjMAc8TiXiMTTjpDM8MSi8g9QxQkDXlHOI=)
- [FIPS 180-4 SHA-256 Reference](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF5jOi7fhcSLTUhUGdlSy0_oaeO0plfZBx7mGgmIhNrWD7ZX_PW69eXxi5Y16ENkWkRJhy9N6DQr-QO4XaKtzA1rAy7jW_T5q1KbzkQ6NSJ7vVNwdI=)

## Appendix: Package & Verification Metadata

- **Version:** `1.1.3` (`pyproject.toml`, `MIT`, `dependencies = []`).
- **Python Support:** `3.10`, `3.11`, `3.12`, `3.13`.
- **CLI Entrypoint:** `hook-guard = "hook_guard.cli:main"`.
- **Repository:** `https://github.com/skupriienko/hook-guard`.
- **Issue Tracker:** `https://github.com/skupriienko/hook-guard/issues`.
- **Core Module:** `src/hook_guard/guard.py` (`HookGuard`, `GuardResult`, `enforce_hook_budget`).
- **Rust Worker:** `hook-guard-rs` (`#![forbid(unsafe_code)]`, zero external crates).
- **Fallback Module:** `src/hook_guard/rust_core/fallback.py`.
- **Mutation Targets:** `guard.py` and `rust_core/fallback.py` via `mutmut`.
- **Test Options:** `pytest -W error`, `hypothesis>=6.100.0`, `fuzz_long`.
- **Default Limit:** `8,000` characters (2,000-char buffer below 10,000-char cap).
- **JSON Safety:** `sanitize_steps()` measures `json.dumps(..., ensure_ascii=False)`.
- **Streaming Safety:** `stream()` reserves trailer budget upfront.
- **Prefix Guarantee:** `critical_prefix` is preserved ahead of truncated body.
- **Digest Guarantee:** NIST FIPS 180-4 SHA-256 of full original content.
- **Maintainer:** Serhii Kupriienko (`@skupriienko`).
- **Documentation Sync:** Keep `README.md` matrix aligned with this file.
- **Review Cadence:** Re-check agent harness hook limits on major CLI releases.
- **Non-Goal:** Does not redact secrets/PII or replace command-specific compressors like `rtk`.
- **License Note:** Permissive `MIT` (`LICENSE`).
- **Source Verification:** Primary links verified via web search against GitHub and Claude Code docs.
- **Composable Stack:** Run `rtk` for verbose shell compaction, then `hook-guard` as the hard 8k safety cap.
- **CI Integration:** `hook-guard --check` emits JSON self-diagnostic status.
- **Fuzz Hygiene:** `fuzz_long` marker isolates long-running Atheris fuzz targets.
- **Typing Marker:** `py.typed` exported with `mypy --strict`.
- **Keywords:** `ai-agents`, `developer-tools`, `kilo-code`, `claude-code`, `cursor`, `ast`, `automation`.
- **Silent Truncation Trap:** Claude Code replaces hook stdout `> 10,000` chars with a temp file path.
- **2,000-Char Preview Limit:** Models frequently miss overflow payloads saved to disk.
- **No Override Env Var:** Hook ceilings lack a built-in knob unlike `BASH_MAX_OUTPUT_LENGTH`.
- **Default Margin:** `8,000` chars leaves a `2,000`-char safety cushion for harness wrappers.
- **Prefix Reservation:** Critical directives stay intact ahead of truncated body text.
- **Tail Buffer:** `stream()` bounds memory while keeping recent trailing diagnostics.
- **JSON Escape Guard:** `sanitize_steps()` accounts for escaped quotes and newlines.
- **UTF-8 Codepoint Safety:** Character-level slicing never splits multi-byte sequences.
- **SHA-256 Anchor:** FIPS 180-4 digest lets downstream tooling verify original payloads.
- **rtk Pair:** Use `rtk` for command-specific stdout reduction, then `hook-guard` as hard cap.
- **llmtrim Pair:** Use `llmtrim` for redundant-line compaction on verbose build logs.
- **comp-guard Pair:** Benchmark compressors with `comp-guard` to prevent silent-green errors.
- **POSIX Contrast:** `head -c` / `tail -c` split UTF-8 bytes and omit SHA-256 trailers.
- **Zero-`unsafe` Rust:** `hook-guard-rs` enforces `#![forbid(unsafe_code)]` with zero crates.
- **Fallback Parity:** `src/hook_guard/rust_core/fallback.py` mirrors the Rust worker 1:1.
- **Exit Code Hygiene:** Preserves hook exit codes (`0` allow, `2` block) without masking.
- **Mutation Coverage:** `mutmut` targets `guard.py` and `rust_core/fallback.py`.
- **Strict Typing:** `mypy --strict` verified targeting Python `3.10+`.
- **License Note:** Permissive `MIT` (`LICENSE`).
- **Maintainer:** Serhii Kupriienko (`@skupriienko`).
- **Audit Status:** Grounded directly in `pyproject.toml` and `src/hook_guard/`.

