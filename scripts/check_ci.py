"""Read-only static validation shared by local and hosted CI."""
import ast
import ipaddress
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

import yaml


def require(condition, message):
    if not condition:
        raise ValueError(message)


def repository_files():
    result = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    )
    return sorted({Path(name.decode()) for name in result.split(b"\0") if name})


def check_workflow(workflow):
    triggers = workflow["on"]
    require(set(triggers) == {"push", "pull_request", "workflow_dispatch"}, "Unexpected CI triggers")
    require(workflow["permissions"] == {"contents": "read"}, "CI requires contents: read only")
    job = workflow["jobs"]["static"]
    require(job["runs-on"] == "ubuntu-24.04" and "permissions" not in job, "Unexpected CI runner or permissions")
    checkout, checks = job["steps"]
    require(re.fullmatch(r"actions/checkout@[0-9a-f]{40}", checkout["uses"]), "Checkout must use a full SHA")
    require(checkout["with"] == {"persist-credentials": False}, "CI must not persist credentials")
    require(checks["run"] == 'make ci PYTHON="$(pipx environment --value PIPX_LOCAL_VENVS)/yamllint/bin/python"',
            "Workflow must use the shared static checks")


def check_topology(compose, clab, plan):
    services = compose["services"]
    nodes = plan["nodes"]
    require(set(services) == set(nodes) == {"r1", "r2", "r3", "e1", "e2", "e3"}, "Invalid lab node set")
    topology = clab["topology"]
    require(topology["defaults"]["network-mode"] == "none" and clab["mgmt"]["skip-when-unused"],
            "Containerlab must leave management to Compose")
    require(topology["nodes"] == {node["name"]: {"kind": "ext-container"} for node in nodes.values()},
            "Containerlab nodes differ from the lifecycle plan")
    management = compose["networks"]["management"]
    management_cidr = ipaddress.ip_network("10.203.45.0/28")
    data_cidr = ipaddress.ip_network("10.203.44.0/24")
    require(management["internal"] is True and
            [entry["subnet"] for entry in management["ipam"]["config"]] == [str(management_cidr)],
            "Invalid management network")
    management_ips = set()
    for name, service in services.items():
        node = nodes[name]
        expected = {"management": {"interface_name": "eth0", "ipv4_address": node["management"]}}
        require(service["networks"] == expected, f"{name}: invalid management attachment")
        address = ipaddress.ip_address(node["management"])
        require(address in management_cidr and address not in management_ips, f"{name}: invalid management IP")
        management_ips.add(address)
        require(service["container_name"] == node["name"] and service["image"] == node["image"] and
                service["cap_add"] == node["caps"] and service["read_only"] is node["readonly"],
                f"{name}: Compose differs from the lifecycle plan")
        require(service["cap_drop"] == ["ALL"] and
                set(service["security_opt"]) == {"no-new-privileges:true", "apparmor=docker-default"} and
                service["privileged"] is False and service["pull_policy"] == "never" and
                all(service["sysctls"][key] == "0" for key in (
                    "net.ipv4.ip_forward", "net.ipv6.conf.all.forwarding", "net.ipv6.conf.default.forwarding"
                )) and not any(key in service for key in (
                    "ports", "pid", "ipc", "network_mode", "volumes", "devices", "gpus"
                )), f"{name}: unexpected security settings")
        require(("SYS_ADMIN" in service["cap_add"]) == name.startswith("r") and
                service["read_only"] == name.startswith("e"), f"{name}: RA-001 or CC14 scope differs")
        mounts = [{"source": compose["configs"][item["source"]]["file"].removeprefix("./"),
                   "target": item["target"]} for item in service.get("configs", [])]
        require(mounts == node["mounts"] and all((Path("lab") / m["source"]).is_file() for m in mounts),
                f"{name}: FRR config references differ from the lifecycle plan")

    links = topology["links"]
    require(len(links) == len(plan["pairs"]) == 6, "Expected six data links")
    endpoints, networks, connections = set(), set(), set()
    for link, pair in zip(links, plan["pairs"]):
        require(len(pair) == 2 and link["endpoints"] == [f"{p['name']}:{p['ifname']}" for p in pair]
                and link["ipv4"] == [p["ipv4"] for p in pair], "Link differs from the lifecycle plan")
        addresses = [ipaddress.ip_interface(value) for value in link["ipv4"]]
        network = addresses[0].network
        require(network.prefixlen == 30 and network.subnet_of(data_cidr) and
                network not in networks and {a.ip for a in addresses} == set(network.hosts()),
                "Invalid or reused link subnet")
        networks.add(network)
        require(not endpoints.intersection(link["endpoints"]) and
                all(p["name"] in topology["nodes"] and p["ifname"] != "eth0" for p in pair),
                "Invalid or reused data endpoint")
        endpoints.update(link["endpoints"])
        connections.add(frozenset(p["name"] for p in pair))
    require(len(endpoints) == 12, "Expected twelve data interfaces")
    expected_connections = (
        {(f"r{i}", f"r{i % 3 + 1}") for i in range(1, 4)} |
        {(f"r{i}", f"e{i}") for i in range(1, 4)}
    )
    require(connections == {frozenset(nodes[key]["name"] for key in edge) for edge in expected_connections},
            "Expected an FRR ring and one Edge per router")
    daemons = Path("lab/configs/frr/daemons").read_text()
    for daemon in ("ospfd", "ospf6d", "bgpd"):
        require(re.findall(rf"^{daemon}=(.*)$", daemons, re.MULTILINE) == ["no"],
                f"{daemon} must remain disabled")


def markdown_body(path):
    lines = []
    fence = None
    for line in path.read_text(encoding="utf-8").splitlines():
        marker = re.match(r"^\s{0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
        else:
            lines.append(line)
    require(fence is None, f"{path}: unclosed Markdown fence")
    return "\n".join(lines)


def check_documentation(paths):
    bodies = {path.resolve(): markdown_body(path) for path in paths}
    for path, body in bodies.items():
        for destination in re.findall(r"\]\(<?([^\s<>]+?)>?\)", body):
            link = urlsplit(destination)
            if link.scheme or link.netloc:
                continue
            target = (path.parent / unquote(link.path)).resolve() if link.path else path
            require(target.exists(), f"{path.name}: missing relative link {destination}")
            if link.fragment and target in bodies:
                headings = re.findall(r"^#{1,6}\s+(.+)$", bodies[target], re.MULTILINE)
                anchors = {re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-") for heading in headings}
                require(unquote(link.fragment) in anchors, f"{path.name}: missing anchor {destination}")


def main():
    files = repository_files()
    configs = {}
    for path in files:
        if path.suffix == ".py":
            ast.parse(path.read_bytes(), filename=str(path))
        elif path.suffix in {".yml", ".yaml"}:
            configs[str(path)] = yaml.safe_load(path.read_text())
        elif path.suffix == ".json":
            configs[str(path)] = json.loads(path.read_text())
    check_workflow(configs[".github/workflows/ci.yml"])
    check_topology(configs["lab/compose.yaml"], configs["lab/topology.clab.yml"], configs["lab/lifecycle/plan.json"])
    check_documentation(path for path in files if path.suffix == ".md")
    subprocess.run(["make", "--no-print-directory", "-n", "help", "preflight",
                    "lab-up", "lab-status", "lab-test", "lab-down"], check=True, stdout=subprocess.DEVNULL)
    print("PASS Python, YAML, JSON, Makefile, workflow policy, topology and Markdown references")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, SyntaxError, yaml.YAMLError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Static CI failed: {error}") from None
