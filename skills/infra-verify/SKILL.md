---
name: infra-verify
description: Use when verifying Kubernetes (k3s/k8s), Terraform/IaC, or multi-tenant serverless infrastructure — checking NetworkPolicy/RBAC/IAM graph isolation, N-1 failover bin-packing capacity, reconciler idempotency, and hard cost/quota upper bounds on an extracted topology model.
---

# Infrastructure Topology, Control-Plane & Failover Verification

## Overview

Application proofs fail silently if the surrounding cluster or serverless control plane leaks network access, exhausts capacity during a single-node outage, drifts across applies, or allows runaway multi-tenant spend. Check infrastructure topology **exactly, before apply**.

Every result is a statement about the **topology model you extracted** (exhaustive on that model — class E3, with E2 certificates, in `formal-verify`'s evidence ladder), not about the live cluster. Extraction fidelity — ports, `ipBlock`, `namespaceSelector` labels, CNI enforcement, RBAC/IAM evaluation semantics, scheduler behaviour — is **outside the proof**: list what the model omits next to every verdict.

## Four Checked Invariants

1. **Isolation via Directed Graph Cuts (NetworkPolicy / RBAC / IAM):**
   - Build the directed reachability graph $G=(V,E)$ from the modelled NetworkPolicies, RBAC roles/bindings, or serverless IAM grants (accounting for default-allow when no policy selects a pod!).
   - Decide $\text{path}(\text{untrusted}, \text{critical}) = \emptyset$ (e.g., AI research pods cannot reach order-execution pods or secret stores) and $\forall i \neq j,\ \text{path}(\text{tenant}_i, \text{tenant}_j) = \emptyset$. A pass carries an **inductive-invariant certificate** (a set containing the sources, excluding the targets, closed under edges); a failure emits the shortest counterexample path. A source pattern or policy that matches nothing is a failure, not a pass.
2. **N-1 Failover Vector Bin-Packing (Exact Arithmetic):**
   - The aggregate inequality $\sum_{p \in \text{critical}} \vec{r}_p \le \sum_{m \neq n} \vec{C}_m$ is **necessary, not sufficient** — pods do not split across nodes. Decide exact packing (integer CPU millicores & memory bytes, anti-affinity) for the baseline and for every single-node loss:
     ```math
     \forall n \in N\ \ \exists \pi: P_{\text{crit}} \to N \setminus \{n\}\ \ \forall m:\ \textstyle\sum_{\pi(p)=m} \vec{r}_p \le \vec{C}_m
     ```
   - State **which property** was decided: `repack-exists` (pods may move — the scheduler does not do this) or, given the current placement, `reschedule-in-place` (displaced pods fit without moving survivors). A search that exhausts its budget is `UNKNOWN`, never a pass.
   - Critical HA needs `replicas ≥ 2` **and** spread (anti-affinity); verify no `PodDisruptionBudget` blocks voluntary drains.
3. **Reconciler Idempotency & Rollback Safety (test evidence, E4):**
   - $R(R(s)) = R(s)$ (second apply yields zero diff and zero spurious restarts) checked on sampled states or a staging double-apply is a **sample test**. The real property is *eventually stable reconciliation* under crashes and interleavings (Anvil, OSDI 2024); claiming it for all states needs a model checker or verifier (`formal-verify`).
   - Pre-flight every rollout with explicit rollback triggers and dry-run/server-side diff.
4. **Hard Quota & Serverless Spend Upper Bounds (exact rationals):**
   - Per service, then summed **per tenant** over a 31-day window $W$ (including per-invocation billing granularity $g$ round-up overhead):
     ```math
     C_{\max} \cdot W \cdot u_{\text{concurrency-second}} + N_{\max} \cdot g \cdot u_{\text{concurrency-second}} + N_{\max} \cdot c_{\text{invocation}} \le \text{hard\_cap}
     ```
   - The bound holds **only if the platform enforces** $C_{\max}$ and $N_{\max}$ (ResourceQuota, LimitRange, reserved/max concurrency, rate limits, billing kill-switch) — never soft alerts alone.

## Workflow

1. **Extract Topology & Capacities:** Render the real manifests (`helm template` / `kustomize build` / Terraform plan / serverless config) and translate them into the topology model — never hand-edited assumptions. Record the extraction method and every field it drops; the translation is `TRUSTED (unchecked)` unless tested against the cluster.
2. **Run Deterministic Checks:** Default-deny + graph-cut isolation (certificate), exact N-1 packing (name the property), PDB sanity, idempotent second-apply diff, and concurrency/cost bounds. Exit `2` (invalid input, `UNKNOWN`) is no verdict.
3. **Remediate Fail-Closed:** Add explicit default-deny NetworkPolicies, tighten RBAC/IAM principals, resize nodes or pod requests, and cap concurrency before applying to prod.
4. **Couple Infra Latency & Ephemerality to UI Contracts:** Pass the real `deployment_target` (`k3s` / `serverless`) and `cold_start_ms` / `max_p95_ms` into `python3 -m crstack_gates contract check` so cold starts exceeding the 100ms Doherty threshold forbid blocking UI and ephemeral restarts require durable (`durable_idempotency: true`) mutation keys.

See [topology-and-failover-playbook.md](references/topology-and-failover-playbook.md) for graph extraction rules and model gaps, failover math, serverless bounds, and executable gate commands.

## Red Flags — Stop

- Assuming pods are isolated because you added an allow-list policy without a matching default-deny policy in that namespace.
- Sizing k3s nodes from average CPU or the cluster-wide sum instead of exact N-1 request-vector bin-packing.
- Deploying multi-tenant serverless functions without a hard per-tenant concurrency & invocation cap.
- Reporting "isolation proved" for the cluster when only a hand-written model was checked.
