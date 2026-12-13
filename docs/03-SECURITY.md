# JC EdgeLink SRE security and experiment safety

This document applies the accepted [architecture](01-ARCHITECTURE.md), [plane isolation](adr/0003-plane-isolation.md) and [fault boundaries](adr/0006-experiment-safety.md). It defines checks for later authorized execution.

## Threats and trust boundaries

| Boundary | Threat | Required control and evidence |
| --- | --- | --- |
| Operator to Docker and lab lifecycle | Runtime access can affect the host or unrelated workloads. An incorrect target can take down a non-lab link. | Restrict control to the authorized local operator. Review runtime access and the effective privilege of each workload. Keep the Docker socket on the host. Record the run ID, container identity, namespace and interface mapping before mutation. |
| Management to data plane | A shared path can bypass the ring, leak traffic or mask a service failure. | Verify the dedicated management bridge, disabled external access and masquerading, absence of published ports and absence of inter-plane forwarding. Verify probe routes in both directions. Require the separate [negative bypass test](02-NETWORK-TOPOLOGY.md#negative-bypass-test). |
| Lab to surrounding networks | CIDR overlap, unexpected egress or route redistribution can affect other workloads. | Recheck host routes and Docker IPAM before deployment. Restrict OSPF to the accepted ring and passive Edge networks. Verify management and default routes are excluded from OSPF. Stop on unexpected egress or route exposure. |
| Image and configuration inputs | Unreviewed images or configuration changes can expand privileges or invalidate results. | Review provenance and record image versions and digests when available, topology revision and effective runtime settings. Avoid host networking, broad mounts and GPU devices. Grant only the capabilities justified for each workload. |
| Runtime output to shared evidence | Logs or captures can disclose credentials, unrelated host details or private traffic. | Minimize collection and keep raw evidence in access-controlled local run directories. Keep credentials out of source, topology, commands and evidence. Review and sanitize copies before sharing. If a secret is exposed, stop sharing and have its owner revoke or rotate it. |

## Authorization and safe stop

Before a run, require human authorization for the scenario and a tested restoration procedure. Verify the healthy baseline, address plan, isolation checks, continuous evidence collection and resource headroom. Record a single allowlisted ring link, the precise lab interface endpoint targeted, its original state, and a fault deadline. Use the separate Edge access test only under its own authorization. Verify target identity before injection and restoration.

Stop the trial on an unknown or changed target, unexpected reachability or exposure, loss of management or observability, resource exhaustion, fault deadline, or failure to meet a required restoration check. A missed SLO with complete evidence remains a failure. Record interruption and evidence integrity separately. Stop issuing fault actions, restore the affected interface when its identity is certain, and escalate to the human operator if restoration cannot be verified.

```mermaid
flowchart TD
    pre["Confirm authorization and prechecks"] --> inject["Inject one allowed fault"]
    inject --> observe["Observe until recovery or stop condition"]
    observe --> restore["Restore the verified lab interface"]
    restore --> check{"Healthy state verified?"}
    check -->|Yes| record["Record outcome and clean up"]
    check -->|No| operator["Stop and escalate to operator"]
```

## Rollback and cleanup

Restore only the recorded lab interface state. Confirm the management path, all three OSPF adjacencies and the post-restoration probe baseline before another trial. Preserve available evidence and mark incomplete runs. If the target cannot be identified or remains unhealthy, do not repeat the experiment. Escalate with the last known state and authorized recovery scope.

After approved teardown, inventory exactly the containers, links and network resources owned by the run. Remove or release only those resources, preserve the reviewed run evidence, and compare resulting lab state with the pre-run inventory. Leave pre-existing host and Docker resources in place. Report any residual resource or isolation failure for human review.
