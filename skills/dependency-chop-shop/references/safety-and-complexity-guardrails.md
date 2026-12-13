# Safety, Equivalence, and Complexity Guardrails

Cutting bloated software is high-leverage only when the residual program is **at least as safe, at least as durable, semantically faithful, and asymptotically sound** as what it replaced.

## 1. Non-Negotiable Do-Not-Chop Boundaries

Push back explicitly — even if the user prompt demands "zero external dependencies" — on these four categories:

| Category | Why Naive Chopping Fails | Sanctioned Strategy |
|---|---|---|
| **Cryptography & TLS** (AES-GCM, ChaCha20, RSA/Ed25519, SHA-2/Argon2, TLS) | Timing side channels, nonce reuse, padding oracles, curve validation bugs | **KEEP** OS/runtime native crypto (`node:crypto`, OpenSSL, WebCrypto) or audited libs |
| **Auth Protocols** (JWT/JWS/JWE, OAuth2/OIDC, SAML, WebAuthn, session signing) | `alg: "none"`, RS256→HS256 public-key confusion, `crit` header bypass, non-canonical base64url, clock-skew / `nbf` / `exp` bugs | **KEEP** audited library with pinned `algorithms` allowlist, or **SHRINK** to a smaller audited zero-dep RFC-compliant library (e.g., `jose`) |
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
- **Prototype pollution (JS):** Never index a plain `{}` object with untrusted keys (`grouped[item.category]` breaks on `"__proto__"`, `"constructor"`, `"toString"`). Use `new Map()` or `Object.create(null)`, and check properties with `Object.hasOwn(obj, key)`.
- **Code injection:** Never emit `eval` or `new Function` in bespoke template/rule replacements.
- **Escaping parity:** Preserve HTML, SQL parameter binding (`?`), and shell argument-array escaping.

## 4. Exact Parity vs. Intentional Semantic Tightening

Differential testing against the original code exposes the behavioral deltas **your inputs reach** — it is test evidence (class E4, `formal-verify` §0), not a proof of equivalence. Drive it with a generator shown to cover every branch of the bespoke code (plus the original's documented edge cases), report cases run and coverage, and categorize every delta cleanly:

1. **Unintended Drift (BUG — must fix):** Dropping Handlebars HTML escaping, changing error/null handling accidentally, altering tie-breaking or sort order unexpectedly, breaking valid inputs the original accepted.
2. **Intentional Semantic Tightening (allowed — must document):** Strictly safer behavior on invalid/hostile inputs that the original handled dangerously or loosely:
   - Blocking `__proto__`/`constructor` key collisions via `Map`.
   - Enforcing `Number.isSafeInteger` instead of `Number.isInteger` (preventing precision loss above $2^{53}-1$).
   - Rejecting >254-char ReDoS email strings per RFC 5321.
   - Adding `busy_timeout` + `BEGIN IMMEDIATE` to eliminate silent `SQLITE_BUSY` races.

Every intentional tightening must be listed explicitly in the final report and covered by a dedicated test case.

## 5. Licence, Provenance & Patch Ownership

Chopping a dependency moves three obligations from the upstream maintainers to you:

- **Licence.** Inlining or re-implementing a slice does not erase the original licence. Copied or closely derived code keeps its notices and terms (MIT/BSD/Apache attribution, LGPL/GPL copyleft). A rewrite produced by a model that was trained on the library — or by an agent that read its source during the task — is **not automatically a clean-room implementation**; low textual similarity does not settle the derivative-work question. Default: keep the original licence obligations for the replaced slice and flag anything copyleft for human/legal review before relicensing. Do not reason from "AI-generated code cannot be protected": purely machine-generated material may lack protection, but human-authored and human-arranged portions (yours and upstream's) remain protected. This is engineering hygiene, not legal advice.
- **Provenance record.** In the chop report, state per package: licence, whether upstream source was read/copied/ported or behaviour was reconstructed from docs + differential tests, the model/agent that wrote the replacement, and the commit of the original used as oracle.
- **Security patches.** The bespoke slice no longer receives upstream fixes, and vulnerability scanners keyed on package names will stop flagging it. Record `replaces: <package>@<version>` next to the bespoke module, subscribe to that package's advisories (GHSA/OSV/CVE feed), and for each new advisory check whether the replaced slice reproduces the flaw (add a regression test either way).
- **When this tips the decision to KEEP:** security-sensitive or fast-moving packages with frequent advisories, copyleft packages you cannot comply with after inlining, and any slice you could not fully specify — replacement quality tracks specification completeness, so an under-specified slice stays a dependency.
