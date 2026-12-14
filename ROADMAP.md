# JC EdgeLink SRE roadmap

This roadmap records the original sprint sequence and full project scope. The [PRD](docs/00-PRD.md), [architecture decisions](docs/01-ARCHITECTURE.md#decision-records) and [security and reliability requirements](docs/04-SLO-SLI.md) remain authoritative. The Sprint 00 scope reconciliation is accepted. Implementation requires separate sprint authorization. [Project state](PROJECT_STATE.md) records current authorization.

## Sprints and gates

Each sprint depends on human acceptance and closure of its predecessor, as applicable, and explicit authorization to proceed. Review each deliverable against the evidence below. Push requires formal acceptance and explicit authorization under the current [publication decision](PROJECT_STATE.md#pre-publication-license-decision).

| Sprint | Planned deliverables and dependencies | Acceptance evidence |
| --- | --- | --- |
| 00 — Planning and Documentation | Preflight, requirements, design, ADRs, security, SLOs and roadmap. The closure baseline included a license file. See the [subsequent MIT decision](PROJECT_STATE.md#pre-publication-license-decision). | QA verifies documentation, coverage and approved license text. Human approval required for closure. |
| 01 — Containerlab and FRRouting | Local six-node lab with the approved [image and lifecycle strategy](docs/adr/0007-frr-image-strategy.md), Docker Compose and Containerlab `ext-container`. Implement a repeatable Makefile lifecycle with protected D07 teardown. Requires fresh address and resource checks. | Inventory, mapped links, versioned inputs and a reproducible local deployment and cleanup record. |
| 02 — OSPF Routing | IPv4 addressing, OSPFv2 and plane isolation. Requires the lab. | Three Full adjacencies, remote Edge routes, six successful ordered data-plane pairs and negative bypass evidence. |
| 03 — Observability | Prometheus, Blackbox Exporter and Grafana. Requires verified routes and probe isolation. | Traceable data-plane samples, correlated route and adjacency snapshots, and dashboards matching recorded observations. Stack adoption follows the accepted scope reconciliation below and requires sprint authorization. |
| 04 — Failure Injection | Authorized single-link trials and tc/netem for approved lab-only fault profiles. Requires observability and verified rollback. | Target, fault, alternate path, stop and restoration records. Preserve the approved link-down scenario. Extra impairment profiles require human approval. |
| 05 — SLIs, SLOs, Alerting and Runbooks | Availability and recovery reports, Alertmanager and an operator runbook. Requires traceable trial evidence. | Reconciled probe windows, correct budget and recovery calculations, verified alert delivery and a reviewed diagnosis and restoration procedure. |
| 06 — Backend and Persistence | FastAPI and SQLite for local backend and persistence. Follows the accepted reconciliation with ADR-0005. | Verified API behavior, durable run records and agreement with source observations and run status. |
| 07 — Testing, Security and CI | pytest, backend coverage of at least 80%, security validation and GitHub Actions. Requires a backend coverage scope before measurement. | Passing tests, statement coverage report for backend code, reviewed security findings and reproducible CI checks using documented Makefile targets. |
| 08 — Integrated MVP and Technical Article | Integrate and validate the full MVP locally. Draft and publish the technical article only after human acceptance of Sprint 08. Publication requires separate authorization. | Three consecutive passing suites, complete availability evidence, local resource and isolation evidence, and reproduction from a clean checkout. The article uses reviewed, sanitized evidence after acceptance. |
| 09+ — Future Enhancements | Candidate extensions, including IPv6 evolution, subject to future approval. | Define requirements, ADR updates and acceptance criteria before implementation. |

```mermaid
flowchart TD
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
| NFR-04 | Release policy, no ADR required | 00, 08 | [MIT LICENSE](LICENSE) and compatibility review for distributed artifacts before public release. |
| FR-06 | 0003, 0004 | 03, 05 | Data-plane probe metrics, dashboard correlation and verified alert delivery. |
| FR-07 | 0005 | 06 | API and persistent SQLite records agree with run files, including after restart. |
| FR-08 | 0006 | 04 | Authorized tc/netem profile, target, observations and rollback evidence. |
| NFR-05 | CI and quality policy | 07 | Passing pytest and GitHub Actions checks and at least 80% backend statement coverage. |
| NFR-06 | 0001, 0005 | 01, 07, 08 | Versioned prerequisites and clean-checkout reproduction through Makefile targets. |
| NFR-07 | Release and evidence policy | After 08 acceptance | Reviewed article with sanitized, verified evidence and separate publication authorization. |

## Original scope reconciliation

| Original scope | Trace | Reconciliation or remaining gate |
| --- | --- | --- |
| Prometheus, Blackbox Exporter, Grafana, Alertmanager | FR-03, FR-05, NFR-03. ADR-0003 and ADR-0004. Sprints 03 and 05. | FR-06 restores the named stack. ADR-0004 preserves the experimental source records and ADR-0003 preserves probe isolation. |
| FastAPI and SQLite | FR-03, NFR-03. ADR-0005. Sprint 06. | FR-07 and the ADR-0005 reconciliation retain the runner and run files with a local FastAPI and SQLite access layer. |
| tc/netem | FR-04, NFR-02. ADR-0006. Sprint 04. | FR-08 preserves the required link-down scenario and separates impairment evidence. Approve each additional profile and its rollback separately. |
| pytest, backend coverage of at least 80%, GitHub Actions | NFR-01, NFR-03. Sprints 07 and 08. | NFR-05 defines the tooling and coverage threshold. Hosted verification remains distinct from the local MVP runtime. |
| Makefile and reproduction from a clean checkout | NFR-03. Sprints 01, 07 and 08. | NFR-06 defines Makefile and clean-checkout acceptance evidence. |
| Technical article | NFR-03 and NFR-04. After Sprint 08 acceptance. | NFR-07 requires preparation after Sprint 08 acceptance. Publication requires separate authorization. |

## Sprint 01 prerequisites

Sprint 01 is complete (100%). Task 01.07 cleared G05 and formal acceptance of Task 01.08 cleared G06. Three consecutive six-node lifecycle runs passed with routing protocols and forwarding disabled. The [Task 01.08 audit](PROJECT_STATE.md#task-0108) is accepted. G07 remains blocked pending separate authorization for Sprint 02. [Local Mermaid visual verification](PROJECT_STATE.md#mermaid-visual-validation) passed. Sprint 02 retains routed paths, adjacency evidence, the full data-plane bypass test and the [consolidated E1 recovery follow-up](PROJECT_STATE.md#sprint-02-e1-recovery-follow-up). See [current state](PROJECT_STATE.md#task-0107).

Require formal Sprint 00 closure and separate Sprint 01 authorization. Verify Containerlab availability, authorized Docker access and capacity on the target host. Refresh the CIDR comparison and review image provenance and versions, lab-only privileges, isolation and rollback before deployment. Record any missing prerequisite as a deployment blocker. Do not infer operational readiness from documentary acceptance.

## Early static CI

Task 01.08 brings the shared static checks and GitHub Actions workflow forward from Sprint 07. Local `make ci` covers syntax, workflow policy, topology and documentation. The first hosted run is a post-publication validation after authorized push. Sprint 07 retains the full CI scope, including pytest, backend statement coverage of at least 80%, security validation and CI evidence for the backend. See [local prerequisites and scope](lab/README.md#static-ci).

## Availability evidence completeness

Apply the accepted [window and budget rules](docs/04-SLO-SLI.md#evaluation-windows-and-error-budget). For each report, record the trailing 24-hour bounds, declared normal-service intervals, probe cadence and ordered pairs. Derive the expected slot inventory from the schedule and run timeline independently of received results. Record lab downtime and authorized exclusions with start, end, reason and authorization. Preserve experimental probe records separately, including results during exclusions.

Reconcile each eligible slot against one unambiguous success or failure for the corresponding pair. Report expected, successful, failed, missing and ambiguous counts, eligible coverage and excluded intervals per pair. Complete evidence requires expected = successful + failed, with zero missing or ambiguous slots and a nonzero denominator. An empty or incomplete window is unevaluable. Do not fill absent observations or shrink the denominator to obtain a verdict. Apply the unrounded availability ratio and whole-slot error budget only to complete windows. Keep the separate 60-second zero-loss baseline and report limited coverage when the lab ran for only part of the trailing window.

## Risks and pending evidence

| Item | Affected gate | Required follow-up |
| --- | --- | --- |
| Containerlab native destroy leaves external-node artifacts | Sprint 01 | Apply protected D07 teardown. Verify cleanup before Compose down and compare final inventories. |
| Changing host routes or Docker networks | Sprints 01 and 02 and every experiment | Recheck CIDRs and effective isolation before each deployment. Task 01.05 external-exposure evidence is limited to local configuration, firewall rules and route lookups. |
| Routed isolation and integrated MVP resources remain unverified | Sprints 02 and 08 | Preserve the six-node resource baseline. Verify routed isolation, convergence and recovery, then measure the integrated stack. |
| FRR conditional risks and shared kernel | G03 and each deployment | Check validity, daemon configuration, digest pins and runtime controls. Track security, upstream alternatives and revocation conditions in [ADR-0007](docs/adr/0007-frr-image-strategy.md). |
| Incomplete or sparse observation windows | Sprints 03, 05 and 08 | Audit scheduled slots, coverage gaps and exclusions before issuing SLO verdicts. |
| Ansible CLI unverified at preflight | Any future Ansible use | Verify the CLI if later work depends on it. |
| Distribution review pending | Public release | The MIT license and approved copyright notice are present. Review distribution terms before release. |
