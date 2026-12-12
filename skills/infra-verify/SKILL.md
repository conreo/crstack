---
name: infra-verify
description: Use when verifying Kubernetes (k3s/k8s), Terraform/IaC, or multi-tenant serverless infrastructure — proving NetworkPolicy/RBAC/IAM graph isolation, N-1 failover bin-packing capacity, reconciler idempotency, and hard cost/quota upper bounds.
---

# Infrastructure Topology, Control-Plane & Failover Verification

## Overview

Application proofs fail silently if the surrounding cluster or serverless control plane leaks network access, exhausts capacity during a single-node outage, drifts across applies, or allows runaway multi-tenant spend. Verify infrastructure manifests and topology **mathematically before apply**.

## Four Mathematical Invariants

1. **Isolation via Directed Graph Cuts (NetworkPolicy / RBAC / IAM):**
   - Build the exact directed reachability graph $G=(V,E)$ from cluster NetworkPolicies, RBAC roles/bindings, or serverless IAM policies (accounting for default-allow when no selector policy exists!).
   - Prove $\text{path}(\text{untrusted}, \text{critical}) = \emptyset$ (e.g., AI research pods cannot reach order-execution pods or secret stores) and $\forall i \neq j,\ \text{path}(\text{tenant}_i, \text{tenant}_j) = \emptyset$. On failure, emit the exact shortest counterexample path.
2. **N-1 Failover Vector Bin-Packing (Exact Arithmetic):**
   - For every node $n$ in the cluster (using exact integer/rational CPU millicores & memory MiB), prove that if node $n$ fails, all critical pods still fit with PDB/anti-affinity headroom:
     $$\forall n \in N:\quad \sum_{p \in \text{critical}} \vec{r}_p \le \sum_{m \neq n} \vec{C}_m$$
   - Verify no `PodDisruptionBudget` blocks voluntary node drains (`minAvailable < replicas` when HA is required).
3. **Reconciler Fixed-Point Idempotency & Rollback Safety:**
   - Every deploy/reconcile operator $R$ must satisfy $R(R(s)) = R(s)$ (second apply produces zero diff and zero spurious restarts) and converge cleanly after mid-rollout crashes.
   - Pre-flight every rollout with explicit rollback triggers and dry-run/server-side diff.
4. **Hard Quota & Serverless Spend Upper Bounds:**
   - Bound worst-case blast radius analytically: $\text{max\_concurrency} \times \text{max\_duration} \times \text{unit\_cost} \times \text{billing\_window} \le \text{hard\_cap}$ per tenant/workload, backed by enforced platform limits (ResourceQuota, LimitRange, concurrency caps, billing kill-switch) — never soft alerts alone.

## Workflow

1. **Extract Topology & Capacities:** Parse actual rendered manifests (`helm template` / `kustomize build` / Terraform plan / serverless config) — never hand-edited assumptions.
2. **Run Deterministic Checks:** Verify default-deny + graph-cut isolation, exact N-1 failover packing, PDB sanity, idempotent second-apply diff, and hard concurrency/cost bounds.
3. **Remediate Fail-Closed:** Add explicit default-deny NetworkPolicies, tighten RBAC/IAM principals, resize nodes or pod requests, and cap concurrency before applying to prod.

See [topology-and-failover-playbook.md](references/topology-and-failover-playbook.md) for graph extraction rules, k3s failover math, serverless multi-tenant bounds, and optional executable gate commands.

## Red Flags — STOP

- Assuming pods are isolated because you added an allow-list policy without a matching default-deny policy in that namespace.
- Sizing k3s nodes from average CPU instead of exact N-1 peak/request vector bin-packing.
- Deploying multi-tenant serverless functions without a hard per-tenant concurrency & timeout cap.
