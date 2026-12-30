# Inference in the Code Factory Context

**Session:** Code Factory Thinktank, 2026-12-27  
**Source authority:** `/home/user/sources/thinktanks/CodeFactory/`
(session documents `ReadMe.md`, `Summary.md`, `Decisions.md`, and `Thoughts.md`)

This is read-only integration discovery. It does not add organization roles,
cluster selection, deployment mutation, or a live inference integration.

## Profile and routing contract

The inference chart supplies generic named profiles. It does not define coder,
judge, or worker meanings. A consuming organization may bind those meanings:

- coder profile: code-generation requests and worker-coder routing;
- judge profile: planning and candidate-review requests;
- worker pool: one or more configured coder endpoints;
- shared model PVC: model data and profile-specific cache paths.

The current UtopikLab profile uses a GPU service for coder/worker routing and
an independent CPU service for judge routing. Those names and URLs are
consumer-owned; this repository does not infer the organization topology.

## Code Factory interface

Code Factory consumes OpenAI-compatible endpoints and pinned model aliases.
The proposed Model Gateway (CF-P16) remains **OPEN / NOT RESOLVED / NOT
IMPLEMENTED**. Direct `supervisor.config.coder-url`, `judge-url`, and
`worker-inference-endpoints` routing is current source configuration, not a
live inference or model-gateway implementation.

## GPU and CPU boundaries

- GPU profiles require an advertised `nvidia.com/gpu` resource and suitable
  node selection.
- CPU profiles require CPU/memory capacity and no GPU allocation.
- RWO shared storage expresses attachment, not cross-node write isolation or
  backup.
- `/health` proves router process health only; model-loaded readiness requires
  separate rollout verification.

## Status and deferred work

The Kubernetes-first runtime ranking is a proposal: LangGraph + Temporal is
ranked first, LangGraph + Dapr second, and LangGraph + Kubernetes Jobs/PostgreSQL
third. Temporal and Dapr adoption are **NOT YET SELECTED**.

No live endpoint, model load, throughput, VRAM, latency, or cluster integration
is established by chart rendering or tests.

## Cross-repository links

- [Code Factory overview](../../../codefactory/docs/design/codefactory-overview.md)
- [Infrastructure architecture](../../../infra-codefactory/docs/design/codefactory-infrastructure-architecture.md)
- [UtopikLab organization rollouts](../../../infra-codefactory/docs/organization-rollouts.md)
