# ADR-0005 Backend and persistence strategy

**Status:** Accepted

## Context

The [PRD](../00-PRD.md) establishes FR-03, FR-05, NFR-01 and NFR-03 as relevant requirements. See the [architecture](../01-ARCHITECTURE.md) for the resulting component boundaries.

## Decision

Use a host-local runner and a separate directory for each run. Store the manifest, append-only observations, snapshots and completion status as files. Use a single writer per run and publish the final summary only when its inputs have been written. Preserve aborted runs with their status.

## Alternatives considered

In-memory-only state loses results on exit. A database or network API adds dependencies beyond the MVP.

## Consequences and risks

Files are easy to inspect and retain. Ad hoc cross-run queries and automatic retention are limited. Review and sanitize evidence before sharing.
