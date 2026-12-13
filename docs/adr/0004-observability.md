# ADR-0004 Observability architecture

**Status:** Accepted

## Context

The [PRD](../00-PRD.md) establishes FR-03, FR-05 and NFR-03 as relevant requirements. See the [architecture](../01-ARCHITECTURE.md) for the resulting component boundaries.

## Decision

Correlate per-pair timestamped probes with route and adjacency snapshots and operator fault events. Stamp control events and snapshot collection on the host timebase. Record source timestamps and probe sequence numbers for correlation. Use elapsed time for durations and preserve the sampling resolution.

## Sprint 00 scope reconciliation

Accepted at Sprint 00 closure. Add the original local observability stack for FR-06. Blackbox Exporter supplies probe observations only when its execution context and routing satisfy the [data-plane checks](../02-NETWORK-TOPOLOGY.md#routing-and-probes). Prometheus gathers metrics, Grafana presents them and Alertmanager handles alerts. Keep the accepted snapshots, timestamps and local per-run evidence as the basis for experimental verdicts. Validate the added stack against the host resource budget and isolation requirements.

## Alternatives considered

Router-only snapshots miss end-to-end loss. The original observability services add operational and resource overhead that must be measured locally.

## Consequences and risks

Local records support repeatable review. Sampling can miss short transitions, and collection failure invalidates the affected result.
