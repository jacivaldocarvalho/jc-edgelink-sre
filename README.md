# JC EdgeLink SRE

**A local Network Reliability Engineering lab for routing, observability, and controlled failure recovery.**

[![License: MIT](https://img.shields.io/badge/license-MIT-2563eb)](LICENSE)
[![Sprint 00: Completed](https://img.shields.io/badge/Sprint%2000-Completed-15803d)](PROJECT_STATE.md#sprint-00)
[![Sprint 01: In progress](https://img.shields.io/badge/Sprint%2001-In%20progress-b45309)](PROJECT_STATE.md#next-action)

## Project Overview

JC EdgeLink SRE is an open-source lab designed to show what happens to end-to-end IPv4 traffic when a routed link fails. The planned MVP connects three Edges to three FRRouting routers in an OSPFv2 ring. It runs locally on Ubuntu 24.04 LTS with 16 GB nominal RAM, without a GPU or paid cloud services.

**Current state:** Sprint 00 is complete. Sprint 01 is complete (100%). Task 01.07 validated three consecutive six-node lifecycle runs within the sustained resource budget, with routing protocols and forwarding disabled. G05 is cleared. The [Sprint 01 audit](PROJECT_STATE.md#task-0108) accepted the local static CI and visual review of all nine Mermaid diagrams. G06 is cleared and G07 remains blocked. Routed end-to-end paths and experiments remain planned. [Project state](PROJECT_STATE.md#task-0107) records the scope, evidence and caveats.

## Motivation

An OSPF adjacency change tells an operator that routing state changed. It takes end-to-end evidence to determine whether traffic recovered, how much was lost, and whether the surviving path carried it. JC EdgeLink SRE brings those observations together in a repeatable lab with an explicit rollback procedure.

## Project Objectives

- Build a reproducible three-router lab with separate management and data planes.
- Correlate route and adjacency changes with the experience of all six ordered Edge pairs.
- Exercise bounded single-link failures and collect evidence for detection, convergence, restoration, and service recovery.
- Produce practical dashboards, alerts, and a runbook backed by reproducible test and experiment records.

## Real-World Applications

| Context | What the lab can help examine |
| --- | --- |
| ISPs and telecommunications | Alternate-path behavior in ring designs and the impact of a link outage on traffic. |
| Network operations centers (NOCs) and SRE | How to correlate alarms, routing state, and active probes during incident diagnosis. |
| Enterprise networks and data centers | Management-plane isolation and validation of failover between routed segments. |
| Network automation and research | Repeatable topology changes, controlled fault scenarios, and comparison of observations across runs. |

## Architecture and Topology

The diagrams describe the accepted design. Docker Compose owns the containers and management bridge. Containerlab attaches the data links through `ext-container`. Probes use Edge data interfaces and traverse the router ring. Run files preserve the source evidence for analysis and the planned local backend.

```mermaid
flowchart TD
    operator["Local operator"] --> compose["Docker Compose"]
    operator --> clab["Containerlab ext-container"]
    compose --> management["Internal management bridge"]
    clab --> lab["Edge and FRRouting data links"]
    management --> snapshots["Route and adjacency snapshots"]
    lab --> probes["Data-plane probe observations"]
    probes --> metrics["Prometheus, Grafana and Alertmanager"]
    probes --> evidence["Local run evidence"]
    snapshots --> evidence
    evidence --> database["SQLite"]
    database --> api["Local FastAPI"]
```

Each Edge has one data attachment. The three router links form the OSPFv2 area 0 ring. The management bridge is outside the ring and outside OSPF.

```mermaid
flowchart TB
    R1 --- R2
    R2 --- R3
    R3 --- R1
    R1 --- E1
    R2 --- E2
    R3 --- E3
```

See the [architecture and ADRs](docs/01-ARCHITECTURE.md#decision-records) and the [network topology](docs/02-NETWORK-TOPOLOGY.md) for interfaces, addressing, and probe path checks.

## Technology Stack

| Domain | Planned tools and protocols |
| --- | --- |
| Local lab | Ubuntu 24.04 LTS, Docker Compose, Containerlab `ext-container` |
| Routing | FRRouting, IPv4, OSPFv2 |
| Active probing and observability | Blackbox Exporter, Prometheus, Grafana, Alertmanager |
| Controlled impairments | Linux traffic control, tc/netem, for separately authorized lab profiles |
| Backend and persistence | Python, FastAPI, SQLite, local run files |
| Quality and reproducibility | pytest, GitHub Actions, Makefile and versioned inputs |

## Engineering Competencies

- **Network design:** IPv4 subnetting, point-to-point links, single-area OSPFv2, alternate paths, and management isolation.
- **Reliability engineering:** SLI and error budget design, evidence-based incident analysis, bounded experiments, and rollback.
- **NetDevOps and infrastructure:** Containerized lab design, repeatable lifecycle workflows, and CI test planning.
- **Observability and backend design:** Active probing, metric and alert design, and traceability from API views to stored run evidence.

## Reliability Targets and Failure Scenarios

These are acceptance targets for future runs.

| Indicator | Target or evaluation rule |
| --- | --- |
| Healthy baseline | 100% success for every ordered IPv4 pair over 60 seconds at one probe per second. |
| Availability | At least 99.9% per ordered pair over a trailing 24-hour normal-service window, with a 0.1% error budget. Predeclared intentional faults are reported separately. |
| Fault detection | Within 30 seconds of confirmed fault injection. |
| Service recovery | Within 60 seconds of injection to the first of five consecutive successful probes, confirmed by the fifth reply. |
| Adjacency restoration | Both endpoints observe OSPF Full within 20 seconds of link re-enable. |
| Experimental acceptance | Three consecutive passing suites, each covering all three single ring-link failures. |

The core suite exercises one ring link at a time, verifies the surviving path and restores the healthy baseline before the next trial. A separate isolation check requires data probes to fail when an Edge data link is disabled while management remains accessible. Authorized tc/netem profiles have separate evidence and rollback checks. IPv6 routing, router failures, simultaneous link failures, and production traffic are outside the MVP.

The [SLI and SLO specification](docs/04-SLO-SLI.md) defines probe loss, RTT percentiles, jitter, route convergence and data completeness. [Experiment safety](docs/03-SECURITY.md) defines stop conditions.

## Roadmap and Implementation Status

| Stage | Scope |
| --- | --- |
| Sprint 00 — Completed | Requirements, architecture, security, reliability criteria, and roadmap. See the subsequent [license decision](PROJECT_STATE.md#pre-publication-license-decision). |
| Sprint 01 — Completed | 100% complete. Task 01.08 accepted and G06 cleared. Hosted CI validation follows authorized publication. G07 remains blocked. |
| Sprint 02 — Planned | OSPF routing and full data-plane isolation tests. |
| Sprints 03–05 — Planned | Observability, failure injection, SLIs, SLOs, alerting, and runbooks. |
| Sprints 06–07 — Planned | Backend and persistence, followed by testing, security, and CI. Backend statement coverage of at least 80% is a future acceptance criterion. |
| Sprints 08–09+ — Planned | Integrated MVP and future enhancements. The technical article follows human acceptance of Sprint 08. |

The [roadmap](ROADMAP.md) tracks sprint gates and expected evidence. The [project state](PROJECT_STATE.md) records completed work and approvals.

## Getting Started

Start with the [PRD](docs/00-PRD.md) and [topology](docs/02-NETWORK-TOPOLOGY.md) to review the design. Before deployment, the [Sprint 01 prerequisites](ROADMAP.md#sprint-01-prerequisites) call for authorization, Containerlab availability, Docker access, host capacity, and a fresh CIDR check. Docker was accessible at preflight. Containerlab v0.83.0 was subsequently verified in assisted trials. The [six-node topology](lab/README.md) was validated in a temporary assisted session. The [Makefile lifecycle targets](lab/README.md#lifecycle-commands) were validated with protected Project Owner operation on the approved local host. See the [approved lab images](lab/images/frr/README.md#approved-image-identities).

## Documentation

| Reference | What it covers |
| --- | --- |
| [Product requirements](docs/00-PRD.md) | MVP scope, exclusions, and acceptance evidence |
| [Architecture](docs/01-ARCHITECTURE.md) and [ADRs](docs/01-ARCHITECTURE.md#decision-records) | Components, interfaces, and accepted decisions |
| [Network topology](docs/02-NETWORK-TOPOLOGY.md) | Data and management planes, interfaces, routes, and timers |
| [Security](docs/03-SECURITY.md) and [reliability](docs/04-SLO-SLI.md) | Trust boundaries, safe experiments, and measurement methods |
| [Roadmap](ROADMAP.md) and [project state](PROJECT_STATE.md) | Traceability and current approvals |

## Author and License

**Project author:** [jacivaldocarvalho](https://github.com/jacivaldocarvalho), the GitHub account associated with the project repository.

Project license: [MIT](LICENSE).
