# ADR-0003 Management and data plane isolation

**Status:** Accepted

## Context

The [PRD](../00-PRD.md) establishes FR-02 and NFR-02 as relevant requirements. See the [architecture](../01-ARCHITECTURE.md) for the resulting component boundaries.

## Decision

Use a dedicated local-only IPv4 management bridge and point-to-point data interfaces. Require external access and management masquerading to be disabled, no published ports, and no forwarding between management and data interfaces. Run runtime-based administration from the host. Keep Edge probes on data addresses and enforce the route checks in the [topology](../02-NETWORK-TOPOLOGY.md).

```mermaid
flowchart LR
    host["Host-local operator"]
    subgraph management["Management plane"]
        bridge["Local-only Docker bridge"]
        mgmt["Node management interfaces eth0"]
        bridge --- mgmt
    end
    subgraph data["Data plane"]
        edge["Edge data interfaces eth1"]
        ring["Router data interfaces"]
        edge <-->|Probes and replies| ring
    end
    host -->|Local management access| bridge
```

## Negative isolation evidence

Apply the [topology test procedure](../02-NETWORK-TOPOLOGY.md#negative-bypass-test). Accept isolation only when the probes involving the disconnected Edge fail in both directions while the management plane remains reachable from the host. Retain the timestamped data and management results and verify the healthy baseline after restoring the access interface.

## Alternatives considered

A shared bridge can bypass the ring. Host networking removes the namespace boundary needed for lab containment.

## Consequences and risks

Management remains reachable for local control while data failures exercise OSPF paths. Verify the effective bridge, forwarding, route and egress settings on the selected Containerlab and Docker versions before experiments. [Containerlab management network documentation](https://containerlab.dev/manual/network/).
