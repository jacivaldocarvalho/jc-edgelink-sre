# Six-node lab topology

Task 01.04 defines the lab inputs. The earlier one-router, one-Edge trial established the minimum integration pattern. The assisted six-node topology validation and G04 decision are recorded in [Task 01.04](../PROJECT_STATE.md#task-0104). [Task 01.05](../PROJECT_STATE.md#task-0105) records isolation validation with routing disabled, the external-client testing limit and the E1 recovery caveat. G05 remains blocked.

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
