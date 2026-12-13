# ADR-0002 Network topology and routing strategy

**Status:** Accepted

## Context

The [PRD](../00-PRD.md) establishes FR-01, FR-02 and FR-04 as relevant requirements. See the [architecture](../01-ARCHITECTURE.md) for the resulting component boundaries.

## Decision

Use the three-router FRRouting ring and single-area OSPFv2 defined in the [topology](../02-NETWORK-TOPOLOGY.md). Use passive Edge access networks and instrument adjacency restoration separately from probe recovery.

## Alternatives considered

Static routes require explicit failover design. A mesh with more links or routers expands the approved experiment scope.

## Consequences and risks

Each single-link fault leaves an alternate path. Timer or interface mismatches can prevent adjacency formation and must be checked before trials.
