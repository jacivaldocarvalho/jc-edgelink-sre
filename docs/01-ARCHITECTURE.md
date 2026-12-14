# JC EdgeLink SRE architecture

Status: Accepted. The [PRD](00-PRD.md) defines MVP acceptance. The [roadmap](../ROADMAP.md#sprints-and-gates) defines approval gates.

## Components and interfaces

| Component | Owner | Interface and responsibility |
| --- | --- | --- |
| Ubuntu host, Docker Compose and Containerlab | Architect, with DevSecOps review | Compose owns the six planned containers and internal management bridge. Containerlab attaches the data links to the Compose containers via `ext-container`. |
| Three FRRouting routers | Network Engineer | OSPFv2 on ring interfaces. IPv4 forwarding between the three Edge access networks. Local router inspection supplies adjacency and route snapshots. |
| Three Edges | Backend Engineer | Lightweight IPv4 endpoints. Each originates and answers probes on its data interface and emits timestamped outcomes. |
| Local run controller and evidence files | SRE owns the procedure. Backend Engineer owns the probe records. | Host-local execution requests and returns output through the container runtime. The controller aligns events and persists run evidence on the host. |
| Review | QA and DevSecOps | QA independently checks the PRD evidence. DevSecOps checks isolation, privileges, provenance and release readiness. |

```mermaid
flowchart LR
    operator["Local operator"] --> compose["Docker Compose"]
    compose -->|Own containers and management bridge| runtime["Docker Engine"]
    operator --> containerlab["Containerlab ext-container"]
    containerlab -->|Attach data links| edges
    containerlab -->|Attach data links| routers
    operator --> controller["Host-local run controller"]
    controller -->|Execute and collect| runtime
    runtime -->|Manage| edges["Three Edges"]
    runtime -->|Manage| routers["Three FRRouting routers"]
    controller -->|Write| evidence["Host-local run evidence"]
```

The approved [image and lifecycle decision](adr/0007-frr-image-strategy.md) was validated with one FRRouting router, one Alpine Edge and one data link. The protected teardown keeps Compose resources available until link and host-artifact cleanup pass. Full six-node deployment, routing and resource measurements remain separate acceptance criteria.

## Original stack integration

The [PRD supplement](00-PRD.md#original-scope-supplement) was accepted at Sprint 00 closure. The host-local evidence flow above remains the experiment record. The logical flow below shows the planned telemetry and backend around that record. It does not place a probe on the management plane.

```mermaid
flowchart LR
    dataplane["Edge data-plane probe path"] --> blackbox["Blackbox Exporter observations"]
    blackbox --> prometheus["Prometheus"]
    prometheus --> grafana["Grafana dashboards"]
    prometheus --> alerts["Alertmanager"]
    blackbox --> records["Local run evidence"]
    records --> sqlite["Local SQLite"]
    sqlite --> api["Local FastAPI"]
```

SRE owns observability and alert criteria. Backend Engineering owns FastAPI and SQLite and verifies concordance with run evidence. Network Engineering verifies probe paths. DevSecOps and QA review effective isolation, provenance and reproducibility. The baseline resource figures below apply to the core lab and require measurement with the full stack before integrated acceptance.

## Flows and boundaries

1. The operator checks addressing and resources, starts the approved topology, and verifies isolation and the healthy baseline.
2. Each Edge sends IPv4 probes to the other two Edge data addresses through its attached router. The [topology](02-NETWORK-TOPOLOGY.md) defines both healthy and alternate paths.
3. The operator records a baseline, injects a single approved link fault, collects route and adjacency snapshots during the fault, restores the link and verifies the final baseline.
4. A host-local run directory contains a manifest, timestamped probe records, fault events, routing snapshots and a summary. The manifest records component versions, topology revision, timing and target. Run status records completion, failure or abort. Share only reviewed, sanitized evidence.

Use the host-local container runtime for control and collection. Keep its socket on the host. Containers have no published service ports, no route between management and data planes, and no requirement for GPU or paid cloud. Verify isolation before fault trials.

## Preliminary resource budget

| Item | RAM planning envelope |
| --- | ---: |
| Three FRRouting routers, up to 512 MiB each | 1.5 GiB |
| Three Edges, up to 256 MiB each | 0.75 GiB |
| Host-side lab control, collection and runtime overhead | 0.75 GiB |
| Total incremental lab budget | 3 GiB |

Plan for up to two logical CPUs of sustained aggregate lab demand, at least 4 GiB of available host RAM before a run, and 5 GiB of free disk for images, working space and evidence. Keep evidence under 100 MiB per run. These are planning estimates.

### Resource measurement

With Docker running and lab nodes stopped, collect a 60-second host baseline immediately before lab deployment. Sample once per second from baseline through deployment, steady state, all fault and restoration phases, and teardown. Timestamp each sample and mark phase boundaries. Keep collection and units consistent across phases.

| Resource | Raw metric | Incremental calculation |
| --- | --- | --- |
| RAM | Host total minus available memory in MiB | Subtract the median baseline value from each run sample. Report the peak increase and minimum available RAM. |
| CPU | Aggregate host CPU time executing work (user, nice, system, IRQ and soft IRQ), in CPU seconds, without counting guest time twice | Divide the change in CPU seconds by elapsed wall seconds for each interval to obtain logical CPU equivalents. Subtract the median baseline rate. Report the peak interval and highest 60-second rolling mean during the run. |
| Disk | Used bytes on each distinct filesystem holding Docker data or run evidence, plus allocated bytes in the evidence directory | Subtract each filesystem's median baseline from the same filesystem's run samples. Report peak summed growth across distinct filesystems, minimum free space on each filesystem, and peak evidence directory size separately. |

Keep signed differences and report host activity that may affect attribution. Compare peak RAM and disk growth, sustained CPU and evidence size with the planning envelope. Record skipped samples and any out-of-memory termination.

## Decision records

| Record | Scope | PRD trace |
| --- | --- | --- |
| [ADR-0001](adr/0001-local-first.md) | Local container lab | FR-01, NFR-01 |
| [ADR-0002](adr/0002-routing.md) | Topology and routing | FR-01, FR-02, FR-04 |
| [ADR-0003](adr/0003-plane-isolation.md) | Management and data isolation | FR-02, NFR-02 |
| [ADR-0004](adr/0004-observability.md) | Evidence, observability and alerting | FR-03, FR-05, FR-06, NFR-03 |
| [ADR-0005](adr/0005-backend-persistence.md) | Host execution, files and local backend | FR-03, FR-05, FR-07, NFR-01, NFR-03 |
| [ADR-0006](adr/0006-experiment-safety.md) | Fault scope and recovery | FR-04, FR-05, FR-08, NFR-02 |
| [ADR-0007](adr/0007-frr-image-strategy.md) | Image provenance, Compose integration and protected teardown. Accepted at Task 01.03 closure. | FR-01, FR-02, NFR-01, NFR-02 |
