# ADR-0004 Observability architecture

**Status:** Accepted

## Context

The [PRD](../00-PRD.md) establishes FR-03, FR-05 and NFR-03 as relevant requirements. See the [architecture](../01-ARCHITECTURE.md) for the resulting component boundaries.

## Decision

Correlate per-pair timestamped probes with route and adjacency snapshots and operator fault events. Stamp control events and snapshot collection on the host timebase. Record source timestamps and probe sequence numbers for correlation. Use elapsed time for durations and preserve the sampling resolution.

## Alternatives considered

Router-only snapshots miss end-to-end loss. A separate observability service adds operational and resource overhead.

## Consequences and risks

Local records support repeatable review. Sampling can miss short transitions, and collection failure invalidates the affected result.
