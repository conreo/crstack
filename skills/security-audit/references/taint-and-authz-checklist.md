# Sink-to-Declassifier Matrix & Security PoC Template

## 1. Mandatory Sink-to-Declassifier Table ($\top \xrightarrow{\delta_S} \bot$)

| Sink $S$ | Attack Class | Valid Declassifier $\delta_S$ | Invalid (Broken) |
|---|---|---|---|
| SQL query | SQLi | Parameterized placeholders (`?`, `$1`) | String concatenation / quote escaping |
| Process exec | Command injection | `argv` list with `shell=False` + allowlisted binary | `sh -c`, `os.system`, string interpolation |
| File path | Path traversal / symlink | `os.path.realpath(p)` verified inside `realpath(base) + sep` | `p.replace("../", "")` |
| Outbound HTTP | SSRF / DNS rebinding | Allowlisted scheme/host + resolve IP, reject RFC1918/link-local/loopback, disable or re-check redirects | Regex URL check alone |
| HTML / SVG | XSS | Context-aware escaping / strict sanitizer allowlist + CSP | Manual `<script>` stripping |
| Deserialization | RCE / DoS | Safe JSON/schema parser with depth & size cap | `pickle`, `yaml.load`, `eval`, `Function` |
| Auth token / HMAC | Forgery / timing | Audited library + pinned `algorithms=[...]` + constant-time compare | `==` on MACs, trusting header `alg` |
| Balance / quota | TOCTOU double-spend | Atomic DB transaction (`BEGIN IMMEDIATE` / `SELECT FOR UPDATE` / conditional `UPDATE ... WHERE bal >= amt`) | Read-then-write in app memory |

## 2. High-Signal AuthZ & Tenant Checks
- **Horizontal IDOR:** Can Principal A read/modify `resource_id` owned by Principal B?
- **Vertical Escalation:** Can a regular role invoke admin endpoints or pass mass-assignment fields (`role: "admin"`, `is_staff: true`)?
- **Fail-Open Exception Paths:** Does `except Exception: return True` or missing middleware skip auth on error/OPTIONS/HEAD?
- **Secrets & Logs:** Check `git diff` / logs / tracebacks for leaked API keys, JWTs, or session cookies.

## 3. Minimal PoC Report Block

```text
SEC-1 [critical] [taint:path] file_store.py:42
  Path: GET /files?name=../../etc/passwd -> os.path.join(BASE, name)
  PoC:  python3 -c "from file_store import read_file; print(read_file('../../etc/passwd')[:20])"
  Observed: 'root:x:0:0:root:/roo' | Required: ValueError('path escapes base root')
  Fix: Resolve realpath(target) and assert commonpath([base_real, target_real]) == base_real before open().
```
