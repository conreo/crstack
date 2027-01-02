# `crstack` Guide

**English** | [简体中文](GUIDE.zh-CN.md)

This guide explains how `crstack` works under the hood, when each piece fires, what it refuses to do, and how to understand partial evaluation and the Futamura projections without a compiler textbook.

---

## 1. How Autonomous Triggering Actually Works (No Magic)

If you only drop `SKILL.md` files into `~/.claude/skills/` or `~/.agents/skills/`, harnesses inject only each skill's `name` and `description` at startup. On descriptions alone, models frequently **undertrigger** workflow skills because they assume they can just start editing code directly.

`crstack` solves this with three light layers instead of bloated prompts:

1. **No `disable-model-invocation` gates:** Every skill in `crstack` stays model-invocable so the agent can pull it in whenever a task matches.
2. **One tiny Turn-1 router ([`templates/AGENTS.md`](../templates/AGENTS.md)):** 45 lines mapping concrete situations (`ambiguous one-way doors`, `system/logic architecture & Functional Core`, `debugging crashes/regressions`, `security audits`, `performance profiling`, `modular SAT/layering/provenance`, `k3s/serverless topology & failover`, `ML/LLM causality & drift`, `adding/stripping dependencies`, `concurrency/lease races/constrained optimization`, `reviewing a diff before shipping`) directly to exact skill names, keeping all 18 core skills + router around **~2,419 tokens** total always-on context (run `python3 scripts/validate_skills.py` for the current count; excludes optional `crstack-ui` or third-party skills).
3. **Mechanical gates over prose (`harden-repo`):** Any rule that must *never* be broken (stdlib-only core folders, forbidden `eval()`, type coverage, formal check reruns) gets compiled into AST checks, types, or CI — not another paragraph of prompt text.

---

## 2. Partial Evaluation & Futamura Projections — Explained Simply

Three skills in `crstack` (`partial-evaluation`, `dependency-chop-shop`, and `futamura-projections`) share one core idea from computer science that becomes wildly practical once AI agents can write and verify code cheaply.

### What is Partial Evaluation?
Imagine a general function taking **two inputs**:
1. Something **fixed today** (a config file, a schema, a rule list, a framework subset).
2. Something that **changes at runtime** (each user request, row, or sensor reading).

Partial evaluation pre-computes everything it can using input #1, throws away the general machinery you don't need, and outputs a **lean custom program** that only asks for input #2.

- *Tiny example:* A loop `power(n, x)` specialized for fixed `n = 3` erases the loop and `n` completely, leaving `x * x * x`.
- *Real-world example:* Your service imports all of `lodash`, `zod`, and `handlebars` just to run two helper calls, one 4-field schema, and one 5-line email template. Specializing those static pieces inline deletes thousands of files and CVEs while keeping exact behavior (verified side-by-side against the original before uninstalling!).

### What are the 3 Futamura Projections?
Think of an interpreter (or an LLM with a long system prompt) as a chef re-reading a 5-page recipe from scratch for every single customer. The three Futamura projections are just **three levels of zooming out**:

| Level | Plain English | Real Example | When to Use It |
|---|---|---|---|
| **0th (No projection)** | Just interpret / call the LLM every time | Low-volume ad-hoc prompt | Rules change every request, or volume is tiny |
| **1st Projection** | Freeze *today's* rules (or target domain/class subset) into the interpreter/model → **one fast standalone program** | Turn `rules.yaml` + LLM prompt into `compiled_rules.py`, or prune a pretrained 10-class MLP (`0–9`) down to `0–4` (1st-projection-style forward-pass specialization) | Rules or target input domain are fixed, traffic is high |
| **2nd Projection** | Freeze the *rule format* into the specializer → **a reusable compiler** ("build the lever") | Build `rules_compiler.py` + SHA-256 cache so teams can edit `rules.yaml` every Monday and auto-compile in 1 ms | Specs, schemas, or migrations keep arriving repeatedly |
| **3rd Projection** | Feed the specializer into *itself* → **compiler-generator (`cogen`)** | Generate compilers across multiple DSLs from interpreter/language definitions (checked by an external oracle) | Multiple DSLs need compilers repeatedly |

**Critical safety detail in `futamura-projections`:**
- When compiling an LLM prompt that mixes deterministic rules and a fuzzy `semantic_predicate`, the residual semantic boundary **fails closed** by default (`MissingSemanticOracleError`) if no LLM/oracle is configured — it never silently returns `False` and misroutes high-priority traffic.
- When pruning neural weights using Interval Bound Propagation (e.g., dead ReLUs under `x >= 0`), the input-domain precondition is explicitly declared and guarded, and lossy quantization (`fp16`/`int8`) is rejected whenever minimum logit margins are too tight.

---

## 3. Capability Boundaries: What `crstack` Will and Won't Do

### Built to Do Autonomously
- **Interactive one-way-door scoping (`spec-grill`)** when irreversible choices (DB schemas, API contracts, auth boundaries) are genuinely ambiguous — while skipping ceremony on reversible edits.
- **Causal fault localization (`causal-debug`)** via boundary bisection, `ddmin` input shrinking, `git bisect`, origin + sink guards, live-outage mitigation, and a 3-attempt convergence stop gate.
- **Proof-by-exploit security audits (`security-audit`)** via explicit-flow taint tracing (integrity lattice), fail-closed AuthZ predicates, and runnable PoC exploits.
- **Measure-first performance profiling (`perf-profile`)** via Amdahl's law, empirical scaling exponents ($\hat{\alpha}$), flamegraphs/`EXPLAIN QUERY PLAN`, and `p95`/`p99` order statistics.
- **Modular composition, layering & provenance (`compose-verify`)** via feature-model SAT/budgets, 100% pairwise covering arrays, Tarjan SCC forbidden-import checks, and SHA-256 lineage manifests.
- **Infrastructure topology & failover verification (`infra-verify`)** via NetworkPolicy/RBAC/IAM graph-cut isolation proofs, exact integer N-1 failover bin-packing, reconciler idempotency, and hard serverless spend bounds.
- **Causal statistical & AI-pipeline verification (`ml-eval-verify`)** via point-in-time causality (`available_at <= decision_at`), Deflated Sharpe / Holm–Bonferroni multiple-testing bounds, two-sided CUSUM drift circuit breakers, and grounded-fact set inclusion.
- Drive a feature, refactor, or bugfix end-to-end (`autopilot` `stop` mode) with an append-only `decisions.tsv` trail and a 30-second human steering summary.
- Catch real concurrency/retry/state-machine bugs via exhaustive model checking (`formal-verify`), render the shortest counterexample in plain-English Mermaid, and keep verification synced to `sync_commit`.
- Strip bloated third-party libraries into deep minimal-seam modules (`dependency-chop-shop`) with a pre-deletion differential oracle and $O(n)$ / $O(n \log n)$ scale verification.
- Run proof-or-drop cross-vendor reviews (`adversarial-review`) that separate Spec alignment from real bugs and discard unproven speculation and style nits.
- Turn recurring agent mistakes into architectural/type/lint/CI gates (`harden-repo`) and prune bloated agent docs.

### Hard Refusals (Built-In Brakes)
- **No hand-rolled crypto, TLS, or JWT parsing** just to chase zero dependencies (retains audited primitives with pinned algorithms unless formally verified).
- **No replacing multi-writer ACID/WAL storage with flat JSON files** (retains SQLite/Postgres and specializes prepared statements, `BEGIN IMMEDIATE`, `WAL`, and covering indexes around it).
- **No weakening invariants or models** to make a failing formal check pass.
- **No silent semantic drift** (e.g., dropping Handlebars HTML escaping, changing IEEE-754 summation without documenting it, or swallowing missing semantic oracles).
- **No irreversible actions without permission** (auto-merging in `stop` mode, force-pushing shared branches, prod deploys, deleting data, `--admin` bypasses).

### Intentionally Out of Scope (Kept Out to Prevent Pollution)
- Heavyweight issue-tracker ceremony (Linear/Jira ticket factories) or mandatory brainstorming on obvious reversible edits.
- Slack/webhook bot automations or IDE-specific plugins.
- Full GPU pretraining or LoRA fine-tuning pipelines.
- Language- or framework-specific style guides (put those in each repo's own linters and CI via `harden-repo`).

---

## 4. Day-to-Day Workflow Recipes

### Overnight / Unattended Feature or Bugfix (`stop` mode)
> *"Fix the memory leak in `worker.py`, prove it with a reproduction, get a cross-model review, open a PR, watch CI, and leave it ready for me to merge."*

1. `autopilot` sets a checkable exit predicate and creates a feature branch.
2. `causal-debug` isolates the earliest failing boundary $i^*$ and root cause, then `prove-behavior` pins it with a seam regression test (red → green) and proves blast radius at Level 4/5 ($t_{\text{verify}} > t_{\text{edit}}$).
3. `adversarial-review` runs separate Spec and Bugs passes (optionally through an independent reviewer, different vendor when available) and fixes only proven findings.
4. `autopilot` opens the PR, watches CI event-driven, logs inflection points to `decisions.tsv`, un-watches once green, and hands back a 30-second summary.

### Switching to Auto-Merge (`send` mode)
Say `"full send"` or `"merge when green"` explicitly — or change the default line in your local `AGENTS.md`. Even in `send` mode, `autopilot` re-checks base-branch freshness (`git fetch`, not `BEHIND`/`DIRTY`), refuses `--admin`, and pauses on anything outside the grant.

### Keeping Repo Instructions Lean Over Time
Whenever you catch yourself correcting an agent for the same mistake twice:
> *"Agents broke our core import boundary twice this week — harden the repo and trim `AGENTS.md`."*

`harden-repo` implements the check at the highest possible level (Architecture → Types → AST/Lint/CI with replacement hint → Test), proves it catches a real violation, deletes the replaced prose, and updates the compact Rule-to-Enforcement Table.

---

## 5. Making `crstack` Yours

1. Edit your installed `AGENTS.md` / `CLAUDE.md` to set your preferred cross-vendor `adversarial_reviewer` model and default `stop` / `send` preference.
2. Keep repo-specific conventions in each repo's own linters, compiler flags, and project-local `.agents/skills/verify-*` checks — not in global prose.
3. Whenever you edit a skill in your fork of `crstack`, run `python3 scripts/validate_skills.py` to guarantee you haven't broken links, eval coverage, or the anti-pollution token budget.
