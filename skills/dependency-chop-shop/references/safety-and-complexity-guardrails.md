# Safety, Equivalence, and Complexity Guardrails

Cutting bloated software is high-leverage ONLY when the residual program is **at least as safe, at least as durable, semantically faithful, and asymptotically sound** as what it replaced.

## 1. Non-Negotiable Do-Not-Chop Boundaries

Push back explicitly — even if the user prompt demands "zero external dependencies" — on these four categories:

| Category | Why Naive Chopping Fails | Sanctioned Strategy |
|---|---|---|
| **Cryptography & TLS** (AES-GCM, ChaCha20, RSA/Ed25519, SHA-2/Argon2, TLS) | Timing side channels, nonce reuse, padding oracles, curve validation bugs | **KEEP** OS/runtime native crypto (`node:crypto`, OpenSSL, WebCrypto) or audited libs |
| **Auth Protocols** (JWT/JWS/JWE, OAuth2/OIDC, SAML, WebAuthn, session signing) | `alg: "none"`, RS256→HS256 public-key confusion, `crit` header bypass, non-canonical base64url, clock-skew / `nbf` / `exp` bugs | **KEEP** audited library with pinned `algorithms` allowlist, OR **SHRINK** to a smaller audited zero-dep RFC-compliant library (e.g., `jose`) |
| **Multi-Writer ACID & Consensus** (WAL crash recovery, MVCC, lock protocols, fsync barriers, Raft) | Partial writes on power loss, lost updates across processes, broken multi-table rollback, `SQLITE_BUSY` races | **KEEP** SQLite / Postgres / LMDB and specialize prepared statements + covering indexes around it |
| **Complex Untrusted Parsers** (PDF, ZIP/tar, PNG/JPEG/video, full HTML sanitization, XML/XXE) | Memory/CPU bombs, parser differentials, XSS bypasses, zip-slip path traversal | **KEEP** audited parser or isolate in sandbox; only chop for strictly bounded simple formats |

## 2. Complexity & Anti-DoS Gate

As Erik Meijer notes from complexity theory, deployable production algorithms live in a narrow tractable band:

- **Target ceiling:** $O(n)$ or $O(n \log n)$ time, $O(n)$ space.
- **Forbidden regressions when chopping:**
  - **Accidental $O(n^2)$ joins/lookups:** Replacing a SQL `JOIN` or indexed lookup with nested `.find()` / `.includes()` inside a loop. Always build a `Map` / `Set` index ($O(n + m)$) or use an indexed query.
  - **Catastrophic backtracking (ReDoS):** Nested quantifiers like `(a+)+$` or unanchored ambiguous alternations on untrusted user strings. Use linear-time character scans, bounded lengths, or RE2-safe patterns.
  - **Quadratic string/array reallocation:** Repeated `out = out + chunk` or `arr = [...arr, item]` inside loops. Use mutable accumulators / buffer joins.
  - **Unbounded memory/recursion:** Enforce explicit depth limits, payload size limits, and safe-integer bounds (`Number.isSafeInteger`).
- **Verification rule:** Test at realistic target scale (e.g., 50,000 rows, 100 KB adversarial strings) and inspect `EXPLAIN QUERY PLAN` for SQL queries.

## 3. Hostile-Input Hardening

When writing inline replacements in JavaScript/TypeScript or Python:
- **Prototype pollution (JS):** NEVER index a plain `{}` object with untrusted keys (`grouped[item.category]` breaks on `"__proto__"`, `"constructor"`, `"toString"`). Use `new Map()` or `Object.create(null)`, and check properties with `Object.hasOwn(obj, key)`.
- **Code injection:** Never emit `eval` or `new Function` in bespoke template/rule replacements.
- **Escaping parity:** Preserve HTML, SQL parameter binding (`?`), and shell argument-array escaping.

## 4. Exact Parity vs. Intentional Semantic Tightening

Differential testing against the original code will expose every behavioral delta. Categorize every delta cleanly:

1. **Unintended Drift (BUG — must fix):** Dropping Handlebars HTML escaping, changing error/null handling accidentally, altering tie-breaking or sort order unexpectedly, breaking valid inputs the original accepted.
2. **Intentional Semantic Tightening (ALLOWED — must document):** Strictly safer behavior on invalid/hostile inputs that the original handled dangerously or loosely:
   - Blocking `__proto__`/`constructor` key collisions via `Map`.
   - Enforcing `Number.isSafeInteger` instead of `Number.isInteger` (preventing precision loss above $2^{53}-1$).
   - Rejecting >254-char ReDoS email strings per RFC 5321.
   - Adding `busy_timeout` + `BEGIN IMMEDIATE` to eliminate silent `SQLITE_BUSY` races.

Every intentional tightening MUST be listed explicitly in the final report and covered by a dedicated test case.
