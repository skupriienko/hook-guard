# hook-guard — Architecture

`hook-guard` enforces an explicit 8,000-character output ceiling across `pipe()`, `stream()`, and `sanitize_steps()` so agent platforms never silently drop trailing errors or critical instructions past 10,000 characters.

## System Topology

```text
stdin / file / chunk stream / step list
  -> HookGuard (max_chars=8000, critical_prefix)
  -> Dual Backend:
       - Rust (hook-guard-rs): #![forbid(unsafe_code)], zero external crates,
         FIPS 180-4 SHA-256, persistent length-prefixed stdin/stdout worker
       - Python fallback: hook_guard.rust_core.fallback (1:1 parity)
  -> GuardResult (text, truncated, final_length, digest)
  -> CLI (`hook-guard [--ceiling N] [--prefix STR] [--check]`)
```

## Key Design Decisions

1. **Prefix Preservation + SHA-256 Digest:** Keeps `critical_prefix` intact and appends a deterministic FIPS 180-4 SHA-256 truncation digest whenever output exceeds `max_chars`.
2. **Zero-Overhead Non-Truncating Streams:** `HookGuard.stream()` reserves the trailer budget upfront using a tail buffer.
3. **JSON-Escaped Budget Accounting:** `HookGuard.sanitize_steps()` measures `json.dumps(step, ensure_ascii=False)` to account for escaped characters.

## Failure Modes & Mitigations (FMEA)

| Failure Mode | Impact | Mitigation |
| :--- | :--- | :--- |
| Silent truncation past 10k chars | Lost trailing errors/instructions | Hard 8,000-char ceiling with explicit digest trailer |
| Critical directive dropped | Policy violation by agent | `critical_prefix` preserved before body slicing |
| Escaped JSON inflates payload | Downstream hook overflow | Measure serialized `json.dumps(..., ensure_ascii=False)` |
| Rust worker unavailable | Runtime failure | Automatic 1:1 fallback in `hook_guard.rust_core.fallback` |

See also: [spec.md](spec.md), [ARCHITECTURE_AND_RATIONALE.md](ARCHITECTURE_AND_RATIONALE.md), and [COMPETITIVE_RESEARCH.md](COMPETITIVE_RESEARCH.md).

## System Topology & Dual-Plane Pipeline

```text
+-----------------------+     +----------------------------+     +-----------------------+
|  Input Payload / CLI  | --> |  Validation & Parsing      | --> |  Structured Receipt   |
|  Files / stdin / MCP  |     |  Deterministic Gate Rules  |     |  JSON / SARIF / Exit  |
+-----------------------+     +----------------------------+     +-----------------------+
                                           |
  -> Rust Worker (`rust/`, `#![forbid(unsafe_code)]`) / 1:1 Python Fallback
                                           v
                              +----------------------------+
                              |  Evidence & Audit Output   |
                              |  Zero Implicit Side-Effect |
                              +----------------------------+
```

## Module Layout

- `docs/` — Repository module directory.
- `examples/` — Repository module directory.
- `rust/` — Repository module directory.
- `scripts/` — Repository module directory.
- `src/` — Repository module directory.
- `tests/` — Repository module directory.

## Execution Flow & Invariants

1. **Deterministic Input Normalization:** Every input payload is normalized prior to evaluation so repeated runs produce identical digests and exit codes.
2. **Local-First Execution Boundary:** Core checks run offline in CI/CD without mandatory external cloud API calls or hidden network egress.
3. **Explicit Exit-Code Contract:** Exit `0` indicates conformance; non-zero exits signal actionable rule violations or malformed input.
4. **Read-Only Audit Default:** Inspection and validation commands never mutate source artifacts in place unless an explicit write flag is passed.
5. **Bounded Output Budget:** Machine-facing CLI/MCP payloads respect deterministic character ceilings suitable for agent hook consumption.
6. **Zero Implicit Secrets:** Reports redact or omit sensitive credential material from diagnostic output.
7. **Schema & Spec Alignment:** Behavioral rules mirror `docs/spec.md` (where present) and `README.md` CLI/API contracts.
8. **Fallback Parity:** Optional accelerated backends maintain exact behavioral parity with the pure-Python path.

## AIAG-VDA FMEA Failure Mode Matrix

| Failure Mode | Potential Effect | Severity | Occurrence | Detection | Mitigation |
| :--- | :--- | :---: | :---: | :---: | :--- |
| Malformed input payload | Crash or ambiguous exit code | High | Medium | High | Strict schema/type validation before rule evaluation |
| Rule drift between docs and code | False pass or false fail in CI | High | Low | Medium | Automated test suite + `docs/spec.md` alignment |
| Silent truncation of diagnostic output | Hidden critical violation | High | Low | High | Deterministic bounded summaries with explicit counts |
| Non-deterministic ordering of findings | Flaky diffs in PR checks | Medium | Low | High | Stable sorted output keys and deterministic hashing |
| Missing optional accelerator binary | Broken local/CI invocation | Medium | Medium | High | Automatic pure-Python fallback path |
| Misuse outside domain scope | Over-trusting static checks | Medium | Medium | Medium | Explicit `When NOT to Use` section in `README.md` |
| Unbounded input size / DoS | Excessive CPU or RAM usage | High | Low | Medium | Streaming or bounded size guards on input files |
| Stale rule catalog / standard edition | Regulatory or policy mismatch | High | Medium | Medium | Versioned catalog metadata & `CHANGELOG.md` tracking |

## Performance & Operational Notes

- **Cold Start:** Designed for fast single-invocation CLI execution inside pre-commit hooks and CI runners.
- **Memory Profile:** Bounded memory footprint proportional to the active input artifact size.
- **Concurrency:** Stateless per-invocation checks can run safely in parallel across disjoint files or repositories.
- **Observability:** Structured JSON / SARIF outputs integrate cleanly with GitHub Code Scanning and automated release gates.

## Verification Gates

Run the repository's native test and static-check toolchain before releasing:

```bash
# Example verification sequence (adapt to repo extras)
pytest -q
ruff check .
```

- Confirm `README.md`, `docs/ARCHITECTURE.md`, and `docs/COMPETITIVE_RESEARCH.md` agree on CLI flags and scope.
- Confirm no secrets, private tokens, or unredacted customer payloads exist in fixtures or examples.
- Track `hook-guard` (oss track) license compliance per `LICENSE` and any commercial companion terms.
