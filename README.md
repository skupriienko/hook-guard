# hook-guard

[![CI](https://github.com/skupriienko/hook-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/hook-guard/actions)
[![Kilo Code Compatible](https://img.shields.io/badge/Kilo%20Code-Compatible-6366f1.svg)](https://kilo.org)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Types: Mypy](https://img.shields.io/badge/types-mypy-blue.svg)](https://mypy-lang.org/)

> **Silent Truncation Defense & 8,000 Character Ceiling Protector for AI Agent Hooks**  
> Protects against platform silent truncation traps (DOU-62577 finding: platforms silently drop hook stdout >10,000 chars down to 2,000 chars without notifying the LLM).

---

## 🚀 Key Highlights

- **Strict 8,000-Character Ceiling:** Prunes payloads with deterministic SHA-256 truncation warnings before platform boundaries are breached.
- **Critical Prefix Retention:** Preserves mandatory Gate 0 invariants and security directives at the top of the pruned output.
- **Streaming & Step Sanitization:** Supports chunked streaming pipes and `injectSteps` array filtering for agent hooks.
- **Native AI Tooling Integration:** Official first-class configuration for **Kilo Code**, **Claude Code**, **Cursor**, **Windsurf**, and **GitHub Copilot**.
- **Determinism & Performance:** Benchmarked guarding a 1,000,000 character payload in <0.05s.

---

## ⚡ Architecture & Workflow

```mermaid
flowchart TD
    HookOutput["Hook Stdout / Tool Payload"] --> Guard["HookGuard.pipe()"]
    Guard --> LengthCheck{"Payload <= 8,000 Chars?"}
    
    LengthCheck -- Yes --> PassThrough["Clean Payload (Unmodified)"]
    LengthCheck -- No --> CeilingPruner["Ceiling Pruner & Digest Generator"]
    
    CeilingPruner --> RetainPrefix["Preserve Critical Invariant Prefix"]
    RetainPrefix --> InjectWarning["Inject Truncation Warning (sha256 digest)"]
    InjectWarning --> SafePayload["Safe Payload (<= 8,000 Chars)"]
```

---

## 📦 Installation

```bash
# Clone and install in editable mode
git clone https://github.com/skupriienko/hook-guard.git
cd hook-guard
bash install.sh
```

Or install via `pip`:
```bash
pip install -e .
```

---

## 🛠️ CLI Usage

```bash
# Pipe any agent hook command through hook-guard
cat large_log.txt | hook-guard --prefix "[CRITICAL INVARIANT: Zero PII Leakage]"

# Run self-diagnostic check
hook-guard --check
```

---

## 🐍 Python API

```python
from hook_guard import HookGuard, GuardResult

guard = HookGuard(max_chars=8000)

raw_output = "System status: OK\n" + ("Log entry\n" * 5000)
result: GuardResult = guard.pipe(
    raw_output,
    critical_prefix="[CRITICAL: Do not leak bot tokens]"
)

print(f"Truncated: {result.truncated}")
print(f"Final length: {result.final_length} chars")
print(result.text[:200])
```

---

## 🤖 AI Tools Compatibility Matrix

| AI Environment | Integration Type | Path / Configuration |
| :--- | :--- | :--- |
| **Kilo / KiloCode** | Native Rules & Tools | `.kilo/kilo.jsonc` & `.kilo/rules/hook-guard.md` |
| **Cursor** | Project Rules | `.cursorrules` / `.kilo/rules/` |
| **Claude Code** | CLI & Sub-loops | Direct tool call via `hook-guard` |
| **Windsurf** | Agent Rules | `.windsurfrules` |
| **Aider / Copilot** | CLI Utilities | Standard shell execution |

---

## 🧪 Testing & Stress Benchmarks

```bash
# Run pytest stress test suite (1,000,000 chars guarded in <0.05s)
pytest -v tests/test_stress.py
```

---

## 📄 License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)
