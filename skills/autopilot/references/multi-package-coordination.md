# Multi-Package & Cross-Boundary Coordination

Scale planning and delegation by **coordination boundaries and reversibility — never by repository LOC**. A 1-line wire-format change across deployed services needs stricter coordination than a mechanical rename across 500 internal files.

## Three Execution Gears

| Gear | Trigger | Planning & Spec | Execution & Verification |
|---|---|---|---|
| **Gear 0 (Direct)** | Reversible, single-unit change with zero ambiguous one-way doors (e.g., rename a header, fix a local bug) | Skip `spec-grill`; no subagents; no `decisions.tsv` | Edit, run targeted real proof (`prove-behavior`), self-review, ship |
| **Gear 1 (Bounded PR)** | Single service/package with one-way doors or non-trivial risk | `spec-grill` (one `<= 30`-line spec, 2–5 vertical slices) + optional `ontology.json` / `contract.json` | Standard linear `autopilot` loop on one branch/PR |
| **Gear 2 (Multi-Package DAG)** | Work crosses **independently versioned service/package boundaries** OR requires **concurrent writers** | Versioned interface baseline + dependency DAG; keep one `<= 30`-line spec per work package | Isolated worktrees with disjoint write scopes, integration owner, affected-system gates |

## Gear 2 Operating Rules

1. **Extract Real Boundaries Before Decomposing:**
   - Never ask an LLM to read an entire multi-service repo. Compute the exact graph and blast radius mechanically first:
     - Crate/module dependency closure & bottom-up test order: `python3 -m crstack_gates compose impact <target> --changed-files <paths>` (or `--changed <nodes>`).
     - Cross-service RPC/HTTP/event reachability, rolling-upgrade compatibility, and producer → consumer blast radius: `python3 -m crstack_gates contract mesh <mesh.json> --impact <services>`.
     - Preserve **`exit 2 / UNKNOWN`** everywhere — missing manifests, `--no-deps`, unmapped changed files, or exhausted search budgets mean *unknown coverage*, never pass.
2. **Versioned Interface Baselines (Avoid Unnecessary Global Freezes):**
   - Pin each shared boundary (`contract.json`, proto/OpenAPI, `ontology.json`) to an explicit version + SHA-256 digest rather than freezing unrelated packages globally.
   - Whenever an interface baseline shifts, recompute `compose impact` / `contract mesh` and revalidate every affected dependent work package.
3. **Disjoint Ownership & Single Integration Owner:**
   - Partition parallel worktrees by disjoint crate/directory write scopes so concurrent writers never collide.
   - Assign **one integration owner** (coordinator or dedicated merge step) for shared workspace manifests (`Cargo.toml`, `Cargo.lock`, `package-lock.json`, generated schemas, `mesh.json`).
4. **Compact Delegated Returns (Preserve All Verified Findings):**
   - For substantial delegated packages, return a compact summary (`status`, pinned `HEAD` SHA, assigned scope, changed paths, verification commands/exit codes, open blockers, unverified gaps) plus a resolvable artifact pointer for full logs/proofs when harness artifact storage is available (read-only reviewers must not edit repo files).
   - Never silently truncate verified findings, counterexamples, or dependency edges.
5. **Revalidate the Integrated Revision:**
   - Leaf worktree passes prove per-package behavior only. Before merging, re-run affected builds/tests in `compose impact`'s `test_order` plus `compose layers` and `contract mesh` on the integrated head.
