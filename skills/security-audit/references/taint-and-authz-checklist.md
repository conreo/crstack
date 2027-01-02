# Sink-to-Endorser Matrix & Security PoC Template

**Terminology.** $`\{\text{trusted} \sqsubset \text{untrusted}\}`$ is an *integrity* lattice; raising trust through a sanitizer is **endorsement**. (*Declassification* is the confidentiality dual: releasing secret data to a public observer.) Taint tracking over this lattice is sound only for **explicit flows** (Schoepe, Balliu, Pierce, Sabelfeld, *Explicit Secrecy*, EuroS&P 2016); it does not establish non-interference.

## 1. Mandatory Sink-to-Endorser Table ($\top \xrightarrow{\delta_S} \bot$)

| Sink $S$ | Attack Class | Valid Endorser $\delta_S$ | Invalid (Broken) |
|---|---|---|---|
| SQL query | SQLi | Parameterized placeholders (`?`, `$1`) | String concatenation / quote escaping |
| Process exec | Command injection | `argv` list with `shell=False` + allowlisted binary | `sh -c`, `os.system`, string interpolation |
| File path | Path traversal / symlink | `os.path.realpath(p)` verified inside `realpath(base) + sep` | `p.replace("../", "")` |
| Outbound HTTP | SSRF / DNS rebinding | Allowlisted scheme/host + resolve IP, reject RFC1918/link-local/loopback, disable or re-check redirects | Regex URL check alone |
| HTML / SVG | XSS | Context-aware escaping / strict sanitizer allowlist + CSP | Manual `<script>` stripping |
| Deserialization | RCE / DoS | Safe JSON/schema parser with depth & size cap | `pickle`, `yaml.load`, `eval`, `Function` |
| Auth token / HMAC | Forgery / timing | Audited library + pinned `algorithms=[...]` + constant-time compare | `==` on MACs, trusting header `alg` |
| Balance / quota | TOCTOU double-spend | Atomic DB transaction (`BEGIN IMMEDIATE` / `SELECT FOR UPDATE` / conditional `UPDATE ... WHERE bal >= amt`) | Read-then-write in app memory |

### Channels Explicit-Flow Tracing Does Not Cover (check separately when the asset warrants it)
- **Implicit flows:** control flow branching on untrusted/secret data (`if secret: ...`), exceptions, and early returns.
- **Timing & termination:** non-constant-time comparison, data-dependent loops, crash/hang oracles, error-vs-success distinguishability.
- **Resource & storage side channels:** response size, cache state, log volume, rate-limit state.
- **Second-order flows:** data stored trusted-looking (DB rows, LLM outputs, queues, caches) and re-read later — re-label at read time.

## 2. High-Signal AuthZ & Tenant Checks
- **Horizontal IDOR:** Can Principal A read/modify `resource_id` owned by Principal B?
- **Vertical Escalation:** Can a regular role invoke admin endpoints or pass mass-assignment fields (`role: "admin"`, `is_staff: true`)?
- **Fail-Open Exception Paths:** Does `except Exception: return True` or missing middleware skip auth on error/OPTIONS/HEAD?
- **Secrets & Logs:** Check `git diff` / logs / tracebacks for leaked API keys, JWTs, or session cookies.

## 3. Minimal PoC Report Block

A PoC is an existence proof for one exploit, confirmed by a deterministic observation (file contents read, crash/sanitizer report, allowed-vs-denied status) — never by a model's assessment. The absence of a PoC is not evidence of safety. End every report with `coverage: <sinks examined>/<sinks enumerated>, findings: <PROVED>/<hypotheses tested>`.

```text
SEC-1 [critical] [taint:path] file_store.py:42
  Path: GET /files?name=../../etc/passwd -> os.path.join(BASE, name)
  PoC:  python3 -c "from file_store import read_file; print(read_file('../../etc/passwd')[:20])"
  Observed: 'root:x:0:0:root:/roo' | Required: ValueError('path escapes base root')
  Fix: Resolve realpath(target) and assert commonpath([base_real, target_real]) == base_real before open().
```
