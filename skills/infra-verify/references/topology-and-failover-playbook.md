# Infrastructure Topology, Failover & Control-Plane Playbook

## 1. NetworkPolicy / RBAC / IAM Graph-Cut Proofs

A common Kubernetes trap is **implicit default-allow**: if no `NetworkPolicy` selects a pod for ingress (or egress), Kubernetes allows **all** traffic to (or from) that pod.

**Exact graph construction:**
1. Nodes $V$: workloads/namespaces/service-accounts/secrets/external CIDRs/tenants.
2. Edges $E$:
   - Network edge $u \to v$ exists iff $u$'s egress allows $v$ **AND** $v$'s ingress allows $u$ (remembering unselected pods default to allow-all!).
   - RBAC/IAM edge $p \to r$ exists iff role binding or policy grants verb(s) on resource $r$ (including transitive privilege escalation like `impersonate`, `pods/exec`, `secrets:get`, `iam:PassRole`).
3. **Safety assertion:** Run BFS from every untrusted source set $U$ to every protected target set $T$. Pass iff $\text{reachable}(U) \cap T = \emptyset$. If reachable, output the exact shortest hop-by-hop witness path $u_0 \to u_1 \to \dots \to t$.

## 2. Exact N-1 Failover Vector Bin-Packing

Floating-point approximations hide edge-case OOMKills. Convert all resources to **exact integers** (CPU millicores `m`, memory `MiB`):
- For every node $n_k \in \{n_1, \dots, n_M\}$ removed from the cluster:
  1. Check aggregate feasibility: $\sum_{p \in P_{\text{crit}}} r^{\text{cpu}}_p \le \sum_{j \neq k} C^{\text{cpu}}_j$ and same for memory.
  2. Check **per-node bin packing** (not just cluster sum!): each critical pod $p$ must fit on *some* surviving node $j \neq k$ simultaneously without splitting a single pod across nodes, honoring anti-affinity / zone constraints.
  3. Check **PodDisruptionBudgets (PDBs):** flag any PDB with `minAvailable >= replicas` (blocks all node drains/upgrades) or critical HA service with `replicas < 2`.

## 3. Reconciler Idempotency & Safe Rollouts

- **Fixed-point test:** Apply rendered manifests to an ephemeral/staging cluster (or `kubectl diff` / `terraform plan` twice). Second run must yield **0 changes** ($R(R(s)) = R(s)$).
- **Crash recovery:** Reconcilers must be level-triggered (read current state, drive toward desired state) rather than edge-triggered (assuming missed events never happen).
- **Canary & Rollback Gate:** Pin immutable container digests (`@sha256:...`, never `:latest`), keep previous RevisionHistory, and pair rollouts with automated error/latency rollback checks.

## 4. Multi-Tenant Serverless Cost & Isolation Upper Bounds

For serverless platforms (e.g., AI SMB websites on Workers/Lambda/Cloud Run):
- **Tenant isolation:** Separate per-tenant storage prefixes/DB rows with enforced IAM/RLS predicates; prove $\text{path}(\text{tenant}_i, \text{tenant}_j) = \emptyset$.
- **Worst-case billing bound (exact rational arithmetic):**
  $$\text{MaxSpend}_{\text{window}} = C_{\max} \cdot T_{\max} \cdot R_{\text{unit}} \cdot N_{\text{windows}} \le \text{BudgetCap}$$
  Enforce $C_{\max}$ (reserved/max concurrency), $T_{\max}$ (hard timeout), and payload size limits at the platform edge — never rely on billing email alerts after the bill spikes.

## 5. Optional Executable Gate

If `crstack-gates` is installed locally, run its deterministic verifiers:
```bash
python3 -m crstack_gates infra graph-cut <topology.json>
python3 -m crstack_gates infra failover <cluster.json>
python3 -m crstack_gates infra serverless-cap <limits.json>
```
Otherwise pair `kubectl diff` / `helm template` with OPA/Conftest, Kyverno, or a lightweight CI graph script.
