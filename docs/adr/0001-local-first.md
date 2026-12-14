# ADR-0001 Local-first and containerized architecture

**Status:** Accepted

## Context

The [PRD](../00-PRD.md) establishes FR-01 and NFR-01 as relevant requirements. See the [architecture](../01-ARCHITECTURE.md) for the resulting component boundaries.

## Decision

Use the local Docker Engine and Docker Compose to create and own three router containers, three Edge containers and the internal management bridge on Ubuntu. Use Containerlab `ext-container` to attach data links. Use CPU-only workloads and host-local execution. The Project Owner approved this division in Task 01.03. See [ADR-0007](0007-frr-image-strategy.md#cc02-and-approved-integration) for image and control evidence.

## Alternatives considered

Separate virtual machines add guest overhead. A hosted lab adds external dependencies and can introduce operating costs.

## Consequences and risks

The minimum integration trial validated one router, one Edge and one data link. Adopt the [protected D07 teardown](0007-frr-image-strategy.md#protected-teardown-d07) in the planned lifecycle. The full topology, repeatable lab entry points and resource budget remain subject to later validation.
