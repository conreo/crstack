# Composition, Layering & Provenance Playbook

## 1. Feature-Model Constraints ($\Phi$)

Model each optional module, template add-on, or feature flag $f_i \in \{0, 1\}$ with:
- **Requires:** $f_a \implies f_b$ (clause $\neg f_a \lor f_b$)
- **Conflicts (mutex):** $\neg(f_a \land f_b)$ (clause $\neg f_a \lor \neg f_b$)
- **Exactly-one / at-least-one groups (e.g., auth or theme mode):** $\sum_{i \in G} f_i = 1$
- **Numeric resource budgets (pseudo-Boolean linear constraints):**
  $$\sum_{i} w_i \cdot f_i \le B$$
  Examples: total JS bundle $\le 150\text{ KB}$, cold-start overhead $\le 200\text{ ms}$, max concurrent risk exposure $\le \text{cap}$.

**Required product-line checks:**
1. **Non-void:** $\Phi$ has at least one valid assignment.
2. **Zero dead features:** Every feature $f_i$ has at least one valid assignment with $f_i = 1$.
3. **Config admission gate:** Given a concrete selection $c$ (e.g., an AI-assembled SMB client site or a cluster strategy config), prove $\Phi(c) = \text{SAT}$ before build/deploy. Emit the exact violated clause or budget overflow on failure.

## 2. Pairwise ($t=2$) Covering Arrays

For $k$ features, exhaustive testing needs $2^k$ builds, while $t=2$ covering arrays typically need $O(\log k)$ builds and catch the vast majority of cross-module bugs:
1. Enumerate all satisfiable pairs $(f_i=v_i, f_j=v_j)$ such that $\Phi \land (f_i=v_i) \land (f_j=v_j)$ is SAT.
2. Construct valid configurations (each satisfying $\Phi$) covering every satisfiable pair.
3. Verify coverage ratio $= 100\%$ of satisfiable pairs — never silently drop constraints when generating test matrices.

## 3. Tarjan SCC & Forbidden-Import Layering

In large repositories (100k–500k+ LOC), architecture decays unless verified mechanically on every PR:
- Extract directed import edges $u \to v$ from ASTs (or code-graph tools like Gortex / `import-linter` / `dep-cruiser`).
- Run **Tarjan's Strongly Connected Components** ($O(|V|+|E|)$): fail on any SCC with $|C| > 1$ (or self-cycle if disallowed).
- Enforce explicit **layering / forbidden-edge predicates**:
  - `forbid(from_glob, to_glob, allow_only=[...])`
  - Example (trading): `forbid("strategies/**", "exchanges/**")` and `allow_only("exchanges/**", callers=["executor/risk_gate/**"])`.
  - Example (multi-tenant SaaS): `forbid("templates/**", "platform/billing/**")`.

## 4. Cryptographic Provenance Manifest (Merkle / SHA-256 Lineage)

To make any generated artifact (client website bundle) or automated decision (order execution) 100% auditable and reproducible:
- Canonicalize JSON with sorted keys and UTF-8 encoding (`separators=(",", ":")`).
- Hash every input leaf (`code_sha`, `module_digests`, `config_digest`, `data_digest`, `proof_digest`) with SHA-256.
- Compute the root `artifact_digest` over the ordered leaf digests and embed/store the manifest alongside the output.
- Verify on deploy/audit by recomputing from inputs and asserting exact digest equality (fail closed on any mismatch).

## 5. Optional Executable Gate

If `crstack-gates` is installed locally, run its zero-dependency exact verifier directly:
```bash
python3 -m crstack_gates compose feature-check <model.json> --config <selection.json>
python3 -m crstack_gates compose pairwise <model.json>
python3 -m crstack_gates compose layers <root_or_graph> --rules <rules.json>
python3 -m crstack_gates compose provenance <manifest.json> --output <artifact> --inputs <inputs.json> [--file name=path]
```
Otherwise encode the same checks with Z3, `import-linter` / `dependency-cruiser`, or a small CI script in the target repo.
