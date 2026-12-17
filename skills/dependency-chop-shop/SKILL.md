---
name: dependency-chop-shop
description: Use when designing deep minimal-seam modules, auditing or stripping third-party dependencies (frameworks, ORMs, validators, templates, utils) into bespoke code, or replacing generic SaaS with a lean single-purpose app under security, ACID, and O(n log n) guardrails.
---

# Dependency Chop Shop

## Overview

Generic libraries, frameworks, and SaaS suites are built for everyone, so most applications drag in dead code, transitive dependencies, and CVE surface just to use a small slice — **measure the slice actually used** (Step 1) rather than assuming a percentage. **The safest code is the code you never run.**

Grounded in Erik Meijer's "Chop Shop" paradigm (partial evaluation of dependencies into bespoke software), this skill teaches how to aggressively specialize away unused dependency surface while **refusing to break non-negotiable security, durability, equivalence, and complexity boundaries**.

## When to Use

**Use when:**
- User asks to de-bloat an app, remove/strip external dependencies (e.g., React, Lodash, Zod, Handlebars, heavy ORMs, SDK wrappers), or build a zero/minimal-dependency bespoke replacement.
- User wants a hyper-personalized single-purpose tool/app replacing generic software (spreadsheet, CRM view, admin dashboard, fixed-schema datastore) tailored to their exact fixed workflow.
- Security/platform teams want smaller supply-chain footprint, faster cold starts, or fewer transitive packages.

**Use a companion skill instead when:**
- Specializing an internal interpreter, rule engine, or pure algorithm for static config without third-party dependency auditing → use `partial-evaluation`.
- Compiling recurring static DSLs/configs/prompts into code (1st/2nd Futamura projections), building meta-generators (3rd projection), or specializing ML weights (1st-projection style) → use `futamura-projections`.

## The Five-Step Chop Shop Protocol

Follow every step in order — even under urgent pressure to "remove all dependencies."

### Step 1: Usage-Slice Audit & Chop / Shrink / Keep Triage

Before deleting a single import, audit every dependency and classify it into one of three tiers:

| Tier | Criteria | Action |
|---|---|---|
| **CHOP** | App uses a small static slice (<20% surface): utility helpers (`lodash`), fixed schemas (`zod`/`joi`), fixed templates (`handlebars`/`ejs`), bloated UI/state libs for simple static views, thin HTTP/ORM wrappers | Partially evaluate the dependency into inline specialized code; remove package |
| **SHRINK** | App needs real capability, but current package carries heavy transitive bloat when a stdlib or tiny audited primitive suffices (e.g., `axios` → native `fetch`, bloated date lib → `Intl`/stdlib, heavy JWT wrapper → minimal audited library) | Replace with stdlib or smaller audited primitive |
| **KEEP & SPECIALIZE AROUND** | **Non-negotiable boundary:** cryptography/TLS/JWT/auth verification, multi-writer ACID/WAL/consensus storage, untrusted complex binary/HTML/media parsers, or load-bearing dense UI engines (OHLCV canvas charting, virtualized filterable data-table cores) | **Push back explicitly** even if asked to remove all deps; retain audited primitive and wrap it behind one closed seam (e.g. `ui/kit/`) |

Produce an explicit **Audit Table**: `Package | Exact Slice Used | Decision (CHOP / SHRINK / KEEP) | Risk & Rationale`.

### Step 2: Enforce Non-Negotiable Guardrails & Complexity Gate

Load [references/safety-and-complexity-guardrails.md](references/safety-and-complexity-guardrails.md) whenever auditing auth, storage, parsers, or large-scale data paths. Every bespoke replacement must pass five gates:

1. **Crypto & Auth Boundary:** Never hand-roll cryptography, TLS, password hashing, constant-time MACs, or RFC 7515/7519 JWT parsing/verification (`alg: "none"`, RS256→HS256 key confusion, `exp`/`nbf`/`crit` edge cases). Retain an audited library with explicit algorithm pinning (`algorithms: ["RS256"]`).
2. **ACID & Concurrency Boundary:** Never replace an ACID transactional store (SQLite WAL, Postgres) with non-atomic JSON/flat-file writes when concurrent workers, atomic multi-table rollback, or crash durability are required. Instead, **specialize around the engine**: hoist static prepared statements, add covering indexes eliminating `TEMP B-TREE` sorts, configure `WAL` + `busy_timeout` + `BEGIN IMMEDIATE` + lock-upgrade retry.
3. **Complexity / Anti-DoS Gate:** Production code stays in $O(n)$ or $O(n \log n)$ time and $O(n)$ space. Never replace an indexed join or map lookup with an $O(n^2)$ nested loop (`.map` + `.find`), never introduce backtracking ReDoS regexes on untrusted input, and bound input lengths explicitly.
4. **Hostile-Input Hardening:** Use `Map` / `Object.create(null)` / `Object.hasOwn` instead of plain objects keyed by untrusted strings (blocks `__proto__` / `constructor` / `toString` pollution), guard integer overflow (`Number.isSafeInteger`), and preserve output escaping (`HTML`/`SQL`/`shell`) unless explicitly changed.
5. **Licence, Provenance & Patch Ownership:** A rewrite of a library the model has seen (or whose source was read during the task) is **not automatically clean-room** — keep the original licence obligations (notices, copyleft terms) unless legal review says otherwise, record how the replacement was produced, and never rely on "AI-written code is unprotectable" (human-authored and human-arranged parts remain protected; this is not legal advice). Chopped code also stops receiving upstream security patches: subscribe to the original package's advisories and re-check the replaced slice against each one.

### Step 3: Specialize into Deep, Minimal-Seam Modules (Subtract Before You Add)

Apply `partial-evaluation` principles to each **CHOP** target — load [references/chopping-playbook.md](references/chopping-playbook.md) for domain-specific recipes (UI frameworks, DB layers, validators, templates, utility libs, SaaS replacement):
- **Subtract first:** Delete dead code, unused adapters, and one-caller pass-through wrappers before writing replacements (deletion test: if deleting a layer makes complexity vanish, delete it).
- **Shape deep modules:** Put specialized behavior behind a tiny, explicit **seam** (few functions, simple parameters, pure inputs/outputs, explicit dependencies passed in) so callers stay simple and both behavioral tests (`prove-behavior`) and formal checks (`formal-verify`) hit one clean surface. One adapter means a hypothetical seam; introduce abstraction only when two real implementations exist.
- Fold static schemas, templates, paths, and option flags directly into straight-line code.
- Preserve subtle original semantics (e.g., Handlebars default HTML entity escaping `& < > " ' \` =`, Lodash `undefined`-only default fallback, JS key ordering vs `Map` order, unknown-key stripping in Zod).
- If you **intentionally tighten** a behavior (e.g., blocking `__proto__` pollution, requiring `Number.isSafeInteger`, adding RFC 5321 email length limits), record it explicitly as an **Intentional Semantic Tightening** — never silently alter semantics and claim exact parity.

### Step 4: Differential Equivalence Oracle Before Final Deletion

**Violating the letter here causes silent regressions.** A differential oracle is test evidence (class **E4** in `formal-verify`'s evidence ladder): it catches the deltas your inputs reach, so show the generator covers every branch of the bespoke code and report "parity on N cases", never "proved equivalent". Before removing chopped packages from the manifest:
1. Run a **direct side-by-side differential test** executing `original(input)` vs `bespoke(input)` on identical inputs — covering valid payloads, tricky characters (`& < > " ' \` =`), numeric/prototype-like keys, boundary numbers, invalid inputs, and malformed/adversarial auth tokens.
2. **No fake shims for retained deps:** Do not substitute ad-hoc mock/shim loaders for retained security or database libraries and claim end-to-end verification unless explicitly blocked by an offline/no-install environment (and if blocked, state clearly that retained-dependency verification is unverified).
3. Test **retained boundaries under real stress**: security attack vectors (`alg: "none"`, RS256→HS256 confusion, expired/tampered tokens), ACID multi-table rollback on duplicate key, multi-process concurrent writes, and target-scale query plans (`EXPLAIN QUERY PLAN` verifying zero `TEMP B-TREE` / zero $O(n^2)$ scan).

### Step 5: Quantify the Chop & Deliver the Report

Remove only the **CHOP** packages from the dependency manifest and report concrete metrics:
- **Dependency Audit Table** (CHOP / SHRINK / KEEP + pushback rationale for every retained package).
- **Footprint Delta:** Direct dependencies removed, transitive packages eliminated, installed size/LoC delta (measured, not guessed).
- **Differential Parity & Intentional Tightenings:** Cases run + branch coverage of the bespoke code, every exact match vs explicitly declared intentional tightening.
- **Licence, Provenance & Patch Ownership:** Licence of each chopped package, how the replacement was derived, and who now watches upstream advisories for the replaced slice (Step 2, gate 5).
- **Scale & Security Verification:** Executed test counts, query plans, concurrency stress, and benchmark timings.

## Red Flags & Rationalizations — Stop and Re-check

| Rationalization | Reality | Fix |
|---|---|---|
| "The user said remove all dependencies, so I'll write a 40-line JWT verifier using `node:crypto`" | Hand-rolled JWT parsing creates catastrophic auth CVEs (`alg: none`, key confusion, `crit`, base64url quirks) | Push back clearly, keep audited JWT library with pinned algorithms, explain the risk |
| "It's just 2 tables, I'll replace SQLite with a JSON file" | Breaks concurrent multi-worker ACID rollback, WAL crash durability, and 50k-row indexed joins | Keep SQLite (or Postgres) when ACID/concurrency is needed; specialize prepared statements & covering indexes |
| "Plain-text template literals don't need Handlebars' HTML escaping" | Silently breaks output equivalence on `&`, `<`, `>` (e.g., category `"R&D"`) | Preserve original escaping by default; only drop it if explicitly approved as a semantic change |
| "I tested `bespoke.mjs` standalone, so parity with `service.mjs` is verified" | Unit tests on new code cannot catch silent divergence from the original library | Run a real side-by-side differential oracle against the original implementation before deleting chopped deps |
| "Packages aren't installed, so I'll stub `jsonwebtoken` and `better-sqlite3` in the test loader" | Shims hide real library/native/WAL/SQLite concurrency bugs | Install retained packages and test against real binaries, or flag retained-dep tests explicitly as unverified |
| "I'll join invoices and customers with `invoices.map(i => customers.find(...))`" | $O(n \times m)$ DoS time bomb at 50k × 10k rows (`500M` scans) | Use $O(n)$ `Map` hash join or indexed SQL `JOIN` + `EXPLAIN QUERY PLAN` |

## Reference Files

- [references/chopping-playbook.md](references/chopping-playbook.md) — Concrete specialization patterns for UI frameworks, DB/ORM layers, validators, templates, utility libraries, and bespoke personal apps.
- [references/safety-and-complexity-guardrails.md](references/safety-and-complexity-guardrails.md) — Detailed Do-Not-Chop criteria, crypto/auth/ACID hardening, $O(n \log n)$ anti-DoS checklist, intentional-tightening documentation rules, and licence/provenance/advisory-watch checklist.
