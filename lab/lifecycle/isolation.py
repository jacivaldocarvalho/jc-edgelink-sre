#!/usr/bin/python3
"""Isolation observations and bounded probes without dynamic routing."""
import contextlib
import ipaddress
import json
from pathlib import Path

import topology as task
import re
import subprocess
import time

d, ROOT = task.d, task.ROOT
PING = "/usr/bin/ping"
NSENTER = "/usr/bin/nsenter"
FIREWALL = ("/usr/sbin/iptables-save", "/usr/sbin/ip6tables-save", "/usr/sbin/nft")


def status(*args, fds=()):
    args, fds = d.guarded_command(args, fds)
    return subprocess.run(args, capture_output=True, text=True, timeout=10,
                          env=d.ENV, cwd="/", pass_fds=fds)


def ns_status(fd, *args):
    return status(NSENTER, f"--net=/proc/self/fd/{fd}", "--", *args, fds=(fd,))


def host_bridge():
    route = json.loads(d.command(d.IP, "-j", "-4", "route", "get", "10.203.45.5"))[0]
    dev = route["dev"]
    d.require(re.fullmatch(r"br-[0-9a-f]{12}", dev)
              and route["prefsrc"] == "10.203.45.1" and not route.get("gateway"),
              "Unexpected host route to management bridge")
    return dev


def observe(manifest, state, fds):
    pairs = task.assert_all_pairs(manifest, fds, allow_absent=False)
    for pair in pairs:
        for e in pair:
            fd = fds[e["name"]]
            d.require(task.addresses(fd, e["ifname"]) == {e["ipv4"]},
                      f"Data IPv4 differs: {e['name']}:{e['ifname']}")
    task.effective(state, fds, after_links=True)
    bridge_name = host_bridge()
    bridge = task.inspect("network", task.BRIDGE)
    d.require(bridge_name == "br-" + bridge["Id"][:12] and bridge["Internal"]
              and not bridge["Options"].get("com.docker.network.bridge.trusted_host_interfaces")
              and bridge["Options"].get("com.docker.network.bridge.gateway_mode_ipv4", "nat") == "nat",
              "Unexpected bridge identity or external access options")
    for name, node in state["nodes"].items():
        fd = fds[name]
        x = task.inspect("container", node["id"])
        d.require(not any((x["NetworkSettings"].get("Ports") or {}).values()),
                  f"Unexpected published ports: {name}")
        v6 = json.loads(d.net_command(fd, "-j", "-6", "addr", "show"))
        d.require(not any(a["scope"] == "global" for v in v6 for a in v.get("addr_info", [])),
                  f"Unexpected globally scoped IPv6: {name}")
        v6_routes = json.loads(d.net_command(fd, "-j", "-6", "route", "show"))
        d.require(not any(r.get("dst") == "default" or r.get("gateway") for r in v6_routes),
                  f"Unexpected IPv6 egress route: {name}")
        tcp_udp = ns_status(fd, "/usr/bin/ss", "-H", "-lntu")
        d.require(tcp_udp.returncode == 0, f"Cannot inspect listeners: {name}")
        for line in tcp_udp.stdout.splitlines():
            address = line.split()[4].rsplit(":", 1)[0].strip("[]")
            d.require(ipaddress.ip_address(address.split("%", 1)[0]).is_loopback,
                      f"Non-loopback TCP/UDP listener: {name}")
        interfaces = {"eth0"} | {e["ifname"] for pair in task.PLAN["pairs"]
                                for e in pair if e["name"] == name}
        keys = [f"/proc/sys/net/ipv{v}/conf/{iface}/forwarding"
                for v in (4, 6) for iface in sorted(interfaces)]
        forwarding = d.docker("exec", name, "cat", *keys).splitlines()
        d.require(forwarding == ["0"] * len(keys), f"Interface forwarding enabled: {name}")
        print(f"PASS {name}: bridge membership, no published ports or non-loopback listeners, forwarding off")
    return bridge_name


def route_miss(fd, family, *args):
    result = ns_status(fd, d.IP, family, "route", "get", *args)
    msg = result.stderr.strip()
    refused = ("Network is unreachable", "Network unreachable", "No route to host",
               "Host is unreachable")
    d.require(result.returncode == 2 and (any(reason in msg for reason in refused)
              or ("iif" in args and msg == "RTNETLINK answers: Invalid argument")),
              f"Unexpected route-lookup result: {family} {args}: {msg}")


def boundary(manifest, state, fds, bridge):
    # Collect the host firewall evidence using the operator's authorization.
    # Save only rules relevant to Docker forwarding or this bridge, not a full ruleset.
    rules = {}
    for tool in FIREWALL:
        args = ("list", "ruleset") if tool.endswith("/nft") else ()
        result = status(tool, *args)
        rules[Path(tool).name] = {
            "exit": result.returncode,
            "relevant": [line for line in result.stdout.splitlines()
                         if bridge in line or "10.203.45.0/28" in line
                         or "10.203.44.0/24" in line or "DOCKER-FORWARD" in line
                         or "DOCKER-INTERNAL" in line or "hook forward" in line
                         or line.startswith("-A FORWARD ")],
        }
    d.require(any(v["exit"] == 0 and any(bridge in line for line in v["relevant"])
                  for v in rules.values()), "No readable firewall evidence for the lab bridge")
    task.save("firewall-observed.json", {"bridge": bridge, "rules": rules}, replace=True)
    # The accepted host uses Docker's iptables compatibility chains. Fail closed
    # for a different layout rather than interpreting arbitrary firewall rules.
    v4_rules = set(rules["iptables-save"]["relevant"])
    required = {
        "-A FORWARD -j DOCKER-USER",
        "-A FORWARD -j DOCKER-FORWARD",
        "-A DOCKER-FORWARD -j DOCKER-INTERNAL",
        f"-A DOCKER-INTERNAL ! -s 10.203.45.0/28 -o {bridge} -j DROP",
        f"-A DOCKER-INTERNAL ! -d 10.203.45.0/28 -i {bridge} -j DROP",
    }
    d.require(required <= v4_rules, "Reviewed Docker boundary rules unavailable")
    for tool in ("/usr/sbin/iptables", "/usr/sbin/ip6tables"):
        chain = status(tool, "-S", "DOCKER-USER")
        d.require(chain.returncode == 0 and chain.stdout.splitlines() == ["-N DOCKER-USER"],
                  "Unexpected DOCKER-USER rules require human review")
    for name, node in state["nodes"].items():
        fd = fds[name]
        # Documentation prefixes, looked up locally only. No external packet is sent.
        route_miss(fd, "-4", "198.51.100.8", "from", task.NODES[node["service"]]["management"])
        route_miss(fd, "-6", "2001:db8::8")
        pair = next(pair for pair in manifest["pairs"] if any(e["name"] == name for e in pair))
        local, peer = sorted(pair, key=lambda e: e["name"] != name)
        peer_data = peer["ipv4"].split("/")[0]
        peer_management = task.NODES[state["nodes"][peer["name"]]["service"]]["management"]
        route_miss(fd, "-4", peer_data, "from", peer_management, "iif", "eth0")
        route_miss(fd, "-4", peer_management, "from", peer_data, "iif", local["ifname"])
        if node["service"].startswith("e"):
            remote = "10.203.44.22" if node["service"] == "e1" else "10.203.44.18"
            route_miss(fd, "-4", remote, "from", local["ipv4"].split("/")[0])
        print(f"PASS {name}: off-link IPv4/IPv6 and wrong-plane route lookups rejected")
    print("PASS expected host firewall rules; no external client probe was performed")


class ProbeMiss(ValueError):
    pass


def ping_pair(pair, expect_success):
    for source, target in (pair, pair[::-1]):
        src, dst = (e["ipv4"].split("/")[0] for e in (source, target))
        args = ("-4", "-I", src, "-c", "2", "-W", "1", dst)
        result = status(*d.DOCKER, "exec", source["name"], "ping", *args)
        if expect_success:
            if result.returncode != 0 or not re.search(
                    r"2 packets transmitted, 2 (?:packets )?received", result.stdout):
                raise ProbeMiss(f"Positive direct probe failed: {source['name']}")
        else:
            reason = result.stdout + result.stderr
            unanswered = any(x in reason.lower() for x in (
                "0 packets received", "0 received", "unreachable", "network is down",
                "cannot assign requested address"))
            d.require(result.returncode in (1, 2) and unanswered and
                      not re.search(r"\bbytes from\b|\b[1-9]\d* (?:packets )?received", result.stdout),
                      f"Data probe unexpectedly passed: {source['name']}")
        print(f"PASS {'positive' if expect_success else 'negative'} {source['name']} -> {target['name']}")


def management_ping(state):
    host_bridge()
    for node in state["nodes"].values():
        management = task.NODES[node["service"]]["management"]
        result = status(PING, "-4", "-I", "10.203.45.1", "-c", "1", "-W", "1", management)
        d.require(result.returncode == 0, f"Host management probe failed: {node['name']}")
    print("PASS host management reachability to all six nodes")


def cut_pair(manifest):
    return next(pair for pair in manifest["pairs"]
                if {e["name"] for e in pair} == {"jc-edgelink-r1", "jc-edgelink-e1"})


def restore_link(manifest, fds):
    intent = task.load("cut-intent.json")
    pair = cut_pair(manifest)
    edge = next(e for e in pair if e["name"] == "jc-edgelink-e1")
    d.require(intent == edge, "Cut intent does not match protected manifest")
    task.current_state(manifest)
    task.assert_all_pairs(manifest, fds, allow_absent=False)
    d.net_command(fds[edge["name"]], "link", "set", "dev", edge["ifname"], "up")
    d.require("UP" in d.interface(fds[edge["name"]], edge["ifname"])["flags"],
              "Data interface did not return to UP")
    (task.STATE / "cut-intent.json").unlink()
    print("PASS original E1 data-link state restored")


def cut(manifest, state, fds):
    pair = cut_pair(manifest)
    edge = next(e for e in pair if e["name"] == "jc-edgelink-e1")
    task.assert_all_pairs(manifest, fds, allow_absent=False)
    d.require("UP" in d.interface(fds[edge["name"]], edge["ifname"])["flags"],
              "E1 data interface unexpectedly down before test")
    ping_pair(pair, expect_success=True)
    management_ping(state)
    task.save("cut-intent.json", edge)
    try:
        task.current_state(manifest)
        task.assert_all_pairs(manifest, fds, allow_absent=False)
        d.net_command(fds[edge["name"]], "link", "set", "dev", edge["ifname"], "down")
        d.require("UP" not in d.interface(fds[edge["name"]], edge["ifname"])["flags"],
                  "E1 data interface stayed UP")
        ping_pair(pair, expect_success=False)
        management_ping(state)
    finally:
        restore_link(manifest, fds)
    # Task 01.05 observed an initial probe miss after restoring carrier.
    # Allow a bounded recheck, recording misses rather than claiming immediate recovery.
    deadline = time.monotonic() + 10
    misses = 0
    while True:
        try:
            ping_pair(pair, expect_success=True)
            break
        except ProbeMiss:
            misses += 1
            print(f"WARN E1 recovery probe attempt {misses} missed")
            if time.monotonic() >= deadline:
                raise
            time.sleep(1)
    management_ping(state)
    print(f"PASS one-link isolation and restoration without OSPF; recovery misses: {misses}")
