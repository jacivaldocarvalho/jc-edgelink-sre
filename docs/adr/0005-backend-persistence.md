# ADR-0005 Backend and persistence strategy

**Status:** Accepted

## Context

The [PRD](../00-PRD.md) establishes FR-03, FR-05, NFR-01 and NFR-03 as relevant requirements. See the [architecture](../01-ARCHITECTURE.md) for the resulting component boundaries.

## Decision

Use a host-local runner and a separate directory for each run. Store the manifest, append-only observations, snapshots and completion status as files. Use a single writer per run and publish the final summary only when its inputs have been written. Preserve aborted runs with their status.

## Sprint 00 scope reconciliation

Accepted at Sprint 00 closure. FR-07 restores FastAPI and SQLite to the planned MVP. The host-local runner retains one writer per run and the original run files remain the experimental record, including incomplete and aborted attempts. Import recorded run metadata and observations into local SQLite for FastAPI access. Verify stored and API results against the run files. Keep the API local and within the project trust boundary. The added backend storage does not replace the raw evidence or require a network database.

## Alternatives considered

In-memory-only state loses results on exit. A remote database or externally hosted API adds dependencies outside the local-first MVP.

## Consequences and risks

Files are easy to inspect and retain. The local backend adds query access and requires verification that SQLite agrees with source evidence. Review and sanitize evidence before sharing.
