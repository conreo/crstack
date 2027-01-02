# Composition, Layering & Provenance Playbook

Evidence classes (E1–E5) are defined once in `formal-verify`'s `references/tool-selection-and-sync.md`. Everything below decides a statement about a **supplied model**; say which model and how it was tied to the product.

| Check | Statement decided | Class | Not covered |
|---|---|---|---|
| Feature model | $\exists c.\ \Phi(c)$; no dead feature; $\Phi(c)$ for a given config | E3 on the model (SAT witness = E2; UNSAT has no certificate) | Whether the model matches the real build system |
| Pairwise | Every row satisfies $\Phi$; every satisfiable pair is covered | E3 | Minimality; faults needing $t \ge 3$ interactions |
| Layering | No cycle (rank certificate); no forbidden edge/path; allowed callers only | E2 on the extracted graph | Dynamic imports, reflection, DI containers, generated code |
| Provenance | Files/inputs hash to leaves; leaves + output + metadata hash to root | Exact integrity check | Authenticity (unless signed); derivation of output from inputs |
| Domain ontology | Schema/DAG rank certificates, disjointness, join type/unit parity, functional tenant paths, lifecycle BFS, cross-gate `bind`, pre-flight `answerable` | E2 on declared JSON models (static AST existence for code mappings) | Live DB schema, runtime behavior, and unmapped files |

## 1. Feature-Model Constraints ($\Phi$)

Model each optional module, template add-on, or feature flag $`f_i \in \{0, 1\}`$ with:
- **Requires:** $f_a \implies f_b$ (clause $\neg f_a \lor f_b$)
- **Conflicts (mutex):** $\neg(f_a \land f_b)$ (clause $\neg f_a \lor \neg f_b$)
- **Exactly-one / at-least-one groups (e.g., auth or theme mode):** $\sum_{i \in G} f_i = 1$
- **Numeric resource budgets (pseudo-Boolean linear constraints, exact rationals):**
  $$\sum_{i} w_i \cdot f_i \le B$$
  Examples: total JS bundle $\le 150\text{ KB}$, cold-start overhead $\le 200\text{ ms}$, max concurrent risk exposure $\le \text{cap}$.

**Required product-line checks:**
1. **Non-void:** $\Phi$ has at least one valid assignment (an unsatisfiable model fails every downstream check — never a vacuous pass).
2. **Zero dead features:** Every feature $f_i$ has at least one valid assignment with $f_i = 1$.
3. **Config admission gate:** Given a concrete selection $c$ (e.g., an AI-assembled SMB client site or a cluster strategy config), decide $\Phi(c)$ before build/deploy. Values must be real booleans (`"false"` is a violation, not coerced). Emit the exact violated clause or budget overflow on failure.

The search is exact and complete over the model (DPLL + pseudo-Boolean propagation), not SMT. For an independently checkable UNSAT answer, export $\Phi$ to a proof-producing SAT/pseudo-Boolean solver (DRAT / cutting-planes proof) or, for $\lesssim 20$ features, enumerate.

## 2. Pairwise ($t=2$) Covering Arrays

For $k$ features, exhaustive testing needs $2^k$ builds, while $t=2$ covering arrays grow roughly logarithmically in $k$:
1. Enumerate all satisfiable pairs $(f_i=v_i, f_j=v_j)$ such that $\Phi \land (f_i=v_i) \land (f_j=v_j)$ is SAT.
2. Construct valid configurations (each satisfying $\Phi$) covering every satisfiable pair.
3. Verify coverage ratio $`= 100\%`$ of satisfiable pairs — never silently drop constraints when generating test matrices.

**Honest limits:** the construction is greedy (e.g. 11 rows where the optimum is 6 for 10 unconstrained flags); finding the minimum is NP-hard, so report `array_size` and "greedy", never "minimal". That most field failures involve $\le 2$ interacting parameters (NIST: 1–6) is an empirical observation — pairwise coverage is test *design*, and the tests themselves remain E4.

## 3. Tarjan SCC & Forbidden-Import Layering

In large repositories (100k–500k+ LOC), architecture decays unless verified mechanically on every PR:
- Extract directed import edges $u \to v$ from ASTs (or code-graph tools like Gortex / `import-linter` / `dep-cruiser`).
- Run **Tarjan's Strongly Connected Components** ($O(|V|+|E|)$): fail on any SCC with $|C| > 1$ or self-loop. On pass, emit a topological rank and re-check $\text{rank}(u) > \text{rank}(v)$ on every edge with an independent function (the certificate, E2).
- Enforce explicit **layering / forbidden-edge predicates** over dotted module names (path globs are normalised; JS/TS external packages appear as `pkg:<name>`):
  - `{"forbid": [{"from": "strategies.*", "to": "exchanges.*", "transitive": true}]}` — without `transitive` (or `--transitive`) only **direct** edges are checked, so `strategies → util → exchanges` passes.
  - `{"allow_only": [{"target": "exchanges.*", "allowed_callers": ["executor.risk_gate"]}]}` (or for React/TS UI kits: `{"target": "pkg:@tanstack/react-table", "allowed_callers": ["kit.*"]}`).
  - A rule whose pattern matches no module **fails** (typo guard) unless `--allow-vacuous-rules`.
- **Extraction limits:** static Python `import` statements (plus string-literal `importlib.import_module("x")`), static JS/TS/JSX/TSX `import`/`export ... from`/`require("x")`/`import("x")` (`--lang auto|python|js`, honoring `tsconfig.json` `paths`), and Rust Cargo workspaces or `cargo metadata --format-version 1` JSON (`--lang rust`, reconciling workspace inventory and declared unconditional deps, separating normal/dev/build edges, and flagging untracked on-disk `[package]` `Cargo.toml` manifests). Unresolved dynamic imports fail unless `--allow-dynamic`; reflection, entry-point plugins, DI wiring, intra-crate Rust `mod`/`use` edges, inactive optional features, and runtime RPC/HTTP/queue service calls are invisible. State the extractor and its blind spots next to every "acyclic" claim.

## 4. Provenance Manifest (SHA-256 Lineage) & Authenticity Levels

To make a generated artifact (client website bundle) or automated decision (order execution) auditable:
- Hash every input leaf (`code_sha`, `module_digests`, `config_digest`, `data_digest`, `proof_digest`) with SHA-256 using type-tagged, length-prefixed (injective) encoding; bind metadata (builder, commit, approver) into the root.
- Verify on deploy/audit by recomputing from the supplied inputs and asserting exact digest equality (fail closed on any mismatch or missing leaf).

| Level | What you have | What it resists |
|---|---|---|
| Unsigned manifest | `authenticity: "unsigned-integrity-only (SLSA L1 equivalent)"` | Accidental corruption / drift. **Not** an attacker who can rewrite artifact + manifest |
| HMAC-SHA256 (`--key-file` / `--key-env`, verify with `--require-signature`) | Shared-secret signature | Anyone without the key. No non-repudiation; every verifier can also forge |
| Identity-bound signature + transparency log (Sigstore / in-toto DSSE, SLSA L2+; L3 needs a builder whose key is isolated from the build) | External tooling — not provided here | Forgery by anyone but the named identity; after-the-fact rewriting |

It is a flat leaf list, not a Merkle tree, and it records *which* inputs were declared — it does not show the output was computed from them (that needs a reproducible build).

## 5. Optional Executable Gate

If `crstack-gates` is installed locally, run its zero-dependency exact verifier directly. Exit `0` PASS · `1` FAIL (violation, or nothing verifiable) · `2` ERROR/UNKNOWN (invalid or misspelled input, budget exhausted — **no verdict**):
```bash
python3 -m crstack_gates compose feature-check <model.json> --config <selection.json>
python3 -m crstack_gates compose pairwise <model.json>
python3 -m crstack_gates compose layers <root_or_graph> [--lang auto|python|js|rust] [--rules <rules.json>] [--transitive] [--allow-dynamic]
python3 -m crstack_gates compose impact <root_or_graph> (--changed <nodes> | --changed-files <paths>) [--direction reverse|forward|both]
python3 -m crstack_gates compose path <root_or_graph> --from <src> --to <dst> [--expect-unreachable|--expect-reachable]
python3 -m crstack_gates contract mesh <mesh.json> [--path-from <svcA> --path-to <svcB>] [--impact <svc,...>]
python3 -m crstack_gates compose provenance-build --output <artifact> --inputs <inputs.json> [--file name=path] \
    [--metadata <meta.json>] [--key-env PROVENANCE_KEY] -o <manifest.json>
python3 -m crstack_gates compose provenance <manifest.json> --output <artifact> --inputs <inputs.json> [--file name=path] \
    [--key-env PROVENANCE_KEY --require-signature]
python3 -m crstack_gates ontology check <ontology.json> [--allow-draft]
python3 -m crstack_gates ontology merge <certified.json> <draft.json> [-o <merged.json>] [--fail-on-conflict]
python3 -m crstack_gates ontology bind <ontology.json> [--contract <c.json>] [--infra <t.json>] [--spend <s.json>] \
    [--compose <m.json>] [--facts <triples.json>] [--check-code-mappings <src_dir>] [--allow-draft]
python3 -m crstack_gates ontology answerable <ontology.json> <query.json> [--allow-draft] [--strict-joins]
```
Otherwise encode the same checks with a SAT/SMT solver, `import-linter` / `dependency-cruiser`, or a small CI script in the target repo.
