# ADR-0007 FRRouting image strategy

**Status:** Accepted

## Context

The approved [routing strategy](0002-routing.md) uses FRRouting and OSPFv2. The audited upstream FRRouting 10.6.2 image carries vulnerable libraries on Alpine 3.22. The reviewed official alternatives did not demonstrate equivalent coverage of the relevant fixes.

## Decision

The Project Owner approved Alpine 3.25.0 for Edges and the local FRRouting 10.6.2 derivative for routers, both pinned for Linux amd64. The derivative preserves the upstream FRR binaries and Alpine 3.22 branch and applies only the 15 signed APKs acquired during Stage A. The [image record](../../lab/images/frr/README.md#approved-image-identities) records exact digests, SBOMs, provenance and build limits.

## Alternatives

Use an official supported image when its immutable digest and evidence close the blockers. Waiting for that release avoids maintaining a derivative. Broad upgrades, a branch migration and a FRR source rebuild would increase the compatibility surface beyond this evaluation.

## Consequences and acceptance

The derivative met the fixed package versions for 54 previously applicable dependency findings. Static ABI and isolated startup evidence bound compatibility to the audited images. Full-lab routing, isolation and resource use require separately authorized validation. The residual FRR code advisories are covered by the [conditional decision below](#residual-cve-decision).

The derivative does not change the project's MIT license or the upstream components' licenses. Keep upstream notices, source references and package provenance, and review distribution obligations before any publication.

## RA-001 conditional security risk acceptance

| Field | Decision |
| --- | --- |
| Status | Accepted — Conditional |
| Approved by | Project Owner |
| Approval date | 2026-12-13 |
| Expiration | 2027-03-13, 90 calendar days from approval. Renewal requires explicit Project Owner approval. |
| Risk owner | Project Owner |
| Technical owner | DevSecOps |
| Scope | CAP_SYS_ADMIN on R1, R2 and R3 only, in the isolated local lab. |
| Operational authorization | Separate human authorization is required for each operational scope. Task 01.03 trials were bounded to their approved scopes. |

FRRouting 10.6.2 requests CAP_SYS_ADMIN in the permitted set when zebra, mgmtd and ospfd initialize. The isolated test and source review established the startup requirement for the tested image. An operationally validated upstream alternative without this requirement remains unavailable. The exception excludes privileged containers, production use, unrestricted host access and inheritance by other components. CAP_SYS_ADMIN increases the impact of a container compromise. Compensating controls reduce exposure while shared-kernel risk remains.

### Compensating controls

These are the original approved RA-001 controls. DevSecOps owns the verification record. QA independently reviews the effective runtime evidence before the operational decision. CCV-C records the validated scope and outstanding full-lab evidence.

| ID | Approved control |
| --- | --- |
| CC01 | Prohibit containers from running in privileged mode. |
| CC02 | Drop all default capabilities and explicitly add only the authorized capabilities. |
| CC03 | Restrict CAP_SYS_ADMIN to the FRRouting routers. |
| CC04 | Preserve and verify the effective seccomp and AppArmor profiles. |
| CC05 | Prohibit sharing the host PID, IPC and network namespaces. |
| CC06 | Prohibit access to the Docker socket and sensitive host devices. |
| CC07 | Preserve separation of the management and data planes. |
| CC08 | Prevent unauthorized external exposure. |
| CC09 | Prohibit publishing router ports on the host. |
| CC10 | Restrict interfaces, addresses and routes to the approved scope. |
| CC11 | Prohibit mounts of sensitive host directories. |
| CC12 | Allow only necessary mounts, preferably read-only. |
| CC13 | Monitor the kernel and Docker for security issues. |
| CC14 | Evaluate no-new-privileges and a read-only filesystem, subject to operational compatibility. |
| CC15 | Pin the derived image by a verifiable cryptographic identity. |
| CC16 | Maintain the SBOM, hashes, versions and vulnerability audit. |
| CC17 | Ensure bgpd and ospf6d are disabled and absent from the process list. |
| CC18 | Formally record the exception in ADR 0007. |
| CC19 | Verify effective controls at every deployment. |
| CC20 | Periodically review the need for the exception and the availability of upstream alternatives. |

### Review responsibilities

DevSecOps reviews security weekly, records findings and dispositions, and monitors upstream releases and advisories. The Architect reviews the exception monthly, including least-privilege alternatives. At each sprint close, the Project Owner reviews the exception with DevSecOps and the Architect.

### CC02 and approved integration

The native Docker path in Containerlab v0.83.0 passes privileged mode and added capabilities to Docker 29.10.1, but does not expose a way to drop all default capabilities in the examined node configuration. Setting privileged mode to false and adding capabilities does not prove CC02. Keep the native integration blocked until the effective capability sets can be verified against CC02.

The Project Owner approved Docker Compose plus Containerlab `ext-container` for the local lab. Compose owns the containers and internal management bridge and applies `cap_drop: [ALL]`, explicit allowlists and runtime confinement. Containerlab attaches the data links. The one-router, one-Edge trial verified CC02 before and after attachment and Alpine recreation. The full six-node topology remains pending. See [ADR-0001](0001-local-first.md) and [ADR-0003](0003-plane-isolation.md).

#### Protected teardown D07

Containerlab v0.83.0 native destroy left a veth pair and SSH drop-in when both endpoints were external. The approved assisted procedure holds one lifecycle lock across deployment, recreation, human handoffs and teardown. It verifies both namespace identities and reciprocal peer NSIDs, checks file ownership and hash, and removes only identified residues. Require the complementary cleanup postconditions before Compose down. The pre-down gate allows exactly the two verified Docker sandbox mounts in the minimum trial. Final verification requires those mounts to be gone. Remove a temporary image import only after proving ownership and no consumers.

D07 demonstrated deterministic interruption and recovery, idempotency, rejection of divergent identities including the D11 NSID simulation, and preservation of Compose resources up to the guarded teardown. Docker and Git inventories matched the baselines. The independent host comparison excluded only the transient bridge `gc_timer` field. [Task 01.03](../../PROJECT_STATE.md#task-0103) records the evidence fingerprint. Integrating the protected flow into the permanent lab lifecycle remains later work.

See the [Containerlab Docker runtime](https://github.com/srl-labs/containerlab/blob/v0.83.0/runtime/docker/docker.go#L967-L1001), [Docker Compose capability settings](https://docs.docker.com/reference/compose-file/container-spec/#cap_drop), and [Containerlab external containers](https://github.com/srl-labs/containerlab/blob/v0.83.0/docs/manual/kinds/ext-container.md#L12-L43).

### Revocation and exit

Stop use of the exception and notify the Project Owner if any revocation condition is met. DevSecOps documents the finding and reassesses controls with the relevant technical owner. Only the Project Owner can explicitly renew or approve a revised exception.

| ID | Suspension or revocation trigger |
| --- | --- |
| RV01 | The validity period expires without explicit renewal, or the Project Owner withdraws acceptance. |
| RV02 | CAP_SYS_ADMIN is granted outside R1–R3 or the approved capability allowlist is exceeded. |
| RV03 | A router runs in privileged mode or seccomp or AppArmor confinement fails. |
| RV04 | A sensitive host mount, Docker socket access or unrestricted host access is detected. |
| RV05 | Management and data plane isolation fails. |
| RV06 | Unauthorized inbound exposure or outbound access is detected. |
| RV07 | Image identity or installed software fails verification, including an unauthorized configuration or image change. |
| RV08 | bgpd or ospf6d is enabled or starts. |
| RV09 | A relevant vulnerability lacks acceptable mitigation, or required review or runtime verification fails. |
| RV10 | Use expands beyond the isolated local lab, including production use. |

A viable upstream least-privilege replacement triggers a controlled migration assessment. The Architect documents compatibility with Containerlab and OSPFv2. DevSecOps verifies provenance, advisories and capabilities. The Network Engineer validates routing and plane isolation in an authorized test, SRE verifies operational checks and rollback, and QA reviews the evidence. After human approval of the replacement, adopt its verified digest and retire RA-001.

### Consolidated control validation

CCV-C is approved for its documented scope: **12 PASS, 5 WARN, 3 PENDING, 0 FAIL**.

| Result | Controls | Scope and remaining evidence |
| --- | --- | --- |
| PASS | CC01–CC06, CC09, CC11, CC12, CC15, CC17, CC18 | Isolated and minimum integration evidence covers runtime privilege, confinement, image identity and disabled daemons. CC18 covers documentary acceptance. |
| WARN | CC07, CC08, CC10, CC14, CC16 | Full topology, exposure, interfaces and routes require Tasks 01.04–01.05 and Sprint 02 as applicable. SBOM and vulnerability review continue with each image revision and security review. |
| PENDING | CC13, CC19, CC20 | Host security monitoring, deployment-specific effective controls and periodic upstream review require recurring records. |

CC14 requires `no-new-privileges` on both node types. Alpine ran with a read-only root filesystem. The FRR read-only trial failed when `watchfrr` could not create its PID lock file. The writable FRR root is a compatibility exception. Necessary mounts remain subject to CC11 and CC12.

### Residual CVE decision

The Project Owner approved CVE-2026-140044 as **not applicable** to the two audited image digests. BusyBox is present, and the vulnerable `busybox-extras-openrc` subpackage is absent. Reassess if an image or service startup path changes. [BusyBox advisory](https://github.com/advisories/GHSA-999v-qrmc-ph6p)

The Project Owner conditionally accepted [CVE-2026-120221](https://cna.netdef.org/frrouting/cve/CVE-2026-120221/), [CVE-2026-120033](https://cna.netdef.org/frrouting/cve/CVE-2026-120033/) and [CVE-2026-119776](https://cna.netdef.org/frrouting/cve/CVE-2026-119776/) for the pinned FRR derivative in the isolated local lab. The `bgpd` and `ospf6d` executables are present. Both daemons were disabled and absent from the observed process lists. Before every deployment verify `bgpd=no`, `ospf6d=no`, their absence from running processes, digest identity, isolation, confinement and the applicable RA-001 controls.

Acceptance ends at the earliest of 90 calendar days after formal approval, **2027-03-13**, or adoption of a corrected and validated image. Renewal requires an explicit decision. The Project Owner owns the risk. DevSecOps records evidence and reviews security weekly. QA reviews controls and the Architect assesses a corrected replacement. Suspend use if BGP or OSPFv3 is enabled, image or relevant configuration changes, isolation or confinement fails, a new finding invalidates the assessment, or acceptance expires.

### Gate and task state

The Project Owner accepted ADR-0007 at Task 01.03 closure and cleared G03. Task 01.04 requires separate operational authorization. See [project state](../../PROJECT_STATE.md#task-0103).
