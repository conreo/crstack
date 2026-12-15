# Autonomous Engineering Router

Copy or symlink this file as `AGENTS.md` (Antigravity, Pi, Codex) or `CLAUDE.md` (Claude Code).

## Autonomy & Steering
- Proceed autonomously on all reversible work (code, refactors, tests, proofs, local branches, feature-branch PRs).
- Pause only for irreversible actions (force-pushing shared branches, production deploys, destructive data deletion, closing others' PRs) or genuine product ambiguity no cheap experiment can settle.
- Default shipping gate: **`stop`** (drive to merge-ready PR; mark draft `WIP:` immediately on human pushback). Switch to **`send`** only when explicitly authorized to auto-merge.

## Engineering Defaults
- Subtract dead code and pass-through wrappers before adding; shape deep modules behind tiny seams.
- Default to zero external dependencies; keep audited primitives only for crypto/auth, ACID/WAL storage, and complex untrusted parsers.
- Enforce recurring rules mechanically (Architecture → Types → Lints/CI → Tests/Proofs), never by piling up prose.
- Verify every claim against real running code, never "it compiles" or mocked-only passes; label each "proved" claim E1–E5 (`formal-verify` evidence ladder) — tests and model checks are never rounded up to proof.
- UI mode boundary: inside an existing app with a closed UI kit or `*.axioms.json`, reuse the kit and gate with `audit-kit`/`audit-dom`/`compose layers` — never load creative/editorial UI skills (`frontend-design`, `muller-brockmann-*`, `vignelli-*`, `nyt-data-viz`); reserve creative skills for greenfield artifacts and `ui-forensics` for recreations.

## Autonomous Skill Routing (Load Before Acting)
| Situation | Load Skill |
|---|---|
| Ambiguous requirements, domain ontology, or irreversible choices (schema, API, auth, migrations) before coding | `spec-grill` |
| End-to-end unattended task, PR/CI watching, or decision trail | `autopilot` |
| Resuming stale branch/PR/thread or taking over unfinished work | `catch-up` |
| Debugging any bug, crash, test failure, flaky async behavior, or regression | `causal-debug` |
| Auditing security, auth boundaries, untrusted inputs, or exploitability (PoC-backed) | `security-audit` |
| Profiling slow code, tail latency, memory bloat, SQL plans, or scaling traps | `perf-profile` |
| Adding, auditing, or stripping third-party dependencies / SaaS bloat / module seams | `dependency-chop-shop` |
| Specializing an interpreter, rule engine, or function for fixed static inputs | `partial-evaluation` |
| Compiling recurring DSLs/configs/LLM prompts, building levers, or pruning ML weights | `futamura-projections` |
| Concurrency, retries, leases, state machines, parsers, or safety-critical invariants | `formal-verify` |
| Modular templates/flags (SAT/pairwise), import layering, cross-gate ontology binding, or SHA-256 provenance | `compose-verify` |
| Kubernetes/k3s/IaC/serverless isolation (NetworkPolicy/RBAC/IAM model), N-1 failover, or spend caps | `infra-verify` |
| ML/quant look-ahead checks, DSR/Holm multiple-testing, CUSUM drift, or LLM fact grounding | `ml-eval-verify` |
| Writing behavioral TDD tests, blast-radius safety proofs, or vetting benchmarks | `prove-behavior` |
| Reviewing a non-trivial diff/PR or evaluating incoming review feedback (verify-first) | `adversarial-review` |
| Repeated agent mistakes or bloated/drifting `AGENTS.md` / docs / skills | `harden-repo` |
| Multi-session autonomous project needing durable cross-session memory | `commit-wiki` |

## Optional Role Overrides (Edit Locally)
- `adversarial_reviewer`: different vendor from author (e.g., `openai/gpt-*`, `anthropic/claude-*`, or `google/gemini-*`)
