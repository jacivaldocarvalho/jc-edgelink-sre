# Six-node lab topology

Task 01.04 defines the lab inputs. The earlier one-router, one-Edge trial established the minimum integration pattern. The assisted six-node topology validation and G04 decision are recorded in [Task 01.04](../PROJECT_STATE.md#task-0104). [Task 01.05](../PROJECT_STATE.md#task-0105) records isolation validation with routing disabled, the external-client testing limit and the E1 recovery caveat.

## Ownership and dependencies

- [Compose](compose.yaml) owns R1–R3, E1–E3 and their internal IPv4 management bridge. It fixes the management interface name at `eth0`, assigns the addresses from the [approved topology](../docs/02-NETWORK-TOPOLOGY.md#ipv4-layout) and disables management masquerading.
- [Containerlab](topology.clab.yml) attaches three ring veth pairs and three Edge access pairs to the existing Compose containers. Its namespace settings and `skip-when-unused` omit its own management network. It leaves the Compose bridge and containers under Compose ownership.
- The Network Engineer owns the interface plan and FRR baseline. DevSecOps verifies image identity and effective controls. SRE owns the guarded lifecycle and recovery. QA reviews evidence. The Project Owner authorizes operational scope and any privileged intervention.

Use the audited local Docker Engine 29.10.1, Compose v5.8.0 and Containerlab v0.83.0 on Linux amd64. Both images must already be available locally. The [image record](images/frr/README.md#approved-image-identities) gives the immutable manifest, config and archive identities. Before creating containers, verify that the FRR local alias `jc-edgelink-frr:approved-17f17419eec9` resolves to OCI manifest `sha256:17f17419eec91833e640fcec9cf2d41cc8b230d8de8ffd013b9dc7291fe64c25`. Verify the pinned Alpine manifest and both effective Docker image IDs. Abort on a missing image, a missing or different descriptor, an unexpected architecture or an ambiguous image ID. Compose is configured for local use with `pull_policy: never`.

## Addressing and initial routing

The link endpoint and IPv4 lists in the Containerlab file are parallel and follow the approved topology. For `ext-container` on v0.83.0 the IPv4 fields are address-plan metadata. Containerlab's generic veth setup brings the link up, and the approved host-side namespace operation applies each address after attachment. See the [endpoint format](https://github.com/srl-labs/containerlab/blob/v0.83.0/docs/manual/topo-def-file.md#ip-addresses), [veth setup](https://github.com/srl-labs/containerlab/blob/v0.83.0/links/link.go#L536-L586) and [external node ownership](https://github.com/srl-labs/containerlab/blob/v0.83.0/nodes/ext_container/ext_container.go#L39-L66).

During separately authorized operation, apply each of the twelve listed IPv4 addresses to its data interface only. Use the Project Owner's protected host-side process under the lifecycle lock. First verify the Compose container ID, image, PID, pinned namespace, ownership of the reciprocal veth and absence of conflicting addresses. The host action is `nsenter --net=<verified-namespace-handle> -- ip -4 address add <listed-prefix> dev <listed-interface>`. If that exact address already exists on the verified interface, retain it. Stop on any unexpected address, link, namespace or route. Keep `eth0` under Compose control and record the effective interfaces, addresses and routes on both planes.

The FRR configs reserve the three approved router IDs and disable OSPFv2, BGP, OSPFv3 and other optional routing daemons. IPv4 and IPv6 forwarding are disabled in the node namespaces for this baseline. Keep data-plane transit, remote Edge routes, protocol activation and bypass validation in the authorized routing work. The management bridge is the only Docker network. No management default route or published port is part of this design.

## Controls and teardown

| Controls | Declarative settings and operational checks |
| --- | --- |
| CC01–CC06 | Explicit drop-all, role-specific allowlists, unprivileged containers, `no-new-privileges`, `docker-default` AppArmor and Docker's built-in seccomp. No host namespace sharing, Docker socket or device grants. Verify effective profiles, namespaces and capabilities by PID before and after attachment. |
| CC07–CC10 | Internal management bridge with no masquerading or published ports, separate data interfaces and forwarding disabled. Verify the actual routes, interfaces, external exposure and bridge ownership. |
| CC11–CC12, CC14 | The routers receive only the three needed read-only FRR config inputs. Their root filesystem remains writable under CC14. Edges have read-only roots and no mount inputs. |
| CC13, CC15–CC16 | Verify local descriptors and immutable evidence before creation. Maintain SBOM, version, security review and host monitoring records. |
| CC17–CC20 | Confirm `bgpd` and `ospf6d` remain disabled and absent at runtime. Apply [RA-001 and the residual CVE conditions](../docs/adr/0007-frr-image-strategy.md), keep deployment evidence and conduct periodic upstream reviews. |

Before any lab operation, check RA-001 validity, conditional CVE scope, available resources, CIDR overlap and ownership of the expected names. Use one lifecycle lock from preflight through creation, attachment, recreation, teardown and verification. Record the starting inventory and a protected identity manifest. Use the approved [D07 sequence](../docs/adr/0007-frr-image-strategy.md#protected-teardown-d07): Containerlab teardown, identity-verified complementary removal of link/SSH residues, postcondition verification, then Compose down. Release only lab-owned temporary resources and compare inventories. The assisted run validated a temporary six-node adaptation of D07. Permanent lifecycle automation remains separate work. Stop on any identity mismatch, lost lock or unexpected residue.

## Static review

`docker compose -f lab/compose.yaml config --quiet` renders and validates the Compose configuration without starting the lab. Validate the Containerlab YAML and compare every endpoint and IPv4 address with the approved topology. Review config paths, disabled daemons, role permissions and image pins before re-audit. The assisted run verified deployment, read-only config loading, effective namespace controls and teardown. Recheck those controls on each authorized deployment.

## Lifecycle commands

| Command | Behavior |
| --- | --- |
| `make help` | Lists the supported targets. |
| `make preflight` | Runs an unprivileged, read-only review of the host, local images, Compose config, address pools and maximum risk expiry. Set `FRR_ARCHIVE` to the already acquired OCI archive if the approved derivative is absent from Docker. |
| `make lab-up` | The Project Owner authenticates, then the protected supervisor captures baselines, prepares the pinned local images, creates and starts Compose, checks effective controls, attaches the six pairs and assigns the twelve data IPv4 addresses. A second request on a healthy active lab reports and verifies its state. |
| `make lab-status` | The authenticated owner inspects the current phase, container IDs where available, link/carrier state, IPv4 and effective runtime controls. |
| `make lab-test` | Checks all direct links and the no-OSPF boundary. It cuts and restores only E1's data interface under the lifecycle lock, checks both directions and host management reachability, and records bounded recovery rechecks. |
| `make lab-down` | Rechecks ownership and uses the D07 gate before Compose down. It reconciles the temporary image alias/import and the host and Docker inventories, then retains private evidence. Repeating it after successful teardown checks that the lab is down. |

### Protected prerequisites and authorization

[Task 01.06](../PROJECT_STATE.md#task-0106) records the accepted assisted validation of all six targets and the supervisor correction. [Task 01.07](../PROJECT_STATE.md#task-0107) records the three-cycle resource validation and G05 clearance. Future operational runs require separate approval. The protected verifier reuses the D07 namespace and residue checks and the six-node topology and isolation procedures from Tasks 01.04–01.05. They use the validated Linux amd64 Ubuntu 24.04 host, GNU Make, Python with `os.setns`, Docker Engine 29.10.1, Compose v5.8.0 and the approved Containerlab v0.83.0 binary. The protected actions also use iproute2, iputils ping, util-linux `setpriv` and the host firewall inspection utilities already used during Task 01.05. No target downloads images or packages or builds an image. An unprivileged preflight may defer Docker storage free-space inspection when the Docker data directory is protected.

After authorization, the Project Owner provisions `/usr/local/lib/jc-edgelink-sre` as `root:root` mode `0700` under protected ancestors. Copy `compose.yaml`, `topology.clab.yml`, `configs/frr/` and the files in `lab/lifecycle/` into that directory, with the lifecycle files at its root. Use reviewed root-owned copies, never symlinks or automatic synchronization from the checkout. Stage the approved executable as `containerlab` and the local verified OCI archive as `frr.oci.tar` mode `0600` if needed. The archive and configs are outside Git at runtime.

Provide a reviewed `SHA256SUMS` with exactly the following relative inputs. Verify these hashes independently against the approved snapshot before copying. The protected supervisor checks them on every request.

```text
compose.yaml
topology.clab.yml
plan.json
containerlab
configs/frr/daemons
configs/frr/vtysh.conf
configs/frr/r1.conf
configs/frr/r2.conf
configs/frr/r3.conf
d07.py
support.py
topology.py
isolation.py
preflight.py
lifecycle.py
```

Reuse `/usr/local/jc-edgelink-d07-locks/jc-edgelink-sre.lock`, a protected regular file owned by root with mode `0600`. Preserve its inode. If provisioning on a new authorized host, create it once without overwriting another file.

The Project Owner records the separately approved operational scope in root-owned `authorization.json`. Record the authorized operator's numeric `operator_uid`, `approved_on` and `expires_on` as ISO dates, `scope` as `jc-edgelink-sre lifecycle without dynamic routing`, and `risk_reviewed` as `true` after checking current RA-001, CC14 and residual CVE conditions. The supervisor treats expiration as an exclusive date. Set it no later than the earliest applicable approval or risk expiry, with an upper bound of 2027-03-13. This record is local and outside Git. Schedule teardown before expiry. Expiration blocks new startup and tests and leaves the authorized teardown path available. The Makefile invokes only the protected entry point with interactive sudo authentication and never runs checkout code as root.

### Teardown and recovery

The supervisor uses a root-only local Unix socket and holds the canonical lock from startup through teardown, including idle intervals between Make targets. It accepts only the named lifecycle actions and serializes requests. Keep independent Docker or networking writers out of the lab. The lock is advisory. If the supervisor is lost, a new supervisor allows inspection and teardown only for an existing state. Direct workers are guarded against supervisor loss. Docker requests already submitted can outlive their client, so wait for them to settle and reconcile the recorded identities before retrying. No lock takeover or forced replacement is used.

On failure, keep the protected active state and read `make lab-status`. Use `make lab-down` for the authorized rollback. A pre-attachment rollback checks Compose ownership and absence of data links. After attachment, the protected manifest verifies each veth pair, reciprocal namespace identity and SSH ownership/hash. The guard rejects unverified or half-attached pairs. If a cut was interrupted, restoration must match its saved intent before teardown. The supervisor checks absence of link and SSH residues and the exact lab sandbox set before Compose down. It verifies inventory equivalence before archiving the active state under the private `history/` directory. Preserve evidence and seek operator review if an identity, external inventory or firewall condition differs. Do not prune or issue a separate Compose down to bypass the gate.

The isolation test targets only lab addresses. It evaluates the Task 01.05 Docker iptables layout and stops for review if that layout differs. External-client behavior, routed bypass, OSPF, BGP, OSPFv3 and resource acceptance for the integrated MVP remain outside the scope of the six-node validation. Recovery probing allows a bounded recheck and reports misses. The five initial E1 recovery misses are tracked in one [Sprint 02 follow-up](../PROJECT_STATE.md#sprint-02-e1-recovery-follow-up).

## Static CI

Run `make ci` from the checkout with GNU Make, Git, Python 3 and PyYAML already available. Set `PYTHON` to another interpreter with PyYAML if needed. The checks parse Python, YAML and JSON, dry-run the existing Makefile targets, reconcile the Compose and Containerlab inputs with the lifecycle plan, and check Markdown fences and inline local references. They require no Docker daemon, Containerlab execution or elevated privileges.

The GitHub Actions workflow runs the same target on Ubuntu 24.04 with the Python interpreter from the runner's preinstalled yamllint environment. It uses read-only contents permission and disables checkout credential persistence. The checkout action is pinned to the [verified v7.0.1 commit](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1). Hosted CI execution is a post-publication validation after authorized push. The separate local Mermaid visual review is recorded in [Task 01.08](../PROJECT_STATE.md#mermaid-visual-validation). Sprint 07 retains the full backend test and coverage criteria.
