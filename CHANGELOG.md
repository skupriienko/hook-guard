# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
with secondary CalVer release tracking (`YYYY.MM.DD.N`).

## [1.1.2] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.1.1] - 2026-12-08

### Added
- Technical specification in `docs/spec.md` covering Python API, CLI, Rust worker protocol, and ceiling invariants.

### Changed
- Updated `pyproject.toml` metadata, `README.md` architecture reference and maintainer section, and synchronized `1.1.1` across Python and Rust manifests.

## [1.1.0] - 2026-11-03 (CalVer: 2026.11.03.1)

### Changed
- Refactored `HookGuard` with OOP structure, typed `GuardResult`, and streaming support.
- Added step sanitization for `injectSteps` agent workflows.
- Benchmarked 1,000,000 characters payload guarded safely in <0.05s.

## [1.0.0] - 2026-11-02 (CalVer: 2026.11.02.1)

### Added
- Initial public open-source release of `hook-guard` (Silent Truncation Defense & 8k Character Ceiling Protector).
- Protects agent hooks against platform silent drops (>10k chars truncated to 2k).
- Strict 8,000-character safety ceiling with adaptive compression and digest verification.
- Intelligent traceback and JSON payload collapsing.
- Zero-dependency wrapper usable via CLI pipe or subprocess.
- Full PEP 517/621 packaging (`pyproject.toml`, `setup.py`, `MANIFEST.in`, `src/*/py.typed`).
- Native Kilo Code / Kilo integration (`.kilo/kilo.jsonc`, `.kilo/rules/`, `.kilocoderules`).
- Developer tooling: Ruff linter, Mypy strict typing, pre-commit hooks, GitHub Actions CI matrix (Python 3.10–3.13).
- Comprehensive stress benchmarks under extreme concurrency (`tests/test_stress.py`).
- One-line deployment script (`install.sh`).
- Permissive MIT License.
