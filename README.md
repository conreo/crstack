<p align="center">
  <img src="assets/logo.svg" width="80" height="80" alt="crstack logo">
</p>

<h1 align="center">crstack</h1>

<p align="center">
  <strong>A compact, 18-skill stack for autonomous coding agents.</strong><br>
  Formal verification, minimal-to-zero dependencies, and zero context pollution — built so the agent runs on its own and you steer only when needed.
</p>

<p align="center">
  <strong>English</strong> | <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  Works with <strong>Claude Code</strong> · <strong>Antigravity</strong> · <strong>Pi (<code>pi-coding-agent</code>)</strong> · <strong>Codex</strong> · any <a href="https://agentskills.io">Agent Skills</a> harness
</p>

---

## Why `crstack` Exists

Most AI coding setups fail in one of two ways:

1. **Context pollution:** People install 50–100 skills and 1,000-line `CLAUDE.md` files. Half the rules contradict each other, the always-on metadata burns thousands of tokens every turn, and the model quietly ignores most of it.
2. **Speed without brakes:** Turning an agent loose without hard verification turns it into a slop generator — dragging in heavy npm/pip dependencies for five lines of logic, shipping mocked tests that pass when real behavior breaks, and silently introducing races or regressions while you aren't watching.

**`crstack` takes the opposite approach:**

- **Hard ceiling of 18 orthogonal skills** (run `python3 scripts/validate_skills.py` for the live char/4 count — currently **~1,211 tokens** of skill metadata + one 45-line [`AGENTS.md`](templates/AGENTS.md) router ≈ **~2,419 tokens total** for the core pack alone, excluding optional `crstack-ui` or third-party skills). Everything mechanical belongs in types, lints, CI, and proofs — never in extra markdown prose.
- **Autonomous by default, safe to walk away from:** No `disable-model-invocation` walls blocking autonomous reach. The agent proceeds on reversible work, logs an auditable `decisions.tsv`, watches CI without polling, and defaults to **`stop` mode** (ready-to-merge PR; auto-marks `WIP:` immediately if you push back). It pauses on irreversible actions.
- **Proof over vibes:** Exhaustive formal checks (direct-code BFS, TLA+/TLC, Kani/CBMC/Z3, Lean 4) rendered as plain-English Mermaid diagrams, behavioral vertical-slice tests at real seams, and cross-vendor adversarial reviews where a finding only survives if running code proves it. **"Proved" is never rounded up:** every claim names its evidence class — E1 machine-checked universal proof, E2 checked certificate/instance, E3 exhaustive over a stated finite model, E4 empirical test, E5 estimate under stated assumptions — plus the model it is about and how that model is tied to the code ([evidence ladder](skills/formal-verify/references/tool-selection-and-sync.md)).
- **Zero-dependency bias without recklessness:** Grounded in Erik Meijer's "Chop Shop" software-specialization thesis and Jones, Gomard, and Sestoft's [*Partial Evaluation and Automatic Program Generation*](https://www.cs.utexas.edu/~novak/jonesgomardsestoft.pdf) (1993). Strip 90%-unused libraries, frameworks, and expensive LLM prompts down to lean bespoke code — while **refusing** to hand-roll crypto/auth, break multi-writer ACID durability, or introduce $O(n^2)$ DoS traps.

New to partial evaluation or Futamura projections, or want concrete day-to-day examples? Read the **[Human Guide (`docs/GUIDE.md`)](docs/GUIDE.md)** (also in **[中文指南 (`docs/GUIDE.zh-CN.md`)](docs/GUIDE.zh-CN.md)**).

---

## Quick Install

Clone the repo and run [`scripts/install.sh`](scripts/install.sh) (symlinks by default so `git pull` updates everything automatically; pass `--mode copy` for standalone editable copies).

```bash
git clone https://github.com/conreo/crstack.git
cd crstack

# Preview first (no changes written)
./scripts/install.sh --target claude --with-router --dry-run
```

<details>
<summary><strong>Claude Code</strong> (<code>~/.claude/skills/</code> + <code>~/.claude/CLAUDE.md</code>)</summary>

```bash
./scripts/install.sh --target claude --with-router
```

</details>

<details>
<summary><strong>Antigravity</strong> (<code>~/.gemini/config/skills/</code> + <code>~/.gemini/config/AGENTS.md</code>)</summary>

```bash
./scripts/install.sh --target antigravity --with-router
```

</details>

<details>
<summary><strong>Pi (<code>pi-coding-agent</code>)</strong> (<code>~/.pi/agent/skills/</code> + <code>~/.pi/agent/AGENTS.md</code>)</summary>

```bash
./scripts/install.sh --target pi --with-router
```

</details>

<details>
<summary><strong>Codex</strong> (<code>$CODEX_HOME/skills/</code> + <code>$CODEX_HOME/AGENTS.md</code>, default <code>~/.codex/</code>)</summary>

```bash
./scripts/install.sh --target codex --with-router
```

</details>

<details>
<summary><strong>Generic Agent Skills</strong> (<code>~/.agents/skills/</code> + <code>~/.agents/AGENTS.md</code>)</summary>

```bash
./scripts/install.sh --target agents --with-router
```

</details>

<details>
<summary><strong>Single Project Repo</strong> (<code>&lt;repo&gt;/.agents/skills/</code> + <code>&lt;repo&gt;/AGENTS.md</code>)</summary>

```bash
./scripts/install.sh --target project --project-dir /path/to/your/repo --with-router
```

</details>

<details>
<summary><strong>All Global Harnesses at Once</strong></summary>

```bash
./scripts/install.sh --target all --with-router
```

</details>

> **Why `--with-router` matters:** Harnesses only inject skill names and descriptions at startup, and models often undertrigger workflow skills on descriptions alone. Adding the tiny 45-line [`templates/AGENTS.md`](templates/AGENTS.md) router gives the agent an explicit Turn-1 routing table so it triggers the right skill autonomously without you typing `/skill-name`. (If you already have a `CLAUDE.md` or `AGENTS.md`, merge the short routing table in rather than overwriting with `--force`. `--uninstall` only removes symlinks/copies verifiably owned by this repository.)
>
> **Companion branch compatibility:** `main` lags behind the active feature branches until merged. For the ontology, Mode C UI, protocol-contract, and Codex packaging workflows together, use `crstack@ontology-skills`, `crstack-gates@ontology-gate` (invoke via `python3 -m crstack_gates` after its `.pth` install; the `crstack-gates` console script is optional), and `crstack-ui@contract-protocol-link`.

---

## The 18 Skills

### 1. Outer Autonomous & Human-Steering Loop

| Skill | When It Fires Automatically | What It Does |
|---|---|---|
| [`spec-grill`](skills/spec-grill/SKILL.md) | Ambiguous requirements, domain ontology, or irreversible one-way doors (schema, API, auth, migrations) | Separates irreversible **one-way doors** from reversible two-way doors, classifies inherited constraints by provenance (causal invariant vs. convention vs. unknown rationale), asks 1–3 highest-entropy questions with trade-offs + recommended defaults, sizes rigor by expected error loss, and outputs a compact executable spec (with **Cost of Inaction** + **Pre-Mortem**, plus `ontology.json` / `contract.json` when crossing data/protocol boundaries). |
| [`system-architecture`](skills/system-architecture/SKILL.md) | Designing or refactoring software/system/logic architecture before coding | Compares structurally distinct candidates (state owner / representation / failure model) against hard constraints and Pareto trade-offs before locking one-way doors, defaults to a **modular monolith** with a quantified service-split bar, defines a **Single-Writer State Ownership Matrix**, separates pure **Functional Core** from thin **Imperative Shell** adapters, maps sync/async outbox dataflow, backpressure, and dependency failure domains into a living `ARCHITECTURE.md` + ADRs, and emits executable `layer-rules.json` + `compose purity` gates. |
| [`autopilot`](skills/autopilot/SKILL.md) | Unattended / end-to-end tasks, PR & CI watching, long runs | Drives from stated goal to verified delivery (`stop` merge-ready default; `send` only when you explicitly say so). Routes ambiguous one-way doors to `spec-grill` and bugs to `causal-debug`, treats outside issues/comments as untrusted clean-room repros, scales execution via 3-gear boundary coordination (`multi-package-coordination.md`), logs inflection points to append-only `decisions.tsv`, flips PR to draft `WIP:` on human pushback, watches CI event-driven (zero polling). |
| [`catch-up`](skills/catch-up/SKILL.md) | Resuming stale branches/PRs or taking over unfinished work | Checks live `origin` reality, decides **DROP** (clean close & cleanup) vs **CONTINUE** (rebase + conceptual conflict check, preserving contributor credit, flagging expired `compat: expires:` shims), and hands back a 15-second ELI5 summary. |
| [`adversarial-review`](skills/adversarial-review/SKILL.md) | Reviewing a non-trivial diff/PR or evaluating incoming review feedback | Reviews along two separate axes, optionally through an independent or cross-vendor reviewer (**Spec/Intent** — including specification gaming — vs **Real Bugs/Security/Invariants**). **Proof-or-drop:** findings only survive if running code or an exact `file:line` counterexample proves them; treats research/empirical estimates without exact query logs or disconfirming probes as unverified; bounded 3-round ledger; verifies incoming feedback as hypotheses ($\text{Verify} \succ \text{Agree}$). |

### 2. Formal Proof, Fault Isolation & Anti-Pollution Brakes

| Skill | When It Fires Automatically | What It Does |
|---|---|---|
| [`causal-debug`](skills/causal-debug/SKILL.md) | Debugging any bug, crash, test failure, flaky async race, or regression | Models failures as causal search over pipeline boundaries to isolate earliest failing seam $i^*$ ($\text{pre}_i \land \neg\text{post}_i$), shrinks inputs via `ddmin` / history via `git bisect`, repairs at origin + dual-layer guard, uses predicate waits over `sleep`, mitigates live outages first, and triggers a clean-room **representation redesign** after 3 falsified hypotheses or 2 verified regressions on the same invariant/boundary. |
| [`security-audit`](skills/security-audit/SKILL.md) | Auditing security, auth boundaries, untrusted inputs, parsers, or exploitability | Traces explicit flows over an integrity taint lattice (untrusted input reaches a sink only through a sink-specific endorser; explicit-flow integrity, not non-interference), enforces clean-room intake on untrusted external issues/patches, checks server-side fail-closed authorization predicates and crypto/resource-bound invariants, and keeps only findings backed by a runnable PoC (proof-or-drop — a PoC proves an exploit exists; its absence proves nothing). |
| [`perf-profile`](skills/perf-profile/SKILL.md) | Diagnosing slow code, tail latency (`p95`/`p99`), memory bloat, SQL scans, or scaling traps | Enforces Amdahl's law ($S_{\max} = \frac{1}{1-f}$) before editing, estimates empirical scaling exponent $\hat{\alpha} = \log_2 \frac{T(2N)}{T(N)}$ to catch hidden $O(n^2)$ / N+1 traps, audits action-horizon deadlines, zero-read hot data, and hot/cold record chopping, profiles CPU/allocations/`EXPLAIN QUERY PLAN`, and reports warmed medians/IQR (tail percentiles only with enough samples and an order-statistic CI). |
| [`formal-verify`](skills/formal-verify/SKILL.md) | Concurrency, leases, retries, state machines, parsers, ledgers, unsafe code, constrained optimization | Picks the lowest-cost exhaustive tool (direct-code BFS, `crstack-gates contract check\|prove-lean\|prove-tla` for UI↔Backend protocols and TLA+/TLC liveness with mechanical anti-cheat gates, Wing–Gong history linearizability, Model→SUT trace conformance, Kani/CBMC/Z3, Lean 4, or exact/bounded solvers with explicit incumbent/bound/gap reporting for constrained optimization), proves checks are **able to fail** via mutation, draws plain-English Mermaid counterexamples/proof graphs, and leaves a `sync_commit`-pinned project verify skill to catch drift later. |
| [`compose-verify`](skills/compose-verify/SKILL.md) | Modular templates/flags, 100k+ LOC import layering, domain ontologies, or SHA-256 provenance | Encodes module requires/conflicts/budgets as SAT/pseudo-Boolean constraints (zero dead features & 100% pairwise coverage); checks circular/forbidden Python/JS/TS/Rust Cargo imports via Tarjan SCC with a rank certificate; computes exact `compose impact` blast radius and `compose path` shortest paths / E2 non-reachability certificates; binds cross-gate domain ontologies (`ontology check\|merge\|bind`) and contract compatibility / cross-service meshes (`contract compat\|mesh`); verifies SHA-256 provenance manifests (integrity-only unless signed). |
| [`infra-verify`](skills/infra-verify/SKILL.md) | Kubernetes (k3s/k8s), Terraform/IaC, or multi-tenant serverless infrastructure | On an extracted topology model: decides NetworkPolicy/RBAC/IAM isolation via directed graph cuts with an invariant certificate (catching implicit default-allow), exact integer N-1 failover vector bin-packing (repack vs reschedule-in-place), per-tenant serverless spend bounds, and couples `cold_start_ms`/ephemerality to UI↔Backend protocol contracts; sample-tests reconciler idempotency. |
| [`ml-eval-verify`](skills/ml-eval-verify/SKILL.md) | ML/quant pipelines, backtests, live model drift, or LLM research/grounding | Checks point-in-time causality on declared timestamps ($`\text{available\_at} \le \text{decision\_at}`$) + purged walk-forward embargo, applies Deflated Sharpe / Holm–Bonferroni multiple-testing tests, CUSUM online drift triggers, fail-closed `ground-facts` citation inclusion, and **`ml query-audit`** anti-search-smuggling / query-blinding checks (primary sampling frame first + tail probes). |
| [`prove-behavior`](skills/prove-behavior/SKILL.md) | Writing tests, PBT/fuzzing, chaos/sabotage, E2E journeys, blast radius, or benchmarks | Autonomous vertical-slice TDD at real module seams, property-based/fuzzing & mutation/sabotage testing (`test mutation`, `test hygiene`), bounded local chaos & seeded DST with predeclared reachability (`test reach`), hermetic E2E/seeded-migration checks, Level-4/5 blast-radius proofs, post-edit verification law ($t_{\text{verify}} > t_{\text{edit}}$), and honest benchmark vetting. |
| [`harden-repo`](skills/harden-repo/SKILL.md) | Agents keep repeating mistakes, or `AGENTS.md`/docs are bloating | Eliminates mistake classes at the highest level (**Architecture → Types → Lints/CI → Tests → Prose last**), demands error messages naming the exact replacement, enforces inline `compat: expires: YYYY-MM-DD (#N)` expiry triggers on temporary shims, maintains a Rule-to-Enforcement Table, deletes dead prose, and validates surviving text via blinded ablation. |

### 3. Zero-Dependency & Specialization Core

| Skill | When It Fires Automatically | What It Does |
|---|---|---|
| [`dependency-chop-shop`](skills/dependency-chop-shop/SKILL.md) | Designing module seams, stripping bloated libs/frameworks/ORMs, bespoke apps | Shapes deep modules behind tiny seams (`subtract-before-you-add`), triages every dependency (`CHOP` / `SHRINK` / `KEEP`), enforces crypto/ACID/$O(n \log n)$ anti-DoS guardrails, and runs a real side-by-side differential oracle *before* deleting chopped packages. |
| [`partial-evaluation`](skills/partial-evaluation/SKILL.md) | Specializing an interpreter, rule engine, parser, or function for fixed static inputs | Full Jones–Gomard–Sestoft workflow: `S`/`D`/`PS` binding-time analysis, Binding-Time Improvements ("The Trick", CPS context pushing, PS splitting, KMP staging), `let_d` side-effect safety, termination/generalization, Residual Contracts, and differential fuzzing. |
| [`futamura-projections`](skills/futamura-projections/SKILL.md) | Compiling recurring DSLs/configs/LLM prompts, building levers, or pruning ML weights | Climbs 0th→3rd projections: compile static specs once (1st), build reusable compilers + SHA-256 caches with **fail-closed** semantic boundaries (2nd / "build the lever"), and build meta-generators (3rd); plus algebraic/IBP neural weight specialization (exact over ℝ, within a stated ε in floats). |

### 4. Cross-Session Memory

| Skill | When It Fires Automatically | What It Does |
|---|---|---|
| [`commit-wiki`](skills/commit-wiki/SKILL.md) | Long multi-session autonomous projects needing persistent memory | Maintains a tiny dated, commit-pinned markdown wiki (`index.md` + topic pages; Query / Ingest / Lint) that writes **history** (`As of repo@sha...`) instead of stale "currently" claims that rot behind the code. |

---

## Real Examples (No `/skill` Commands Needed)

Once installed with `--with-router`, just talk naturally:

```text
"I'm stepping away for 2 hours — fix the retry race in payout_worker.py, prove it can't
 double-charge across lease expirations, review the diff, and leave a ready-to-merge PR."
→ fires autopilot + formal-verify + prove-behavior + adversarial-review

"Our webhook service pulls in lodash, zod, handlebars, jsonwebtoken, and better-sqlite3.
 Strip the bloat cleanly without weakening auth or ACID."
→ fires dependency-chop-shop (chops lodash/zod/handlebars with pre-deletion differential oracle,
  pushes back to keep audited RS256 JWT + SQLite WAL, adds covering index)

"Product teams update routing_rules.yaml every Monday and our LLM triage prompt costs $400/day.
 Compile this away while handling weekly updates automatically."
→ fires futamura-projections (2nd-projection compiler + SHA-256 hot-reload cache + fail-closed
  residual semantic oracle)

"Agents keep violating our no-eval and stdlib-only rules even though AGENTS.md forbids them.
 Fix it structurally and cut the fluff out of AGENTS.md."
→ fires harden-repo (AST/CI checks with actionable error messages, able-to-fail proofs,
  shrunk AGENTS.md with Rule-to-Enforcement Table)
```

---

## What `crstack` Intentionally Does NOT Do

- **Never hand-rolls crypto, auth, or multi-writer ACID engines** just to chase a "zero dependencies" badge — audited primitives are kept and specialized around.
- **Never auto-merges or runs irreversible actions** without explicit authorization (`stop` is the default).
- **Never hardcodes vendor slugs or proprietary IDE plugins** — set your preferred cross-vendor reviewer in your local `AGENTS.md` / `CLAUDE.md`.
- **Never bundles language-specific linter rules or 50+ micro-skills** — put repo rules in real compilers/linters/CI via `harden-repo`.

See [docs/GUIDE.md](docs/GUIDE.md) for the full breakdown.

---

## Validation & Making It Yours

Fork it, edit [`templates/AGENTS.md`](templates/AGENTS.md) with your preferred reviewer models or autonomy defaults, and run the built-in zero-dependency validator anytime you tweak a skill:

```bash
python3 scripts/validate_skills.py [--require-cli]
python3 -m unittest scripts/test_validate_skills.py -v
```

The validator enforces Agent Skills spec compliance, Codex `agents/openai.yaml` metadata, relative link integrity, executable script bits, 18/18 eval coverage, router coverage, autonomous invocability (no `disable-model-invocation`), CLI subcommand/flag drift against installed `crstack-gates`, GitHub GFM LaTeX safety, the strict **≤1,300-token** skill-metadata ceiling, and the **≤50-line / ≤1,300-token** router ceiling (`templates/AGENTS.md`).

---

## Credits & Inspirations

`crstack` stands on the shoulders of great open work:

- **Erik Meijer** — "Chop Shop" / hyper-personalized software & partial evaluation talk
- **Neil D. Jones, Carsten K. Gomard, Peter Sestoft** — [*Partial Evaluation and Automatic Program Generation*](https://www.cs.utexas.edu/~novak/jonesgomardsestoft.pdf) (1993)
- **MIT CSAIL** (Rikiya Takehi, Jayden Teoh, Alex Zhang, Omar Khattab) — *Sparks of Weight-Space Programming* (2026)
- **[`cursor/plugins/pstack`](https://github.com/cursor/plugins/tree/main/pstack)** (poteto) — formal verification skill generation & sync-commit drift upkeep, `statechart`, `blast-radius`, `interrogate`, `correct`, `no-prose`, `show-me-your-work`
- **[`t3dotgg/tstack`](https://github.com/t3dotgg/tstack)** (Theo) — `full-send` / `full-stop`, WIP-on-pushback, event-driven PR watching, bounded review ledgers, `catch-up` / `takeover`
- **Grace Hopper** — 1982 NSA lecture (*Future Possibilities*): constraint provenance (clock/carousel/rotor), cost-of-inaction & pre-mortem reviews, expected-loss sizing, and value-of-information hot/cold tiering
- **[`anomalyco/blood`](https://github.com/anomalyco/blood)** — `pkg/verify` reachability/linearizability/conformance vocabulary, automated skill-drift checks, `compat: expires:` shim triggers, and untrusted-issue clean-room rules
- **[`mattpocock/skills`](https://github.com/mattpocock/skills)** (Matt Pocock) — deep modules & seams (`codebase-design`), behavioral vertical-slice TDD, two-axis code review, `writing-for-agents`, commit-pinned wiki memory (`chief-of-staff`)

## Contributing, Roadmap & Security

- **[`CONTRIBUTING.md`](CONTRIBUTING.md)** — hard token/skill budgets, local validation commands, and PR checklist.
- **[`ROADMAP.md`](ROADMAP.md)** — prioritized ideas across `crstack`, `crstack-gates`, and `crstack-ui`, plus explicit non-goals.
- **[`SECURITY.md`](SECURITY.md)** — private vulnerability reporting and script/prompt-injection boundaries.

## License

[MIT](LICENSE)
