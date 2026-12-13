# Infrastructure Topology, Failover & Control-Plane Playbook

Evidence classes (E1–E5) are defined once in `formal-verify`'s `references/tool-selection-and-sync.md`. Each check below is exact on the **model**; the model↔cluster link is the unproved part.

| Check | Statement decided | Class | Model gap to state |
|---|---|---|---|
| Graph-cut isolation | No modelled path from any forbidden source to any forbidden target | E3, with an inductive-invariant certificate (E2) | Ports/protocols, `ipBlock`, `namespaceSelector` labels, `matchExpressions`, host-network pods, CNI enforcement; RBAC/IAM edges are supplied, not derived |
| N-1 failover | Baseline packs all workloads; each single-node loss packs critical pods | E3 (exact backtracking, budgeted → `UNKNOWN`) | Allocatable vs capacity, DaemonSets, taints, node selectors, zones, pod-count limits, preemption |
| Reconciler idempotency | $R(R(R(s))) = R(R(s)) = R(s)$ on the states you chose | E4 sample test | All other states; crashes and interleavings |
| Spend cap | Rational inequality per service and per tenant | Exact arithmetic | Holds only if platform limits enforce the declared caps |

## 1. NetworkPolicy / RBAC / IAM Graph-Cut Checks

A common Kubernetes trap is **implicit default-allow**: if no `NetworkPolicy` selects a pod for ingress (or egress), Kubernetes allows **all** traffic to (or from) that pod.

**Graph construction:**
1. Nodes $V$: workloads/namespaces/service-accounts/secrets/external CIDRs/tenants (ids must be unique — duplicates are rejected).
2. Edges $E$:
   - Network edge $u \to v$ exists iff $u$'s egress allows $v$ **and** $v$'s ingress allows $u$ (remembering unselected pods default to allow-all!). A peer with only a pod selector is matched in every namespace — an over-approximation, hence conservative.
   - RBAC/IAM edge $p \to r$ exists iff a role binding or policy grants verb(s) on resource $r$ (including transitive privilege escalation like `impersonate`, `pods/exec`, `secrets:get`, `iam:PassRole`). These edges are **your** reading of the policies; for IAM use an SMT-backed analyzer (e.g. IAM Access Analyzer custom checks) to derive them.
3. **Safety assertion:** BFS from every untrusted source set $U$ to every protected target set $T$. Pass iff $\text{reachable}(U) \cap T = \emptyset$, witnessed by a set $I \supseteq U$ with $I \cap T = \emptyset$ and $\forall (u,v) \in E:\ u \in I \Rightarrow v \in I$, re-checked independently. If reachable, output the shortest hop-by-hop path $u_0 \to u_1 \to \dots \to t$.
4. **No vacuous passes:** a forbidden-path *source* pattern or a policy selector matching no workload fails; an unmatched *target* pattern is reported and fails under `--strict-targets`. Misspelled keys (`podSelector` vs `pod_selector`) are rejected, never read as "empty".

## 2. Exact N-1 Failover Vector Bin-Packing

Floating-point approximations hide edge-case OOMKills. Convert all resources to **exact integers** (CPU millicores, memory bytes; nodes round down, pods round up):
- For every node $n_k$ removed from the cluster:
  1. Aggregate feasibility ($\sum r_p \le \sum_{j \neq k} C_j$ per resource) is only a quick **necessary** pre-check.
  2. **Per-node bin packing:** every critical pod must fit on *some* surviving node simultaneously, unsplit, honoring anti-affinity. Vector bin-packing is NP-hard: decide it exactly with a budget and report `UNKNOWN` on exhaustion. Do not substitute first-fit-decreasing — a heuristic failure is not infeasibility, and FFD is non-monotone (shrinking an item can increase the bin count).
  3. **Which property?** `repack-exists` assumes every pod may be re-placed. The scheduler only places *displaced* pods, so supply `baseline_placement` to decide `reschedule-in-place` (the stronger ∀-placement ∃-extension question, for the placement you actually have). Example: nodes 3×6 CPU, pods 3,3,2,2,2 — a repack exists after any node loss, yet from `n1:{3,2} n2:{3,2} n3:{2}` losing `n1` leaves 1 and 4 CPU free for displaced pods of 3 and 2: one cannot be placed without moving a survivor.
  4. **HA & PDBs:** critical workloads need `replicas ≥ 2` and an anti-affinity group (two replicas on one node are not HA); flag any PDB with `minAvailable >= replicas` (blocks all drains/upgrades). The baseline must pack **all** workloads, not only critical ones.

## 3. Reconciler Idempotency & Safe Rollouts

- **Fixed-point test (E4):** Apply rendered manifests to an ephemeral/staging cluster (or `kubectl diff` / `terraform plan` twice). The second run must yield **0 changes** and zero restarts. This samples a few states: it cannot show $\forall s.\ R(R(s)) = R(s)$.
- **The property that matters** is *eventually stable reconciliation* (ESR): from any state, under fairness and crash/restart interleavings, the controller reaches and stays at the desired state (Anvil, OSDI 2024, verified in Verus). To claim it, model-check the reconciler (TLA+/TLC or an explicit-state checker via `formal-verify`) or perturbation-test it (Sieve-style crash/staleness injection) and label the class.
- **Crash recovery:** Reconcilers must be level-triggered (read current state, drive toward desired state) rather than edge-triggered (assuming missed events never happen).
- **Canary & Rollback Gate:** Pin immutable container digests (`@sha256:...`, never `:latest`), keep previous RevisionHistory, and pair rollouts with automated error/latency rollback checks.

## 4. Multi-Tenant Serverless Cost & Isolation Upper Bounds

For serverless platforms (e.g., AI SMB websites on Workers/Lambda/Cloud Run):
- **Tenant isolation:** Separate per-tenant storage prefixes/DB rows with enforced IAM/RLS predicates; check $\text{path}(\text{tenant}_i, \text{tenant}_j) = \emptyset$ on the model.
- **Worst-case billing bound (exact rational arithmetic), per service $s$ over window $W$ seconds (default 31 days):**
  $$\text{MaxSpend}_s = C_{\max} \cdot W \cdot u + N_{\max} \cdot g \cdot u + N_{\max} \cdot c \qquad \sum_{s \in \text{tenant}} \text{MaxSpend}_s \le \text{TenantCap}$$
  with $C_{\max}$ = max concurrency, $u$ = cost per concurrency-second, $N_{\max}$ = max invocations per window, $g$ = billing granularity (round-up per invocation), $c$ = cost per invocation (must be stated, even as `0`). Units check: concurrency × seconds × \$/concurrency-second. Timeout $T_{\max}$ does **not** multiply the window (concurrency × duration × window is dimensionally wrong); it yields only an informational alternative $N_{\max} \cdot T_{\max} \cdot u + N_{\max} \cdot c$ when an invocation cap exists — the verdict uses the saturated-concurrency bound, valid for any schedule.
- The inequality is arithmetic; the guarantee comes from **platform-enforced** limits (reserved/max concurrency, rate limits, hard timeout, payload size) — never from billing email alerts after the bill spikes.

## 5. Optional Executable Gate

If `crstack-gates` is installed locally, run its deterministic verifiers on the extracted JSON model (it parses no manifests). Exit `0` PASS · `1` FAIL · `2` ERROR/`UNKNOWN` (no verdict):
```bash
python3 -m crstack_gates infra graph-cut <topology.json> [--strict-targets]
python3 -m crstack_gates infra failover <cluster.json> [--search-budget N]   # add "baseline_placement" for reschedule-in-place
python3 -m crstack_gates infra serverless-cap <limits.json>                  # services need "tenant"; multi-service tenants need "tenant_caps"
```
Read `certificates_verified`, `property_decided`, `unknown_scenarios`, `tenant_totals`, and `scope` in the output. Otherwise pair `kubectl diff` / `helm template` with OPA/Conftest, Kyverno, or a lightweight CI graph script.
