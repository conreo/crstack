---
name: futamura-projections
description: Use when compiling static DSLs, configs, or LLM prompts into code (1st projection), building a reusable compiler, code generator, or verification lever for recurring specs (2nd projection), or building meta-generators (3rd projection) or weight-space neural specialization.
---

# Futamura Projections & Meta-Specialization

## Overview

Yoshihiko Futamura (1971) and Jones, Gomard, and Sestoft (1993) showed that a self-applicable partial evaluator (`mix`) climbs three levels of automatic program generation:

1. **1st Projection (Compilation):** $\text{target} = \llbracket \text{mix} \rrbracket(\text{interp}, \text{source})$ — compile one static spec/program/prompt into lean direct code.
2. **2nd Projection (Compiler Generation):** $\text{compiler} = \llbracket \text{mix} \rrbracket(\text{mix}, \text{interp})$ — produce a dedicated **generating extension** (`compiler`) that compiles *any* future spec automatically.
3. **3rd Projection (Compiler-Generator):** $\text{cogen} = \llbracket \text{mix} \rrbracket(\text{mix}, \text{mix})$ — generate compilers from interpreter/language definitions.

Erik Meijer's framing treats an LLM as both an **interpreter** (`LLM(system_prompt, input)`) and a **partial evaluator** (`mix`), which motivates compiling slow/expensive LLM-interpreted workflows into deterministic code. Treat it as an **engineering analogy, not a theorem**: no published result shows an LLM is a *correct* specializer, and an LLM is not applied to its own program text, so the 2nd/3rd projections here mean agent-built compilers and meta-generators whose outputs an external oracle checks — never trusted self-application. Specializing a network's weights to a class subset or input domain (Workflow B) is ordinary specialization of the forward pass (1st-projection style), not the 3rd projection.

**Companion skills:** Use `partial-evaluation` for core single-program BTA/BTI specialization mechanics (`S`/`D`/`PS`, `let_d`, termination); use `dependency-chop-shop` when auditing/stripping third-party app dependencies with security, ACID, and complexity guardrails.

## Choosing the Right Projection (Escalation Ladder)

Always pick the lowest projection that fits the change cadence — and escalate immediately when specs recur:

| Level | Formula | Use When | Deliverable |
|---|---|---|---|
| **0th** | $\llbracket \text{interp} \rrbracket(\text{spec}, d)$ | Spec changes per request or volume is tiny | Direct interpreter (no compilation) |
| **1st** | $\llbracket \text{mix} \rrbracket(\text{interp}, \text{spec})$ | One fixed static spec/model/prompt runs at high volume (incl. a fixed network specialized to a class subset/input domain — Workflow B) | Standalone compiled residual target (`target(d)`) |
| **2nd** | $\llbracket \text{mix} \rrbracket(\text{mix}, \text{interp})$ | New specs, migrations, or checks arrive repeatedly (weekly YAML rules, tenant configs, schemas, prompts, bulk edits) | Dedicated compiler / generating extension ("build the lever": `compile(spec) -> target`) + content-hashed cache + `--verify` CLI |
| **3rd** | $\llbracket \text{mix} \rrbracket(\text{mix}, \text{mix})$ | Multiple DSLs/interpreters need compilers, or an agent/evaluator loop rewrites its own prompts/skills | Compiler-generator (`cogen`) or oracle-gated self-specializing meta-loop (Workflow C) |

## Workflow A: Compiling DSLs, Rule Engines & LLM Prompts (1st & 2nd Projections)

Load [references/projections-and-prompt-compilation.md](references/projections-and-prompt-compilation.md) for formal generating-extension patterns and hybrid prompt-compilation templates.

### Step 1: Select 1st vs. 2nd Projection
- If the static spec is fixed forever → emit a standalone zero-dependency compiled target (1st projection).
- If humans or systems author new specs repeatedly (e.g., weekly `rules.yaml`) → build a **deterministic compiler** (2nd projection) that outputs standalone stdlib-only code, backed by a **SHA-256 content-hashed cache** (keyed by compiler version + spec hash) and a `--verify` CI check against a reference AST interpreter.

### Step 2: Binding-Time Staging of Hybrid Deterministic + Semantic Rules
Compile-time pass over the spec:
1. **Validate fast at compile time:** Reject duplicate IDs, malformed regexes, unknown operators, or invalid schemas before emitting code.
2. **Evaluate `STATIC` structure:** Sort rules by descending priority, fold constants, simplify algebraic identities (e.g., singleton `in` → `eq`), detect tautologies/contradictions, and prune unreachable/disabled rules with warnings.
3. **Emit zero-LLM `DETERMINISTIC` code:** Precompile regexes (`re.compile`), lift sets (`frozenset`), and emit direct native conditionals with **zero runtime YAML/DSL parsing and zero LLM calls**.
4. **Order for short-circuiting:** Inside conjunctions/disjunctions, evaluate cheap scalar/set checks before regexes, and all deterministic guards before any `SEMANTIC` predicate.

### Step 3: Enforce a Fail-Closed Residual Semantic Boundary
When a rule contains a genuinely ambiguous natural-language predicate (`semantic_predicate`) that cannot be reduced deterministically:
- **Minimize the residual prompt:** Invoke the LLM only when execution reaches that exact rule, passing only that single narrow predicate + the minimal needed fields (never the full `rules.yaml` or full system prompt), returning a strict boolean (`{"match": true|false}`) so the LLM cannot hallucinate priorities, queues, SLAs, or actions. Memoize repeated predicate checks per input.
- **Fail closed when the oracle is absent:** **Never** silently coerce a missing `llm_client` / `semantic_oracle` to `False` and fall through to lower-priority rules or defaults — that causes silent misrouting of high-priority traffic!
  - Default behavior when reaching a semantic rule without an oracle must raise a clear `MissingSemanticOracleError` (fail-closed).
  - Support an explicit, opt-in caller policy if offline degradation is genuinely needed (e.g., `on_missing_oracle="raise"` default, `"defer"` to a human/manual queue, or explicitly opted-in `"skip"`).

### Step 4: Verify Equivalence & Measure Savings
- Run AST-guided differential tests + mixed-workload tests checking **100% output parity on the tested cases** against the reference interpreter (and a recorded/stubbed oracle for `SEMANTIC` predicates — a live LLM is not a deterministic reference) on deterministic, semantic, hybrid-short-circuit, malformed-input, and fail-closed missing-oracle cases. This is test evidence (class **E4**, `formal-verify` ladder): report cases run and branch coverage of the compiled target, not "proved equivalent".
- Report concrete deltas: LLM call reduction (%), system-prompt token/char reduction (%), and deterministic-path latency speedup.

## Workflow B: Neural Weight-Space Specialization (Specializing the Forward Pass)

Load [references/weight-space-specialization.md](references/weight-space-specialization.md) for algebraic/IBP derivations, float-soundness rules, and the weight-editing protocol.

### Step 1: Declare the Soundness Contract First
Before editing a single weight, state explicitly:
1. **Target specialization domain:** Restricted class subset (e.g., digits `0–4`), fixed prefix/task, or bug/circuit to patch.
2. **Equivalence mode:** **Exact logits** (preserves softmax/probabilities/margins) vs. **exact argmax** (preserves predicted class only, unlocking logit-rebasing).
3. **Input-domain precondition:** Exact mathematical input bounds assumed by forward analysis (e.g., `x in [0, +inf)^d` or `x in [0, 1]^d`). Never claim universal equivalence for pruning that depends on `x >= 0`; document the precondition and optionally emit an input-domain assertion/guard!
4. **Arithmetic:** Every pass below is exact over $\mathbb{R}$, **not** bit-exact in IEEE-754. State the float error bound $\varepsilon$ on logits you accept and how it is computed; "exact" claims mean "equal over $\mathbb{R}$ by construction, within $\varepsilon$ in floats".

### Step 2: Run Real-Arithmetic-Exact Fixed-Point Algebraic & IBP Passes (Before Any Lossy Compression)
Iterate until a fixed point (no more weights/units removed):
1. **Output-head projection:** Slice final layer weights/biases to the target class subset.
2. **Backward liveness pruning:** Eliminate any hidden unit whose outgoing weights to surviving downstream units are identically zero.
3. **Forward Interval Bound Propagation (IBP)** over the declared input domain `[x_min, x_max]`, with outward (directed) rounding or a safety margin $\delta$ covering float error — naive float IBP is not sound at the boundary:
   - **Always-dead ReLU (`z_max <= -δ`):** Eliminate neuron (output is identically `0` on domain).
   - **Always-linear ReLU (`z_min >= δ`):** Collapse activation into a direct linear skip matrix `W_skip` + bias update (reassociates sums, so logits move within $\varepsilon$).
4. **Duplicate & constant folding:** Merge positive-homogeneous duplicate ReLUs (`w_j = c * w_i`, `b_j = c * b_i`, `c > 0`) and fold constant inputs into biases.
5. **Cascaded backward dead-input pruning:** Drop input features with zero weight into all surviving hidden/skip units; record `active_input_indices`.
6. **Argmax logit-rebasing (argmax mode):** Subtract reference class 0 weights/bias from classes `1..K-1`, reducing `K` outputs to `K-1`. Identical `argmax` over $\mathbb{R}$; in floats the rebased scores round differently, so predictions are guaranteed equal only where the top-2 margin exceeds $2\varepsilon$ (a float32 test on near-tied classes disagreed on ~5% of inputs). Fix an explicit tie rule and report the share of inputs inside the $2\varepsilon$ band.
7. **Optional AOT native codegen (1st projection of forward pass):** Emit an unrolled strict IEEE-754 C99 kernel (no `-ffast-math` if exact parity is required) for low-latency edge inference.

### Step 3: Surgical Mechanistic Weight Patching (Larger Pretrained Models)
For larger open-weights models where algebraic reduction is insufficient, direct weight editing is **experimental**: the evidence is a Nov 2026 MIT CSAIL blog post (*Sparks of Weight-Space Programming* — not a paper; its authors say it "is not a method") in which an edit removed an obstacle hiding an ability but "could not add an ability the model lacked", and replications narrow it further.
- Never edit raw weights blind in text. Use a Python sandbox to probe activations, run ablation/localization to isolate faulty heads/neurons/steering directions (e.g., runaway reasoning loops), apply minimal surgical tensor edits, and measure before/after target and non-regression benchmarks. Promise at most *removal of a localized failure mode*, validated empirically (E4) — never new capability or a correctness guarantee.

### Step 4: Parity, Margin & Non-Redundancy Checks
- **Parity check (E4):** Measure prediction parity + max absolute logit diff (`~1e-6` float32) on the evaluation set and large out-of-sample valid inputs across the declared domain (including non-zero values on pruned inputs if dead by zero-weight, plus domain corners). Sampled parity is test evidence; equality over $\mathbb{R}$ follows by construction from each pass. For a proof over the whole domain in floats, pose $|f - f'| \le \varepsilon$ on `[x_min, x_max]` to a complete NN verifier (α,β-CROWN, Marabou) and report its verdict.
- **Minimum-margin gate before lossy compression:** Compute the minimum top-1 vs top-2 logit margin on eval data before applying `float16`/`int8` quantization or magnitude pruning. If margins are smaller than quantization error (e.g., `5e-5`), reject lossy quantization or verify zero prediction flips explicitly.
- **Local non-redundancy (not a minimality proof):** Single-neuron ablation shows each surviving unit changes predictions *on eval data*; it does not rule out jointly redundant units or a smaller equivalent network. Never report "provably minimal".
- Report exact architecture, parameter count, MACs/sample, serialized byte size, and batch/single-sample latency deltas.

## Workflow C: 3rd Projection Meta-Specializers & Self-Improving Loops

When specializing across *multiple* DSLs/interpreters or optimizing an agent/evaluator loop itself:
- Build a `cogen` / meta-generator that takes a declarative interpreter/schema specification and outputs a dedicated 2nd-projection compiler.
- **Anti-drift invariant:** Any self-specializing agent/prompt/skill loop must be gated by an external, frozen **equivalence & regression oracle** (`[[p_new]](d) == [[p_old]](d)` + benchmark score) that the loop cannot edit, so meta-rewrites cannot silently simplify away hard edge cases.
- **No soundness theorem exists for self-improvement:** a system cannot in general prove its own rewrites correct (Löbian obstacle), and published self-improving systems validate empirically. The frozen oracle is the only guard; report each accepted rewrite as test evidence (E4) with the cases run.

## Red Flags & Common Mistakes

| Mistake / Rationalization | Why It Fails | Fix |
|---|---|---|
| "Default `semantic_predicate` to `False` when `llm_client=None`" | Silently drops high-priority matches and misroutes to lower rules/defaults | Fail closed (`raise MissingSemanticOracleError`) by default; require explicit opt-in policy for offline degradation |
| "Hand-compile `rules.yaml` once even though teams edit it weekly" | Stuck at 1st projection; creates perpetual manual maintenance | Escalate to 2nd projection: emit a deterministic compiler + SHA-256 hot-reload cache |
| "Just slice `W2[:, :5]` to specialize a 10-class MLP to 0–4" | Leaves dead hidden units, always-dead/linear ReLUs, dead inputs, and redundant argmax head unpruned | Run full fixed-point backward liveness + IBP + dead-input + argmax rebasing |
| "The passes are exact, so predictions are bit-identical and the net is minimal" | Exact over $\mathbb{R}$ only: float rounding flips near-ties, and ablation is not a minimality proof | State $\varepsilon$, guarantee argmax only outside the $2\varepsilon$ margin band, call ablation "local non-redundancy" |
| "Prune dead ReLUs via IBP without stating input bounds" | Unsound outside `[0, +inf)^d` (negative inputs can flip `z > 0`) | Document input-domain precondition explicitly and guard inputs when needed |
| "Automatically quantize specialized weights to `fp16`/`int8`" | Flips predictions whenever logit margins are narrow | Measure min logit margin first; only accept lossy transforms that pass the parity gate |
| "Pass the whole `rules.yaml` to the residual LLM fallback" | Wastes ~90% tokens and lets the LLM hallucinate routing/priorities | Pass only the single narrow residual predicate and bind routing/SLA deterministically in code |

## Reference Files

- [references/projections-and-prompt-compilation.md](references/projections-and-prompt-compilation.md) — Formal Futamura equations, generating extensions, hybrid deterministic/semantic staging, and fail-closed oracle design.
- [references/weight-space-specialization.md](references/weight-space-specialization.md) — IBP/algebraic neural network specialization (exact over ℝ, float-soundness rules), argmax rebasing, AOT C99 kernel emission, proved-vs-tested table, and the experimental weight-editing protocol.
