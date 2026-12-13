# ADR-0006 Experiment execution and safety boundaries

**Status:** Accepted

## Context

The [PRD](../00-PRD.md) establishes FR-04, FR-05 and NFR-02 as relevant requirements. See the [architecture](../01-ARCHITECTURE.md) for the resulting component boundaries.

## Decision

Require authorization and a healthy baseline before touching one allowlisted ring link. Verify target container and interface against the topology revision, keep observation active, and record injection and restoration events. Abort on unexpected targets, loss of observation or failed restoration. Restore the same link and require all three adjacencies and the post-restoration probe baseline before another trial.

## Sprint 00 scope reconciliation

Accepted at Sprint 00 closure. FR-08 adds tc/netem as a planned mechanism for separately authorized lab-only impairment profiles. Record profile, target, stop conditions and rollback under the [security procedure](../03-SECURITY.md#authorization-and-safe-stop). An impairment profile does not substitute for the accepted single-ring-link failure suite. Keep profile approval and evidence separate.

## Alternatives considered

Random faults and simultaneous link faults add uncertainty and exceed the MVP failure model. A scripted experiment without a scope check risks touching unintended interfaces.

## Consequences and risks

The procedure is bounded and repeatable. An interrupted run needs an operator restoration check and retains aborted status. Fault changes are confined to lab data interfaces.
