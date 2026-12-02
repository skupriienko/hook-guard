# Usage and Examples

## CLI Commands

```bash
cat large_log.txt | hook-guard --prefix "[CRITICAL: Zero PII]" --ceiling 8000
hook-guard --check
```

## Python API

```python
from hook_guard import HookGuard

guard = HookGuard(max_chars=8000)
res = guard.pipe("log..." * 5000, critical_prefix="[CRITICAL]")
assert res.final_length <= 8000
```
