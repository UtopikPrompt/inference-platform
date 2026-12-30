# Contributing

This repository owns the inference runtime image reference, Helm templates,
profile mechanics, and the versioned Code Factory inference contract.

Application-layer changes may define llama.cpp arguments, model/PVC mounts,
probes, Services, profile structure, and chart metadata. They must preserve or
explicitly version the contract in
`docs/design/inference-integration-contract.md`.

This repository does not own organization selection, cluster context,
namespace assignment, concrete node labels, storage host paths or binding,
TLS/ingress termination, credentials, release authorization, or cluster
add-ons. Put those decisions in
[`infra-codefactory`](https://github.com/UtopikLab/infra-codefactory).

Do not add fallback values, compatibility branches, or organization-specific
profile implementations to bypass the contract. Submit coordinated changes in
all affected repositories and pin released charts by immutable OCI digest.
