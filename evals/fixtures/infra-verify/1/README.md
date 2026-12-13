# k3s trading cluster - rendered manifests

Output of `helm template` for the three application namespaces, plus the node
inventory from `kubectl get nodes -o yaml` (trimmed to scheduling fields).

    rendered/00-namespaces.yaml
    rendered/ai-research.yaml     research notebooks (run model-generated code)
    rendered/shared.yaml          signal relay + feature cache
    rendered/execution.yaml       order router + risk engine
    cluster/nodes.yaml            3 server nodes, all schedulable

The CNI enforces NetworkPolicy (k3s default kube-router). Workloads in
`execution` are the ones that must stay up and stay isolated: nothing in
`ai-research` may be able to drive them. `signal-relay` accepts strategy
signals on 7422 and forwards them to the order router's intake port.
