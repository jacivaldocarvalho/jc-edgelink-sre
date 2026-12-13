# JC EdgeLink SRE roadmap

This roadmap records the original sprint sequence and full project scope. The [PRD](docs/00-PRD.md), [accepted ADRs](docs/01-ARCHITECTURE.md#decision-records) and [security and reliability requirements](docs/04-SLO-SLI.md) remain authoritative. Scope gaps require human reconciliation before implementation. [Project state](PROJECT_STATE.md) records current authorization.

## Sprints and gates

Each sprint depends on human acceptance and closure of its predecessor, as applicable, and explicit authorization to proceed. Review each deliverable against the evidence below. Push requires formal acceptance and explicit authorization under governance.

| Sprint | Planned deliverables and dependencies | Acceptance evidence |
| --- | --- | --- |
| 00 — Planning and Documentation | Preflight, requirements, design, ADRs, security, SLOs and roadmap. Add the approved Apache 2.0 LICENSE at sprint closure. | QA verifies documentation, coverage and approved license text. Human approval required for closure. |
| 01 — Containerlab and FRRouting | Local six-node lab, FRRouting images, repeatable Makefile lifecycle. Requires Containerlab and fresh address and resource checks. | Inventory, mapped links, versioned inputs and a reproducible local deployment and cleanup record. |
| 02 — OSPF Routing | IPv4 addressing, OSPFv2 and plane isolation. Requires the lab. | Three Full adjacencies, remote Edge routes, six successful ordered data-plane pairs and negative bypass evidence. |
| 03 — Observability | Prometheus, Blackbox Exporter and Grafana. Requires verified routes and probe isolation. | Traceable data-plane samples, correlated route and adjacency snapshots, and dashboards matching recorded observations. Stack adoption requires the scope gate below. |
| 04 — Failure Injection | Authorized single-link trials and tc/netem for approved lab-only fault profiles. Requires observability and verified rollback. | Target, fault, alternate path, stop and restoration records. Preserve the approved link-down scenario. Extra impairment profiles require human approval. |
| 05 — SLIs, SLOs, Alerting and Runbooks | Availability and recovery reports, Alertmanager and an operator runbook. Requires traceable trial evidence. | Reconciled probe windows, correct budget and recovery calculations, verified alert delivery and a reviewed diagnosis and restoration procedure. |
| 06 — Backend and Persistence | FastAPI and SQLite for local backend and persistence. Requires an approved reconciliation with ADR-0005. | Verified API behavior, durable run records and agreement with source observations and run status. |
| 07 — Testing, Security and CI | pytest, backend coverage of at least 80%, security validation and GitHub Actions. Requires a backend coverage scope before measurement. | Passing tests, statement coverage report for backend code, reviewed security findings and reproducible CI checks using documented Makefile targets. |
| 08 — Integrated MVP and Technical Article | Integrate and validate the full MVP locally. Draft and publish the technical article only after human acceptance of Sprint 08. Publication requires separate authorization. | Three consecutive passing suites, complete availability evidence, local resource and isolation evidence, and reproduction from a clean checkout. The article uses reviewed, sanitized evidence after acceptance. |
| 09+ — Future Enhancements | Candidate extensions, including IPv6 evolution, subject to future approval. | Define requirements, ADR updates and acceptance criteria before implementation. |

```mermaid
flowchart LR
    s00["00 Planning"] --> s01["01 Containerlab and FRRouting"] --> s02["02 OSPF Routing"]
    s02 --> s03["03 Observability"] --> s04["04 Failure Injection"]
    s04 --> s05["05 SLIs, SLOs, Alerting and Runbooks"] --> s06["06 Backend and Persistence"]
    s06 --> s07["07 Testing, Security and CI"] --> s08["08 Integrated MVP acceptance"]
    s08 --> article["Technical article"]
    s08 --> future["09+ Future Enhancements"]
```

## Requirement traceability

ADR identifiers below refer to the [decision register](docs/01-ARCHITECTURE.md#decision-records). Each row identifies the sprint accountable for producing the evidence.

| PRD | ADRs | Sprint | Expected evidence |
| --- | --- | --- | --- |
| FR-01 | 0001, 0002 | 01 | Inventory of exactly three Edges and three FRRouting routers with six mapped data links. |
| FR-02 | 0002, 0003 | 02 | All three ring adjacencies Full, remote Edge routes installed, and probe success for six ordered IPv4 pairs. |
| FR-03 | 0004, 0005 | 03, 05 | Timestamped per-pair probes, loss and recovery summaries, and correlated adjacency and route snapshots. Sprints 04 and 08 supply fault-run measurements. |
| FR-04 | 0002, 0006 | 04, 08 | Recorded baseline, fault, alternate path, restoration and post-restoration checks for each ring link across three consecutive successful suites. |
| FR-05 | 0004, 0005, 0006 | 05 | Reviewer follows the runbook, diagnoses a failed link and verifies restoration from evidence. Sprint 08 confirms the procedure during authorized trials. |
| NFR-01 | 0001, 0005 | 08 | Complete run with baseline and peak memory, no out-of-memory termination, effective GPU-disabled configuration, dependency inventory and observed external destinations. |
| NFR-02 | 0003, 0006 | 01, 02, 04, 07 | Current host and Docker CIDR comparison, isolation and negative bypass checks, authorized fault target and restoration records. |
| NFR-03 | 0004, 0005 | 03, 05, 07, 08 | Reproducible, sanitized manifest with component versions, topology revision, cadence, fault timestamps, raw observations and procedure. |
| NFR-04 | Release policy, no ADR required | 00, 08 | Apache 2.0 LICENSE at Sprint 00 closure and compatibility review for distributed artifacts before public release. |

## Original scope and approval gaps

| Original scope | Trace | Gap or decision gate |
| --- | --- | --- |
| Prometheus, Blackbox Exporter, Grafana, Alertmanager | FR-03, FR-05, NFR-03. ADR-0003 and ADR-0004. Sprints 03 and 05. | The PRD does not name this stack and excludes additional platform dependencies. Review it against host-local evidence, data-plane probe isolation and local-only boundaries. |
| FastAPI and SQLite | FR-03, NFR-03. ADR-0005. Sprint 06. | The accepted MVP uses a host-local runner and files. Its alternatives discuss a network API and database. Approval is required to decide their scope and reconcile the ADR before implementation. |
| tc/netem | FR-04, NFR-02. ADR-0006. Sprint 04. | The PRD specifies a single-link failure and restoration. Approve any additional impairment profile and its stop and restoration criteria separately. |
| pytest, backend coverage of at least 80%, GitHub Actions | NFR-01, NFR-03. Sprints 07 and 08. | The PRD does not set tooling or a coverage threshold. CI checks must preserve the local MVP execution and document any hosted verification boundary. |
| Makefile and reproduction from a clean checkout | NFR-03. Sprints 01, 07 and 08. | The PRD requires reproducible evidence and does not name Makefile targets or clean-checkout acceptance. |
| Technical article | NFR-03 and NFR-04. After Sprint 08 acceptance. | The PRD does not require publication. Use accepted, sanitized evidence and obtain publication authorization. |

## Availability evidence completeness

Apply the accepted [window and budget rules](docs/04-SLO-SLI.md#evaluation-windows-and-error-budget). For each report, record the trailing 24-hour bounds, declared normal-service intervals, probe cadence and ordered pairs. Derive the expected slot inventory from the schedule and run timeline independently of received results. Record lab downtime and authorized exclusions with start, end, reason and authorization. Preserve experimental probe records separately, including results during exclusions.

Reconcile each eligible slot against one unambiguous success or failure for the corresponding pair. Report expected, successful, failed, missing and ambiguous counts, eligible coverage and excluded intervals per pair. Complete evidence requires expected = successful + failed, with zero missing or ambiguous slots and a nonzero denominator. An empty or incomplete window is unevaluable. Do not fill absent observations or shrink the denominator to obtain a verdict. Apply the unrounded availability ratio and whole-slot error budget only to complete windows. Keep the separate 60-second zero-loss baseline and report limited coverage when the lab ran for only part of the trailing window.

## Risks and pending evidence

| Item | Affected gate | Required follow-up |
| --- | --- | --- |
| Containerlab unavailable at preflight | Sprint 01 | Confirm availability under separate authorization before deployment. |
| Changing host routes or Docker networks | Sprints 01 and 02 and every experiment | Recheck CIDRs before deployment and validate effective management isolation and data-plane probe paths. |
| Resource capacity, OSPF timers, namespace operations and restoration remain unverified | Sprints 01, 02 and 08 | Confirm host headroom, isolation and runtime behavior. Measure resource, detection, convergence and recovery results on the target host. |
| Incomplete or sparse observation windows | Sprints 03, 05 and 08 | Audit scheduled slots, coverage gaps and exclusions before issuing SLO verdicts. |
| Mermaid rendering unverified and Ansible CLI unverified at preflight | Documentation and any future Ansible use | Render when an authorized renderer is available. Verify the CLI if later work depends on it. |
| Apache 2.0 file pending | Sprint 00 closure and public release | Add the approved license text at closure and review distribution terms before release. |
