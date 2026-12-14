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

Sprint 01 is **Completed (100%)**. Task 01.08 is complete and G06 is cleared. G07 is complete. Sprint 02 requires separate Project Owner authorization.

## Carried forward

- Containerlab v0.83.0 was verified after preflight. Before full deployment, recheck Docker access, approved image provenance, resource headroom, CIDR overlap and operational authorization.
- Verify namespaces, plane isolation, data-plane probe paths, OSPF timing, resource use, rollback and evidence completeness during separately authorized work. No experiment results have been measured.
- Local Mermaid visual verification passed in [Task 01.08](#mermaid-visual-validation). Distribution compatibility review remains a public release prerequisite. Follow the [roadmap approval gates](ROADMAP.md#sprints-and-gates) and the [MVP criteria](docs/00-PRD.md).


## Pre-publication license decision

After Sprint 00 closure, the human reviewer selected the [MIT License](LICENSE) for publication of project artifacts, superseding Apache 2.0. NFR-04 and the public-facing documentation reflect this decision. Earlier decisions and commits remain historical records. The approved notice is Copyright (c) 2026 Jacivaldo Carvalho. Review third-party distribution terms before release.

The pre-publication decision suspended the previous push authorization and required a sanitized publication candidate. Any future push requires explicit authorization.

## Task 01.03

Container Images

**Status: Completed.** The Project Owner formally accepted the consolidated Task 01.03 deliverables and cleared G03. ADR-0007 is **Accepted**.

- The Project Owner approved the [amd64 image identities and evidence](lab/images/frr/README.md#approved-image-identities), Docker Compose plus Containerlab `ext-container` and [protected D07 teardown](docs/adr/0007-frr-image-strategy.md#protected-teardown-d07).
- The approved CCV-C recorded 12 PASS, 5 WARN, 3 PENDING and 0 FAIL. It covers isolated tests, one-router and one-Edge integration and documentary controls. The six-node deployment, full isolation and resource evidence remain pending.
- [RA-001](docs/adr/0007-frr-image-strategy.md#ra-001-conditional-security-risk-acceptance) is **Accepted — Conditional** through 2027-03-13 for R1–R3 only. The CC14 exception permits the FRR writable root because its startup needs a writable PID-lock directory. Alpine ran with a read-only root. Keep `no-new-privileges` on both.
- [Residual CVE decision](docs/adr/0007-frr-image-strategy.md#residual-cve-decision): CVE-2026-140044 is not applicable to the audited digests. CVE-2026-120221, CVE-2026-120033 and CVE-2026-119776 were conditionally accepted with the approved scope, controls and revocation triggers, no later than 2027-03-13.
- Restricted evidence includes Stage A acquisition and SBOM, Stage B build and audit, Stage C startup and inventory, and CCV-A/B1/B2/C control records. The protected D07 evidence archive SHA-256 is `bd6af974402cafc85250324ed2dbe797620afbe691f91cae260f5d1ce9212092`. D07 verified recovery, idempotence, guard refusal and final inventories. The host comparison excluded the volatile bridge `gc_timer` only.

G03 was cleared at Task 01.03 closure. See [Task 01.04](#task-0104) for the later topology evidence.

## Task 01.04

Network Topology

**Status: Completed.** The Project Owner formally accepted the assisted validation and cleared G04.

- [Compose and Containerlab topology](lab/README.md) ran temporarily with three FRRouting routers and three Alpine Edges. The six links and twelve data IPv4 interfaces matched the approved plan. Direct, source-bound probes passed in both directions on every link.
- Effective controls were verified across 21 processes. The FRR baseline loaded with OSPFv2, BGP, OSPFv3 and forwarding disabled. RA-001, the CC14 writable FRR root exception and conditional CVE decisions remain in force.
- Native Containerlab destroy left veth and SSH artifacts. Protected D07 verified six link pairs and sandbox identities, removed the residues, and gated Compose teardown. The Docker and Git baselines matched, and the host comparison normalized only the volatile bridge `gc_timer` field.
- The operator archived evidence and removed the staging under the persistent lock. The first attempt stopped when the lock was occupied. After release and reacquisition, the lock inode and staging ownership were verified. No concurrent operation was observed. The interval between lock holders had no continuous lock protection.
- The private operational evidence archive SHA-256 is `3b5164c60eef2802f05c415d5e44105ec4daea22c0fb29ad4f13400fd25265b7`. The six-node run verified direct connectivity. See [Task 01.05](#task-0105) for the subsequent isolation evidence. See [Task 01.06](#task-0106) for lifecycle automation. Task 01.08 and Sprint 02 retain their pending work.

## Task 01.05

Network Isolation

**Status: Completed.** The Project Owner accepted the assisted six-node isolation validation. Sprint 01 is 62.5% complete. G05 remains blocked, and Task 01.06 requires separate authorization.

| Control | Accepted result and scope |
| --- | --- |
| CC07 | PASS with OSPFv2, BGP, OSPFv3 and IPv4/IPv6 forwarding disabled. The isolated management bridge remained reachable from the host to all six nodes while source-bound probes failed in both directions across the disabled E1–R1 data link. |
| CC08 | PASS for observed local controls. No published ports or non-loopback TCP/UDP listeners were observed. Docker firewall rules showed IPv4 boundary drops for the management bridge, with no overriding rules in DOCKER-USER. Off-link IPv4 and IPv6 route lookups were rejected on all six nodes. The trial did not use external clients or transmit probes to outside destinations. |
| CC10 | PASS for the approved interfaces, IPv4 addresses and connected routes on all six nodes. Wrong-plane ingress and remote Edge route lookups were rejected in the unrouted baseline. |

The initial recovery probe miss is retained in the [consolidated Sprint 02 follow-up](#sprint-02-e1-recovery-follow-up).

Protected D07 removed the identified link and SSH residues before Compose teardown. Docker and Git inventories matched their baselines. Host comparison normalized only the volatile bridge `gc_timer` in addition to the baseline capture's existing volatile address and route fields. The staging was removed under the lock. The private evidence archive SHA-256 is `bff660ef61e15cefd1fb9265d9958ba6acf15cb475ddcedbc10c2bffebd05bfb`. The recovery probe log SHA-256 is `b659a359329d86e3bc26b4921d9e6dccf0a209771072575ddfa8bef97401cf0b`.

[RA-001, CC14 and the conditional CVE decisions](docs/adr/0007-frr-image-strategy.md) remain in force. See [Task 01.07](#task-0107) for the subsequent resource validation. See [Task 01.08](#task-0108) for the audit and remaining Sprint 02 work.

## Task 01.06

Lifecycle Automation

**Status: Completed.** The Project Owner accepted the [Makefile lifecycle](lab/README.md#lifecycle-commands) and the assisted revalidation. At that closure, Sprint 01 reached 75% and G05 remained blocked pending [Task 01.07](#task-0107).

- LA-001–LA-003 were resolved in correction cycle 1/3. The supervisor read the per-request `archive` flag before initialization on the success path. The resulting `UnboundLocalError` closed the client connection without a response and released the lifecycle lock while the lab was active. Initializing `archive = False` for every request fixed that path without changing the architecture. Targeted regressions reproduced the original exception, EOF and lock release and then verified responses, exception handling, exclusion, recovery and idempotence with simulated lab actions.
- Operational evidence covers all six Make targets. A second `lab-up` preserved node IDs, PIDs, sandboxes and bridge membership. Active status and isolation tests passed. The Project Owner interrupted the idle supervisor, and the recovered supervisor read the intact topology, rejected a new up request and completed guarded teardown. The interruption released the lock. Recovery reacquired the same lock and confirmed resource identities, with no observed concurrent mutation. A second `lab-down` confirmed the lab was already down.
- The six-node execution preserved [RA-001, CC14 and the conditional CVE decisions](docs/adr/0007-frr-image-strategy.md). The effective allowlists, confinement, disabled forwarding and absence of OSPFv2, BGP and OSPFv3 were verified. D07 postconditions passed before Compose down. Host, Docker and Git reconciled with their baselines, with bridge `gc_timer` normalized in addition to the baseline capture's volatile address and route fields.
- Restricted evidence SHA-256 values: operational archive `59281191c5faacc4e05498509b3495471318738c842c331484a40c526d7f8b4e`, original failure reproduction `457b6241c0294a0890c431f1e4a4ecefd07de0c31f4909c96963eb2dbabb1073`, and passing regression log `c2b26947bc7528a070abbd9e687ac27fa4f35db6a0cbfa3b801e8a6cc652ba3c`.

### Sprint 02 E1 recovery follow-up

Five initial source-bound R1-to-E1 probe misses followed restoration of the E1 data interface: one in Task 01.05, one in Task 01.06, and one in each of the three Task 01.07 cycles. Task 01.05 later received 2/2 replies in both directions after revalidating resource identities. Task 01.06 recorded one miss before both directions passed within the bounded retry sequence. In Task 01.07, both directions passed on the next recovery attempt in each cycle. The cause and exact recovery time remain undetermined. Track these as one Sprint 02 follow-up by correlating carrier, neighbor state, routing events and timestamped probes against the approved recovery criteria. Full routed bypass validation remains pending.

## Task 01.07

**Status: Completed.** The Project Owner approved formal closure after the CPU budget re-audit. Sprint 01 is 87.5% complete and G05 is cleared. At that closure, Task 01.08 still required separate authorization.

Preflight passed. The approved Makefile completed three consecutive cycles of startup, status, functional and isolation tests, and teardown. Every cycle verified six containers, six links, twelve IPv4 data interfaces and the applicable effective controls. [RA-001, CC14 and the conditional CVE decisions](docs/adr/0007-frr-image-strategy.md) remained in force. The protected lifecycle applied the integral lock and D07 postconditions before Compose down. Git, Docker and host inventories reconciled after each cycle. Host comparison normalized the volatile bridge GC timer under the accepted D07 procedure.

| Cycle | Baseline / run samples | Peak incremental RAM (MiB) | Peak incremental CPU, 60 s / 1 s (logical CPUs) | Peak incremental disk (MiB) | Minimum free disk (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 61 / 177 | 251.4 | 1.146 / 8.35 | 62.47 | 196.70 |
| 2 | 61 / 224 | 269.7 | 1.147 / 8.38 | 62.58 | 196.70 |
| 3 | 61 / 168 | 300.2 | 1.130 / 8.56 | 62.49 | 196.70 |

Each cycle sampled once per second with zero missing slots and a 60-second baseline. The [approved methodology](docs/01-ARCHITECTURE.md#resource-measurement) subtracts the baseline median host CPU rate and compares the highest rolling 60-second mean against two sustained logical CPUs. All cycles met that limit, the 3 GiB RAM limit, and the 5 GiB free disk requirement. The one-second peaks occurred during lab startup. Host-wide counters leave individual attribution to lab processes, Docker, Containerlab and unrelated host activity indeterminate.

The workflow ran locally with approved local images and without a GPU assigned to the containers. Cloud independence was observed for this workflow. An external disconnect test and an external client probe were outside the recorded run. Each cycle recorded one initial E1 recovery probe miss followed by successful probes in both directions. See the [single Sprint 02 follow-up](#sprint-02-e1-recovery-follow-up).

The verified private evidence manifest SHA-256 is `ce8afe1375f6a184d08b25f30e76faef55269c4621284d1c05f1c4b9c5f8b42d` and covers all 17 files. Raw sample SHA-256 values follow in cycle order.

1. `3283a0d8f8ee0ae64723a81e4d41d1a92df3f0204821342b5ea6695fb778573b`
2. `c3d8ef71d2b486cb5979e24d0cb1471048c4e2f21ef25139987da7581725cfd4`
3. `cec8bbeea9bc6a670cdd0cc1c14796f5ada349a5dd19cf464e4767d6707935eb`

## Task 01.08

**Status: Completed.** The Project Owner accepted the integrated audit, local visual validation of all nine Mermaid diagrams, and the initial GitHub Actions workflow. Sprint 01 is 100% complete and G06 is cleared.

The Project Owner authorized the G07 publication retry on 2026-12-14 after updating GitHub CLI authentication with the `workflow` scope. Git used the updated credential and published six commits by fast-forward from `9817bb2f9e11b7a7ae4e53d2b07cd5e3d245dcfc` to `ad48982150377c81879cbae4f653e4682f09bd0e`. The local and remote `main` tips matched after the push. Local push protections remained configured, with a process-scoped exception for publication. The hosted [Static CI run](https://github.com/jacivaldocarvalho/jc-edgelink-sre/actions/runs/49269650028) passed for the published commit. Sprint 02 remains pending separate authorization.

| Audit area | Result | Evidence and scope |
| --- | --- | --- |
| Topology and reproducibility | PASS | FR-01 and NFR-06 trace to the [approved topology](docs/02-NETWORK-TOPOLOGY.md), versioned Compose and Containerlab inputs, and Tasks 01.04–01.07. NFR-01 and NFR-02 have six-node evidence within the local unrouted scope. NFR-03 retains private, hash-addressed records. Integrated MVP acceptance remains future work. |
| Evidence integrity | PASS | Reconciled the Alpine and FRR SBOMs, approved OCI archive, D07 archive, Tasks 01.04–01.06 archives and supplemental logs, and all 17 files of the Task 01.07 manifest. Git object integrity also passed. |
| Conditional security controls | PASS within audited scope | [ADR-0007](docs/adr/0007-frr-image-strategy.md) remains authoritative. RA-001 applies only to R1–R3, with the CC14 writable FRR root exception and `no-new-privileges` for both node types. Preserve the CVE scope, expiry and revocation criteria, effective checks per deployment and integral D07 teardown. |
| Documentation | PASS for source review | English documentation, local references and the topology, isolation, approval and recovery diagram sources were reviewed. |
| Mermaid rendering | PASS locally | All nine tracked diagrams passed [visual review](#mermaid-visual-validation) in Mermaid 11.12.2. GitHub-hosted rendering was outside this check. |
| Static CI | PASS locally | [make ci](lab/README.md#static-ci) checks repository syntax, workflow policy, topology and local documentation references. Run the hosted workflow as a post-publication validation after authorized push. Sprint 07 retains full CI, pytest, backend statement coverage of at least 80%, and security validation. |

Sprint 02 retains Full OSPFv2 adjacency, remote Edge routes, all six ordered data-plane probe paths, routed isolation and negative bypass evidence, restoration timing and the [consolidated E1 follow-up](#sprint-02-e1-recovery-follow-up). The local firewall and cloud evidence retains its previously documented limits. D07 and the deployment security checks recur with every run.

### Mermaid visual validation

Rendered and visually inspected all nine tracked diagrams using the official [Mermaid 11.12.2 release](https://github.com/mermaid-js/mermaid/releases/tag/mermaid%4011.12.2) in local Chromium. The temporary npm archive matched the registry's SHA-512 integrity value. Its SHA-256 was `c4ab1840638b1735135090c667382e89cc353b46b56761514a3d0a8a80963832`.

| Source | Diagrams | Visual result |
| --- | ---: | --- |
| [README](README.md) | 2 | Architecture flow and six-node ring. Narrowed the architecture diagram by using a top-down layout. |
| [Roadmap](ROADMAP.md) | 1 | Sprint dependencies and article gate. A top-down layout preserves legibility at reduced widths. |
| [Architecture](docs/01-ARCHITECTURE.md) | 2 | Clear Compose and Containerlab responsibilities and observability flow. |
| [Network topology](docs/02-NETWORK-TOPOLOGY.md) | 1 | Six links and twelve endpoints agree with the IPv4 table and versioned topology. |
| [Security](docs/03-SECURITY.md), [SLIs and SLOs](docs/04-SLO-SLI.md), and [ADR-0003](docs/adr/0003-plane-isolation.md) | 3 | Legible rollback, recovery and plane boundaries consistent with the approved text. |

The final render had no content outside the SVG viewports. Temporary renderer, browser profile and output files were removed.
