# JC EdgeLink SRE product requirements

## Objective

Build an open-source Network Reliability Engineering lab that shows how three Edges communicate, how routing recovers from a link failure, and how an operator can verify that recovery from local evidence.

## MVP and functional requirements

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| FR-01 | Run exactly three Edges and three FRRouting routers in Containerlab. Each Edge connects to a different router, and the routers form a three-link ring. | The deployed topology and link inventory match the documented topology. |
| FR-02 | Run OSPFv2 on the router ring and make all three Edge networks reachable. | All three router-to-router adjacencies reach Full state, each router has routes to the remote Edge networks, and IPv4 probes succeed for all six ordered Edge pairs. |
| FR-03 | Observe Edge reachability, probe loss, and recovery time, with router adjacency and route snapshots for correlation. | Timestamped probes identify the Edge pair and scenario. Capture both routing-table entries for the affected Edge prefixes and OSPF adjacency states before, during, and after the fault. |
| FR-04 | Exercise a single router-to-router link failure and restoration through a bounded, repeatable procedure. | A baseline, fault, and restoration sequence is recorded. The remaining path carries Edge traffic, and the restored link returns to Full adjacency. |
| FR-05 | Provide an SRE runbook covering baseline checks, fault diagnosis, restoration, and evidence capture. | A reviewer can follow the runbook and identify the failed link and confirm restoration from the recorded observations. |

## Nonfunctional requirements

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| NFR-01 | Run locally on Ubuntu 24.04 LTS with 16 GB nominal RAM, without GPU or paid cloud dependencies. | Run the complete MVP on the target host with GPU device access disabled for all lab workloads and no out-of-memory termination. Record baseline and peak host memory use, the effective device configuration showing no GPU access, and the runtime dependency inventory and external service destinations observed during the run to verify that no paid cloud services are required. |
| NFR-02 | Keep lab addressing and fault actions within the lab boundary. Check CIDRs against host routes and existing Docker networks before deployment. | Record the CIDR comparison and the exact lab link targeted by each experiment. |
| NFR-03 | Make outcomes reproducible and reviewable. | Record component versions, topology revision, probe interval, fault timestamps, and the commands or procedure used. Remove secrets and unrelated host identifiers from shared evidence. |
| NFR-04 | Release project artifacts under the MIT License. | Before public release, verify the license text and check that distribution terms for included artifacts are compatible. |

## Original scope supplement

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| FR-06 | Provide local observability with Prometheus, Blackbox Exporter and Grafana, and route operational alerts through Alertmanager. Keep the PRD probe series on the data plane. | Match metrics and dashboards to timestamped data-plane observations, verify alert delivery on an approved condition, and retain independent routing and adjacency evidence. |
| FR-07 | Provide a local FastAPI backend backed by SQLite for access to run records. Preserve the run manifests and original observations. | Verify API responses and SQLite records against the original per-run evidence, including aborted status and persistence across restart. |
| FR-08 | Support tc/netem for separately authorized lab-only impairment profiles. Preserve the required single-ring-link failure and restoration scenarios. | Record the approved profile, target, observed impairment and rollback. Keep impairment evidence distinct from the core link-failure suite. |
| NFR-05 | Use pytest and GitHub Actions to verify the backend. Require at least 80% backend statement coverage. | Passing pytest and CI results with a coverage report whose denominator covers the backend source, including unexecuted backend modules. |
| NFR-06 | Provide a Makefile and versioned inputs for reproducible local development, lab lifecycle and tests. | Reproduce the documented lifecycle and test entry points from a clean checkout using declared prerequisites. |
| NFR-07 | Prepare a technical article after human acceptance of Sprint 08. Use reviewed, sanitized evidence and obtain separate publication authorization. | Record the Sprint 08 acceptance, trace article claims to verified results and obtain human review before publication. |

The existing [security requirements](03-SECURITY.md) and [reliability criteria](04-SLO-SLI.md) apply to the supplemental scope. Observability, API and storage remain local. Hosted CI verifies the project independently of the local lab runtime. Architectural reconciliation is recorded in [ADR-0004](adr/0004-observability.md), [ADR-0005](adr/0005-backend-persistence.md) and [ADR-0006](adr/0006-experiment-safety.md) and was accepted at Sprint 00 closure.

## Experimental goals and success criteria

Use one IPv4 reachability probe per second for each ordered Edge pair. Run a 60-second baseline and require every pair to report zero probe loss. Test each ring link separately, returning to a healthy baseline between trials. Record time from fault injection to the first of five consecutive successful probes for each pair. Report losses and the slowest pair per trial. Measure route and adjacency changes separately from traffic recovery.

The proposed MVP target is recovery within 60 seconds for every pair in all three trials. After re-enabling the failed link, measure the elapsed time until its OSPF adjacency reaches Full and verify that all ring adjacencies are Full. Define the maximum acceptable adjacency restoration time in Task 00.03. Record it separately from the probe-based service recovery time measured after fault injection. Require all six pairs to pass another 60-second baseline after restoration. These thresholds are acceptance targets, pending human review. Unrun trials have no result. A missed threshold is a failed criterion and must retain the supporting observations.

## Exclusions

The MVP excludes multi-link and router failure scenarios, routing protocols beyond OSPFv2, IPv6 routing, production traffic, capacity benchmarking, and platform dependencies beyond the stack specified above.

See [roadmap](../ROADMAP.md#sprints-and-gates) for approval gates and [project state](../PROJECT_STATE.md) for current evidence.
