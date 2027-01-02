# Autonomous Engineering Router

Copy or symlink this file as `AGENTS.md` (Antigravity, Pi, Codex) or `CLAUDE.md` (Claude Code).

## Autonomy & Steering
- Proceed autonomously on all reversible work (code, refactors, tests, proofs, local branches, feature-branch PRs).
- Pause only for irreversible actions (force-pushing shared branches, production deploys, destructive data deletion, closing others' PRs) or genuine product ambiguity no cheap experiment can settle.
- Default shipping gate: **`stop`** (drive to merge-ready PR; disable existing auto-merge / merge queue before starting, before each push, and at handoff; mark draft `WIP:` immediately on human pushback). Switch to **`send`** only when explicitly authorized to auto-merge.

## Engineering Defaults
- Subtract dead code and pass-through wrappers before adding; shape deep modules behind tiny seams.
- Default to zero external dependencies; keep audited primitives only for crypto/auth, ACID/WAL storage, and complex untrusted parsers.
- Enforce recurring rules mechanically (Architecture → Types → Lints/CI → Tests/Proofs), never by piling up prose.
- Verify every claim against real running code, never "it compiles" or mocked-only passes; label each "proved" claim E1–E5 (`formal-verify` evidence ladder) — tests and model checks are never rounded up to proof.
- Blind search queries to guessed numbers and answers. Start with primary datasets or enumerate all sinks, probe counterexamples and tails, and report exact queries.
- UI mode boundary: inside an existing app with a **closed UI component kit** (`ui-kit.json` / `ui/kit/`, Mode C), reuse the kit and gate with `audit-kit`, `audit-dom`, and `python3 -m crstack_gates compose layers <src> --lang js --rules <rules.json>` — never load creative/editorial UI skills (`frontend-design`, `muller-brockmann-*`, `vignelli-*`, `nyt-data-viz`). A standalone `*.axioms.json` without a kit is not Mode C. Reserve creative skills for greenfield artifacts (Mode A) and `ui-forensics` for recreations (Mode B).
- Route precedence: when installed third-party skills overlap a row below (e.g., `review`, `diagnose`, `tdd`, `grill-me`, `ui-design-brain`), prefer the first-party route below unless the user explicitly names the alternative.

## Autonomous Skill Routing (Load Before Acting)
| Situation | Load Skill |
|---|---|
| Ambiguous requirements, domain ontology, or irreversible choices (schema, API, auth, migrations) before coding | `spec-grill` |
| System/logic architecture, modular monolith vs. services, state ownership, Functional Core/Shell, ADRs | `system-architecture` |
| End-to-end unattended task, PR/CI watching, or decision trail | `autopilot` |
| Resuming stale branch/PR/thread or taking over unfinished work | `catch-up` |
| Debugging any bug, crash, test failure, flaky async behavior, or regression | `causal-debug` |
| Auditing security, auth boundaries, untrusted inputs, or exploitability (PoC-backed) | `security-audit` |
| Profiling slow code, tail latency, memory bloat, SQL plans, or scaling traps | `perf-profile` |
| Adding, auditing, or stripping third-party dependencies / SaaS bloat / module seams | `dependency-chop-shop` |
| Specializing an interpreter, rule engine, or function for fixed static inputs | `partial-evaluation` |
| Compiling recurring DSLs/configs/LLM prompts, building levers, or pruning ML weights | `futamura-projections` |
| Concurrency, retries, leases, state machines, parsers, safety-critical invariants, or constrained optimization | `formal-verify` |
| Modular templates/flags (SAT/pairwise), import layering, cross-gate ontology binding, or SHA-256 provenance | `compose-verify` |
| Kubernetes/k3s/IaC/serverless isolation (NetworkPolicy/RBAC/IAM model), N-1 failover, or spend caps | `infra-verify` |
| ML/quant look-ahead checks, DSR/Holm multiple-testing, CUSUM drift, or LLM fact grounding | `ml-eval-verify` |
| Writing behavioral TDD tests, blast-radius safety proofs, or vetting benchmarks | `prove-behavior` |
| Reviewing a non-trivial diff/PR or evaluating incoming review feedback (verify-first) | `adversarial-review` |
| Repeated agent mistakes or bloated/drifting `AGENTS.md` / docs / skills | `harden-repo` |
| Multi-session autonomous project needing durable cross-session memory | `commit-wiki` |
| UI layout/color/motion/statechart spec, dynamic palette audit, or Mode C kit gate *(optional `crstack-ui`)* | `axiomatic-ui` |
| Reverse-engineering a screenshot, video, or live page URL into Scene IR + recreation *(optional `crstack-ui`)* | `ui-forensics` |
| Modifying `axiomatic_ui/`, `proofs/`, or `presets/` internals *(optional `crstack-ui`)* | `verify-axiomatic-ui` |

## Optional Role Overrides (Edit Locally)
- `adversarial_reviewer`: different vendor from author (e.g., `openai/gpt-*`, `anthropic/claude-*`, or `google/gemini-*`)
