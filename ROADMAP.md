# Roadmap & Ideas (`crstack` Ecosystem)

This document tracks high-leverage ideas across [`crstack`](https://github.com/conreo/crstack), [`crstack-gates`](https://github.com/conreo/crstack-gates), and [`crstack-ui`](https://github.com/conreo/crstack-ui), plus **explicit non-goals** so contributors know upfront what we intentionally refuse to build.

Ideas are prioritized by **mechanical enforcement leverage** (catching real agent failures automatically rather than adding prompt prose).

---

## 1. Near-Term Milestones (Active)

- [ ] **Merge active feature branches to `main` & cut `v1.0.0` synchronized tags** across `crstack` (`ontology-skills`), `crstack-gates` (`ontology-gate`), and `crstack-ui` (`contract-protocol-link`) so `main` is the default compatible baseline everywhere.
- [ ] **Blinded 3-replicate skill ablation suite (`scripts/run_skill_evals.py`):**
  - Extend the single-skill eval harness with an **integrated multi-skill routing & handoff suite** (testing real Turn-1 router selection across `spec-grill`, `system-architecture`, `causal-debug`, `formal-verify`, `adversarial-review`).
  - Add executable fixtures + negative controls (reversible work, unrelated review findings) for the recent global-optimum workflows (orthogonal candidate exploration, clean-room representation redesign, constrained optimization) and ablate any prose that fails to earn its tokens.
- [ ] **Real AST linter presets for JS/TS & Rust Functional Core purity:**
  - Ship copyable, zero-magic starter configs (ESLint `no-restricted-imports` / `no-restricted-globals`, Biome, and Rust `clippy.toml` `disallowed-methods` / `disallowed-types`) referenced by `system-architecture` and `harden-repo` so non-Python cores get real compiler/AST purity enforcement without hand-rolled parsers.

---

## 2. Exploratory Ideas (Contributions Welcome)

Have a concrete counterexample or prototype for one of these? Open an **Idea / RFC** issue before writing a large PR.

### `crstack-gates` (Zero-Dependency Python 3.10+ Stdlib Oracles)
- **Go & JVM dependency extractors for `compose layers` / `compose impact` / `compose path`:**
  - Follow the Cargo extractor's fail-closed inventory pattern (e.g., `go list -json ./...`, reconciling on-disk packages against reported module graphs).
- **Automated Model → SUT trace conformance runner for `contract.json`:**
  - Replay state-machine traces produced by `contract check` / `contract prove-tla` against a local HTTP/ASGI or SQLite handler and report observed vs. modeled refinement (`E4` sampled conformance, saving minimal failing prefixes + seeds).
- **Incremental `ontology.json` schema draft generators (optional offline scripts):**
  - Extract draft entities/columns/foreign keys from SQLite/Postgres DDL or JSON Schema into `ontology merge` (preserving certified items untouched).
- **Lean 4 & TLA+/TLC CI matrix:**
  - Optional GitHub Actions job running `contract prove-lean` and `contract prove-tla --mutant` in CI on PRs touching `proofs/`.

### `crstack` (Skills & Harnesses)
- **Automated stale-link & README-count sync check in `validate_skills.py`:**
  - Verify `README.md`, `README.zh-CN.md`, `docs/GUIDE.md`, and `docs/GUIDE.zh-CN.md` stay consistent with the live skill count and router line count.
- **Cross-harness router merge helper:**
  - Safe `--merge-router` mode in `scripts/install.sh` (using explicit fenced markers `<!-- crstack-router:start -->` / `<!-- crstack-router:end -->`) so users with custom `CLAUDE.md` / `AGENTS.md` files can update the router cleanly without `--force`.

### `crstack-ui` (Forward & Inverse UI Pack)
- **Multi-state interactive video capture (`ui-forensics`):**
  - Extend `capture` and region tracking from single-transition clips to multi-step interactive flows (hover → press → modal → dismiss), emitting a verified statechart skeleton for `axiomatic-ui`.
- **Optical / WebGL shader pushback diagnostics:**
  - Expand `check-stack` with explicit WebGL/Canvas vs. CSS/SVG capability boundaries and runnable Playwright frame-budget measurements.

---

## 3. Explicit Non-Goals (Save Yourself the PR)

These ideas come up often and are **intentionally rejected**:

| Rejected Idea | Why We Reject It |
|---|---|
| **Adding a 19th core skill** or raising the 1,300-token metadata / 50-line router ceiling | Context pollution degrades autonomous triggering across *every* turn. Fold new capabilities into existing skills or delete/merge an overlapping skill first. |
| **Adding third-party runtime dependencies to `crstack-gates`** | Zero-dependency Python 3.10+ stdlib guarantees instant offline CI runs with zero supply-chain drift. Heavy toolchains belong in optional domain packs (like `crstack-ui`) or existing native linters. |
| **Hand-rolling full JS/TS/JSX/Rust parsers inside `crstack-gates`** | Hand-rolled lexical parsers leak grammar corner cases. Use Python stdlib `ast` for Python, structured compiler output (`cargo metadata`, `go list -json`) for compiled languages, and real AST linters (ESLint/Biome/Clippy) for syntax rules. |
| **Generic "scorecard" gates** (architecture Pareto verifier, ledger stagnation detector, self-reported optimality-gap checker) | Arithmetic over self-assigned numbers or self-authored logs is trivially gameable math theater. Only add a gate when the witness or certificate can be independently checked against a real model or artifact. |
| **Hand-rolling crypto, auth, or multi-writer ACID storage** | Zero-dependency bias stops at audited security/durability primitives (`dependency-chop-shop` KEEP bar). |
| **Auto-merging PRs by default** | `stop` mode (merge-ready PR, auto-merge off) is the permanent safety default; `send` requires explicit human authorization per run. |
