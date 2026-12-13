# JC EdgeLink SRE project state

## Sprint 00

**Status:** Completed. All six tasks are accepted.

| Task | State |
| --- | --- |
| 00.01 — Environment Preflight and Repository Inspection | Human-approved with non-blocking caveats. |
| 00.02 — Requirements and Governance | Formally accepted by the human reviewer in the Task 00.03 instruction after QA correction cycle 1. |
| 00.03 — Architecture and Network Design | Formally accepted and authorized for local consolidation by the human reviewer in the Task 00.04 instruction. All six ADRs are Accepted. |
| 00.04 — Security and Reliability Objectives | Formally accepted and authorized for local consolidation by the human reviewer in the Task 00.05 instruction. |
| 00.05 — Project Overview and Roadmap | Formally accepted and authorized for local consolidation by the human reviewer in the Task 00.06 instruction. |
| 00.06 — Scope Reconciliation and Sprint 00 Readiness | Formally accepted by the human reviewer in the Sprint 00 closure instruction, with documented caveats. |

## Preflight baseline

- The Alienware 16 Aurora AC16250 ran Ubuntu 24.04.5 LTS on x86_64, with 15 GiB visible RAM and 198 G available on the project filesystem at inspection time.
- Docker Engine 29.10.1 was active and accessible without sudo. Docker Compose v5.8.0 was available. Containerlab was unavailable on PATH. Ansible was installed according to package metadata, and CLI operation remained unverified.
- The kernel configuration and process namespace entry confirmed network namespace support by inspection. Namespace creation and traffic control operations were not tested.
- The host LAN, IPv6 prefixes, and existing Docker network allocations require comparison with the eventual lab address plan. No lab CIDRs were available for comparison.
- At preflight, the working tree was empty. Local HEAD pointed to main before the first commit. Origin matched the expected GitHub repository, and the remote announced no refs. The remote default branch remained unverified.
- Apache 2.0 was selected at preflight and included at Sprint 00 closure. The subsequent [pre-publication decision](#pre-publication-license-decision) superseded it.

## Task 00.03 design evidence

- Task 00.02 was consolidated in the first local commit, (local foundation history).
- The [architecture](docs/01-ARCHITECTURE.md) and [network topology](docs/02-NETWORK-TOPOLOGY.md) define the accepted design. The proposed IPv4 pools showed no overlap in the passive host route and Docker IPAM snapshot.
- The proposed OSPF hello/dead intervals are 2/8 seconds and the adjacency restoration limit is 20 seconds. Isolation, timing and resource estimates await deployment validation. Containerlab was unavailable in preflight.

- Acceptance caveats: Mermaid rendering was not verified. Isolation, timing and resource usage still require operational validation.

## Task 00.04 design evidence

- Task 00.03 was consolidated in the second local commit, (local foundation history).
- [Security and experiment safety](docs/03-SECURITY.md) and [service indicators and objectives](docs/04-SLO-SLI.md) are ready for human review. These are documentation deliverables. No operational control or experimental objective has been verified in this task.

- Accepted [reliability criteria](docs/04-SLO-SLI.md): 100% baseline success over 60 seconds per pair, separately from the 99.9% normal-service SLO and 0.1% error budget over a trailing 24-hour window. Fault detection is limited to 30 seconds, restored adjacency to Full within 20 seconds, and service recovery to 60 seconds with five consecutive successful probes. Record OSPF convergence, probe loss, RTT percentiles and jitter as indicators.
- Experimental acceptance requires three consecutive passing suites, each covering all three single ring-link faults. Mermaid rendering and all operational checks remain unverified. No experimental results have been measured.

## Task 00.05 design evidence

- Task 00.04 was consolidated in the third local commit, (local foundation history).
- The [README](README.md) summarizes the MVP and current state. The [roadmap](ROADMAP.md) proposes future sprint sequencing and maps all PRD requirements to decisions, planned work and expected evidence.
- [Availability evidence completeness](ROADMAP.md#availability-evidence-completeness) and [operational follow-up](ROADMAP.md#risks-and-pending-evidence) are documented. Operational results remain unmeasured.

- Correction cycle 1 restored the original Sprint 00–09+ sequence, placed Apache 2.0 LICENSE at Sprint 00 closure and moved the technical article after Sprint 08 acceptance. The roadmap records scope gaps for human review. The PRD, accepted ADRs and approved reliability criteria are unchanged.

## Task 00.06 closure review

- Task 00.05 was consolidated in the fourth local commit, (local foundation history).
- The previously accepted PRD, architecture, ADR-0004, ADR-0005, ADR-0006, README and roadmap were updated to reconcile original scope. The human reviewer formally accepted all 15 requirements and the six reconciled ADRs at Sprint 00 closure. The approved SLI, SLO and experimental protocol document remains unchanged.
- The closure review included the then-approved Apache 2.0 text. Review coverage, consistency, provenance and links as documentary closure criteria. Mermaid rendering and all operational controls and results remain unverified.
- The roadmap records [Sprint 01 prerequisites](ROADMAP.md#sprint-01-prerequisites), including Containerlab, Docker access, resource headroom, refreshed CIDR comparison and human authorization.

## Next action

Sprint 01 is **Pending Authorization**. The human reviewer authorized only the Sprint 00 closure and its local commit.

## Carried forward

- Containerlab was unavailable at preflight. Confirm current availability and Docker access and validate image provenance, resource headroom and the refreshed CIDR comparison before deploying.
- Verify namespaces, plane isolation, data-plane probe paths, OSPF timing, resource use, rollback and evidence completeness during separately authorized work. No experiment results have been measured.
- Mermaid rendering remains unverified. Static syntax and document consistency checks have been performed. Distribution compatibility review remains a public release prerequisite. Follow the [roadmap approval gates](ROADMAP.md#sprints-and-gates) and the [MVP criteria](docs/00-PRD.md).


## Pre-publication license decision

After Sprint 00 closure, the human reviewer selected the [MIT License](LICENSE) for publication of project artifacts, superseding Apache 2.0. NFR-04 and the public-facing documentation reflect this decision. Earlier decisions and commits remain historical records. The approved notice is Copyright (c) 2026 Jacivaldo Carvalho. Review third-party distribution terms before release.

Publication and the previous push authorization are suspended. Approve a sanitized publication candidate before any push. Sprint 01 remains pending authorization.
