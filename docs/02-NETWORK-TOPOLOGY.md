# JC EdgeLink SRE network topology

Status: Accepted. See [architecture](01-ARCHITECTURE.md), [routing decision](adr/0002-routing.md) and [isolation decision](adr/0003-plane-isolation.md).

## IPv4 layout

The ring is R1–R2–R3–R1. E1 attaches only to R1, E2 to R2, and E3 to R3. Every data link is a separate point-to-point connection at the container interface level.

```mermaid
flowchart TB
    R1 ---|eth1 to eth1| R2
    R2 ---|eth2 to eth1| R3
    R3 ---|eth2 to eth2| R1
    R1 ---|eth3 to eth1| E1
    R2 ---|eth3 to eth1| E2
    R3 ---|eth3 to eth1| E3
```

| Link | Subnet | First endpoint | Second endpoint |
| --- | --- | --- | --- |
| R1–R2 | 10.203.44.0/30 | R1:eth1 10.203.44.1 | R2:eth1 10.203.44.2 |
| R2–R3 | 10.203.44.4/30 | R2:eth2 10.203.44.5 | R3:eth1 10.203.44.6 |
| R3–R1 | 10.203.44.8/30 | R3:eth2 10.203.44.9 | R1:eth2 10.203.44.10 |
| R1–E1 | 10.203.44.16/30 | R1:eth3 10.203.44.17 | E1:eth1 10.203.44.18 |
| R2–E2 | 10.203.44.20/30 | R2:eth3 10.203.44.21 | E2:eth1 10.203.44.22 |
| R3–E3 | 10.203.44.24/30 | R3:eth3 10.203.44.25 | E3:eth1 10.203.44.26 |

Reserve 10.203.44.0/24 for data. Use stable OSPF router IDs 10.203.44.33, 10.203.44.34 and 10.203.44.35 for R1–R3 respectively. These are protocol identifiers. Each node uses eth0 for management on a separate local-only Docker bridge on 10.203.45.0/28. Reserve .1 for the bridge gateway, .2–.4 for R1–R3 and .5–.7 for E1–E3.

## Routing and probes

Use OSPFv2 area 0, point-to-point network type and cost 10 on all ring interfaces. Advertise the three Edge subnets as passive interfaces. Keep management interfaces outside OSPF and exclude default and management routes from redistribution.

Each Edge installs two specific routes to the remote Edge subnets via its own data-side router. Source every probe from the local Edge data address and target the remote Edge data address. Use a data-interface constraint where available and verify forward and reverse route lookups in the Edge namespaces. Keep the management default gateway out of the probe path. Check observable data-interface traffic or counters and verify that test traffic appears on the expected surviving ring links during a fault. For example, E1 to E2 uses R1–R2 when healthy and R1–R3–R2 when R1–R2 fails.

### Negative bypass test

In a separately authorized isolation check before the single-link trials, verify the healthy probe baseline and host-to-Edge reachability on the management bridge. Disable only the E1 end of its data access link (E1:eth1), leaving E1:eth0 and peer management interfaces up. Keep the regular probe scheduler running and record the next five scheduled probes in each direction between E1 and E2/E3. All must report failure, while host-originated reachability checks to each Edge management address must succeed throughout the observation window. A successful data probe or failed management check fails the isolation test. Restore E1:eth1 and verify a healthy baseline before proceeding. See [ADR-0003](adr/0003-plane-isolation.md#negative-isolation-evidence).

## OSPF timing and acceptance

Set matching hello/dead intervals of 2/8 seconds at both ends of each ring link and retain FRRouting SPF scheduling defaults for the first baseline. This gives four hello intervals before neighbor expiry when loss of hellos is the signal. It leaves more margin for local scheduling jitter than a one-second hello interval. Carrier loss can be detected independently of the dead timer.

Propose a 20-second adjacency restoration limit, from the successful re-enable event to the first observation of Full at both endpoints. Sample state at least once per second around restoration and report measurement resolution. The target allows time for hello exchange and database synchronization on the small ring, pending trials on the target host. Verify all three adjacencies and the post-restoration baseline. Record route convergence from routing snapshots and service recovery from Edge probes under the [PRD](00-PRD.md#experimental-goals-and-success-criteria), with separate timestamps and criteria.

## Passive overlap check and IPv6 evolution

During Task 00.03, IPv4 routes across all tables and Docker IPAM showed the host LAN 192.168.100.0/24 and Docker networks in 172.17, 172.18, 172.19, 172.22, 172.23 and 172.24, each /16. The proposed IPv4 pools were disjoint from each other and from all specific prefixes returned. Default routes were excluded from the overlap test. Recheck routes and IPAM immediately before any later deployment, including any newly connected VPN.

IPv6 routing remains outside the MVP. A later approved dual-stack design should allocate a dedicated ULA /48, use separate /64s for Edge networks and management, and choose distinct prefixes for transit links. Check host IPv6 routes and Docker IPAM before selecting the allocation, and validate IPv6 independently of the IPv4 acceptance tests.
