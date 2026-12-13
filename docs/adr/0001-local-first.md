# ADR-0001 Local-first and containerized architecture

**Status:** Accepted

## Context

The [PRD](../00-PRD.md) establishes FR-01 and NFR-01 as relevant requirements. See the [architecture](../01-ARCHITECTURE.md) for the resulting component boundaries.

## Decision

Use Containerlab with the local Docker Engine to run three router containers and three Edge containers on Ubuntu. Use CPU-only workloads and host-local execution.

## Alternatives considered

Separate virtual machines add guest overhead. A hosted lab adds external dependencies and can introduce operating costs.

## Consequences and risks

Repeatable topology with a preliminary resource budget. Containerlab availability and actual host usage still require validation.
