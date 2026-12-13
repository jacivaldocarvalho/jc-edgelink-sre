# JC EdgeLink SRE

JC EdgeLink SRE is an open-source Network Reliability Engineering project for observing how a small routed network responds to a link failure. The MVP is designed to run locally on Ubuntu 24.04 LTS with 16 GB nominal RAM, without a GPU or paid cloud services.

## What the lab will do

Three Edges will connect to three FRRouting routers in a ring deployed with Containerlab and Docker. OSPFv2 will route IPv4 traffic between the Edges. A separate local management plane will support operation and evidence collection while end-to-end probes traverse the data plane.

The lab will measure reachability, loss and recovery during one ring-link failure at a time. Local evidence will correlate probes with routing and adjacency changes. A runbook will guide diagnosis, restoration and evidence capture. IPv6 routing, router or multi-link failures, production traffic and capacity benchmarking are outside the MVP.

## Planned delivery

The [roadmap](ROADMAP.md) sequences container deployment, routing, observability, faults, reliability operations, backend, testing and integration. The original scope names Prometheus, Blackbox Exporter, Grafana, Alertmanager, FastAPI, SQLite, tc/netem, pytest, GitHub Actions and a Makefile. Planned verification includes at least 80% backend test coverage and reproduction from a clean checkout. See the [scope reconciliation](ROADMAP.md#original-scope-reconciliation) for the changes accepted at Sprint 00 closure. The technical article follows human acceptance of Sprint 08.

## Status

The architecture and security and reliability baselines have been accepted. Sprint 00 is complete and Sprint 01 awaits separate authorization. The original stack reconciliation was accepted at Sprint 00 closure. The topology, probes and failure experiments remain planned. Docker was available at preflight, Containerlab was unavailable on PATH, and no operational results have been measured. The approved project license is Apache 2.0. The official text is in [LICENSE](LICENSE).

## Project references

| Document | Purpose |
| --- | --- |
| [PRD](docs/00-PRD.md) | Scope, requirements and experimental goals |
| [Architecture and ADRs](docs/01-ARCHITECTURE.md#decision-records) | Components, boundaries and accepted decisions |
| [Network topology](docs/02-NETWORK-TOPOLOGY.md) | Interface map, addressing and OSPFv2 |
| [Security](docs/03-SECURITY.md) | Trust boundaries, stop conditions and rollback |
| [SLIs and SLOs](docs/04-SLO-SLI.md) | Measurement, error budget and experiment criteria |
| [Roadmap](ROADMAP.md) | Sprint sequence, requirement traceability and evidence gates |
| [Project state](PROJECT_STATE.md) and governance | Current authorization, risks, approvals and ownership |
