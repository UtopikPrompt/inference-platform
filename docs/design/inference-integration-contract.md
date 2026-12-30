# Inference Integration Contract

**Contract version:** 1.0.0  
**Owner:** inference-platform  
**Status:** implementation contract

## Purpose

Code Factory consumes the named inference profiles packaged by this chart.
This document and `helm/inference/inference-contract.json` are the authoritative
application contract. Infrastructure determines their environment-specific
replica count, node placement, storage binding, namespace, and release
coordinates.

## Services

- Every contracted Service listens on port `8000`.
- Code Factory OpenAI-compatible requests append `/v1`.
- Router probes use `/health`.
- Services use the profile name as the DNS service name.

The chart may render additional generic profiles for other consumers, but
Code Factory's contracted release must contain exactly:

| Profile | Code Factory role | Required resource fields |
| --- | --- | --- |
| `inference-p40` | coder and worker | requests and limits for `cpu`, `memory`, and `nvidia.com/gpu` |
| `inference-cpu` | judge | requests and limits for `cpu` and `memory`; no GPU resource |

## URL convention

For namespace `$INFERENCE_NAMESPACE`, the configured routes are:

- coder: `http://inference-p40.$INFERENCE_NAMESPACE.svc.cluster.local:8000/v1`
- worker: the same coder endpoint, subject to Code Factory's worker endpoint list
- judge: `http://inference-cpu.$INFERENCE_NAMESPACE.svc.cluster.local:8000/v1`

## Compatibility

Changes to profile names, port, base path, health path, required resource
fields, or role mapping require a new major contract version and a coordinated
Code Factory/infra change. Chart metadata must carry the exact contract version
and infra deploy validation must reject mismatches before rollout.

An OCI chart digest fixes the chart bytes but does not prove live model
readiness or end-to-end behavior. That remains a deployment verification gate.
