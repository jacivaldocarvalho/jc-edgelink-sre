#!/usr/bin/python3
"""Verified six-node topology operations used by the lifecycle supervisor."""
import contextlib
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re

import support

ALPINE_MANIFEST, FRR_CONFIG, FRR_MANIFEST = (
    support.ALPINE_MANIFEST, support.FRR_CONFIG, support.FRR_MANIFEST)
PROJECT, ROOT, SSH, STATE = support.PROJECT, support.ROOT, support.SSH, support.STATE
approved_image, archive_identity, d, host, save = (
    support.approved_image, support.archive_identity, support.d, support.host, support.save)

PLAN = json.loads((ROOT / "plan.json").read_text())
BRIDGE = PROJECT + "_management"
TAG = "jc-edgelink-frr:approved-17f17419eec9"
NODES = PLAN["nodes"]
FLAGS = {"DAC_OVERRIDE": 1, "SETGID": 6, "SETUID": 7, "NET_BIND_SERVICE": 10,
         "NET_ADMIN": 12, "NET_RAW": 13, "SYS_ADMIN": 21}


def load(name):
    with d.regular_file(STATE / name, private=True) as stream:
        return json.load(stream)


def inspect(kind, name):
    return json.loads(d.docker(kind, "inspect", name))[0]


def images():
    return {role: approved_image(spec["image"],
                                 FRR_MANIFEST if role[0] == "r" else ALPINE_MANIFEST,
                                 FRR_CONFIG if role[0] == "r" else None)
            for role, spec in NODES.items()}


def baseline():
    inv = d.inventory()
    d.require(all(not any(spec["name"] in row.split() for row in inv["containers"])
                  for spec in NODES.values()) and
              not any(BRIDGE in row.split() for row in inv["networks"]) and
              not any(row.startswith(TAG.replace(":", " ", 1) + " ") for row in inv["images"]),
              "Compose resource or FRR alias collision")
    d.require(not os.path.lexists(SSH) and not (ROOT / f"clab-{PROJECT}").exists()
              and PROJECT not in Path("/etc/hosts").read_text()
              and not any(PROJECT in path.name for path in Path("/run/netns").glob("*")),
              "Host artifact collision")
    save("baseline.json", {"docker": inv, "host": host()})
    print("PASS protected baseline")


def node_state():
    ids = images()
    net = inspect("network", BRIDGE)
    d.require(net["Internal"] and net["Driver"] == "bridge" and not net["EnableIPv6"]
              and net["Labels"]["com.docker.compose.project"] == PROJECT
              and net["Options"]["com.docker.network.bridge.enable_ip_masquerade"] == "false"
              and [(v["Subnet"], v.get("Gateway")) for v in net["IPAM"]["Config"]]
              == [("10.203.45.0/28", "10.203.45.1")], "Unexpected management bridge")
    bridge = {"name": BRIDGE, "id": net["Id"]}
    nodes = {}
    for role, spec in NODES.items():
        x = inspect("container", spec["name"])
        h = x["HostConfig"]
        d.require(x["Image"] == ids[role] and x["State"]["Running"],
                  f"Unexpected image or state: {role}")
        d.require(not h["Privileged"] and h["CapDrop"] == ["ALL"]
                  and {v.removeprefix("CAP_") for v in h["CapAdd"]} == set(spec["caps"])
                  and set(h["SecurityOpt"]) in ({"no-new-privileges:true", "apparmor=docker-default"},
                                               {"no-new-privileges:true", "apparmor:docker-default"})
                  and h["ReadonlyRootfs"] == spec["readonly"]
                  and x["AppArmorProfile"] == "docker-default"
                  and h["NetworkMode"] == BRIDGE and h["PidMode"] != "host" and h["IpcMode"] != "host"
                  and not any(h.get(k) for k in ("PortBindings", "PublishAllPorts", "Devices",
                                                 "DeviceRequests", "DeviceCgroupRules")),
                  f"Unexpected container security configuration: {role}")
        wanted = {(str(ROOT / v["source"]), v["target"]) for v in spec["mounts"]}
        d.require(len(x["Mounts"]) == len(wanted) and
                  {(m["Source"], m["Destination"]) for m in x["Mounts"]
                   if m["Type"] == "bind" and not m["RW"]} == wanted,
                  f"Unexpected mounts: {role}")
        endpoint = {"name": spec["name"], "id": x["Id"], "image": x["Image"],
                    "pid": x["State"]["Pid"], "service": role}
        d.inspect_endpoint(endpoint, PROJECT, bridge)
        d.require(x["NetworkSettings"]["Networks"][BRIDGE]["IPAddress"] == spec["management"],
                  f"Management address mismatch: {role}")
        nodes[spec["name"]] = endpoint
    d.inspect_bridge(bridge, PROJECT, nodes.values())
    return {"bridge": bridge, "nodes": nodes}


def pin(endpoint, stack):
    prefix = f"/proc/{endpoint['pid']}/ns"
    for kind in ("pid", "ipc", "net"):
        d.require(os.readlink(f"{prefix}/{kind}") != os.readlink(f"/proc/self/ns/{kind}"),
                  f"Host namespace shared: {endpoint['name']} {kind}")
    fd = os.open(f"{prefix}/net", os.O_RDONLY)
    stack.callback(os.close, fd)
    meta = os.fstat(fd)
    return fd, (meta.st_dev, meta.st_ino)


def pin_state(state, stack, expected=None):
    fds, stamps = {}, {}
    for name, endpoint in state["nodes"].items():
        fd, stamp = pin(endpoint, stack)
        fds[name], stamps[name] = fd, list(stamp)
    d.require(len({tuple(v) for v in stamps.values()}) == 6, "Shared container network namespace")
    if expected is not None:
        d.require(stamps == expected, "Network namespace identity changed")
    return fds, stamps


def current_state(saved):
    state = node_state()
    d.require(state == {k: saved[k] for k in ("bridge", "nodes")},
              "Container or bridge identity changed")
    return state


def mount_paths(state, fds):
    paths = []
    for name, endpoint in state["nodes"].items():
        live = inspect("container", endpoint["id"])
        key = live["NetworkSettings"]["SandboxKey"]
        d.require(live["State"]["Pid"] == endpoint["pid"] and
                  re.fullmatch(r"/(?:var/)?run/docker/netns/[0-9a-f]+", key),
                  "Invalid sandbox key")
        path = Path("/run/docker/netns") / Path(key).name
        info, pinned = path.lstat(), os.fstat(fds[name])
        d.require(not path.is_symlink() and (info.st_dev, info.st_ino) ==
                  (pinned.st_dev, pinned.st_ino), "Sandbox does not match pinned namespace")
        paths.append(str(path))
    d.require(len(set(paths)) == 6, "Duplicate sandbox mount")
    return paths


def attach_record():
    state = node_state()
    with contextlib.ExitStack() as stack:
        fds, stamps = pin_state(state, stack)
        for pair in PLAN["pairs"]:
            for e in pair:
                d.require(d.interface(fds[e["name"]], e["ifname"]) is None,
                          "Data interface exists before attachment")
    d.require(not os.path.lexists(SSH), "SSH file exists before attachment")
    save("pre-attach.json", state | {"stamps": stamps})


def observed_pair(pair, fds):
    return [d.interface(fds[e["name"]], e["ifname"]) for e in pair]


def owner_marker(e):
    return "clab-o-" + hashlib.sha1((e["name"] + "\0" + e["ifname"]).encode()).hexdigest()[:16]


def capture(partial=False):
    saved = load("pre-attach.json")
    state = current_state(saved)
    pairs = []
    with contextlib.ExitStack() as stack:
        fds, _ = pin_state(state, stack, saved["stamps"])
        for pair in PLAN["pairs"]:
            links = observed_pair(pair, fds)
            if partial and links == [None, None]:
                continue
            d.require(all(links), "Missing or partially attached pair")
            items = []
            for e, link in zip(pair, links):
                aliases = link.get("altnames", [])
                d.require(owner_marker(e) in aliases, f"Unattributed link: {e}")
                items.append(e | {"ifindex": link["ifindex"], "mac": link["address"]})
            d.verify_pair(links, items, [fds[e["name"]] for e in items])
            pairs.append(items)
        mounts = mount_paths(state, fds)
    ssh = None
    if os.path.lexists(SSH):
        with d.regular_file(SSH) as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
            meta = os.fstat(stream.fileno())
            ssh = {"sha256": digest, "identity": [meta.st_dev, meta.st_ino]}
    d.require(partial or ssh is not None, "Expected Containerlab SSH file missing")
    save("manifest.json", saved | {"pairs": pairs, "sandbox_mounts": mounts, "ssh": ssh})
    print(f"PASS protected manifest: {len(pairs)} owned pairs, {len(mounts)} sandboxes")


def assert_all_pairs(manifest, fds, allow_absent):
    owned = {tuple((e["name"], e["ifname"]) for e in pair): pair for pair in manifest["pairs"]}
    found = []
    for expected in PLAN["pairs"]:
        links = observed_pair(expected, fds)
        key = tuple((e["name"], e["ifname"]) for e in expected)
        if links == [None, None] and allow_absent:
            continue
        d.require(key in owned and all(links), "Unexpected or incomplete veth pair")
        pair = owned[key]
        for e, link in zip(pair, links):
            d.require(owner_marker(e) in link.get("altnames", []), "Link ownership marker changed")
        d.verify_pair(links, pair, [fds[e["name"]] for e in pair])
        found.append(pair)
    return found


def addresses(fd, iface):
    rows = json.loads(d.net_command(fd, "-j", "-4", "addr", "show", "dev", iface))
    return {f"{a['local']}/{a['prefixlen']}" for row in rows for a in row.get("addr_info", [])}


def assign():
    manifest = load("manifest.json")
    state = current_state(manifest)
    with contextlib.ExitStack() as stack:
        fds, _ = pin_state(state, stack, manifest["stamps"])
        pairs = assert_all_pairs(manifest, fds, allow_absent=False)
        for pair in pairs:
            for e in pair:
                have = addresses(fds[e["name"]], e["ifname"])
                d.require(have in (set(), {e["ipv4"]}), f"Conflicting IPv4: {e}")
        for pair in pairs:
            for e in pair:
                fd = fds[e["name"]]
                if not addresses(fd, e["ifname"]):
                    current_state(manifest)
                    d.verify_pair(observed_pair(pair, fds), pair, [fds[x["name"]] for x in pair])
                    d.net_command(fd, "-4", "address", "add", e["ipv4"], "dev", e["ifname"])
                d.require(addresses(fd, e["ifname"]) == {e["ipv4"]}, "IPv4 postcondition failed")
    print("PASS 12 approved data IPv4 addresses")


def effective(state, fds, after_links):
    for name, node in state["nodes"].items():
        role = node["service"]
        spec = NODES[role]
        query = """for p in /proc/[0-9]*; do
[ "$p" != "/proc/$$" ] || continue
[ -r "$p/status" ] || continue
awk '/^(Name|Cap(Inh|Prm|Eff|Bnd|Amb)|NoNewPrivs|Seccomp):/' "$p/status"
cat "$p/attr/current"
done
cat /proc/sys/net/ipv4/ip_forward /proc/sys/net/ipv6/conf/all/forwarding
"""
        result = d.docker("exec", name, "sh", "-ec", query)
        names = re.findall(r"^Name:\s*(\S+)", result, re.M)
        allowed = sum(1 << FLAGS[c] for c in spec["caps"])
        caps = re.findall(r"^Cap\w+:\s*([a-f0-9]+)", result, re.M)
        d.require(names and len(caps) == 5 * len(names)
                  and all(int(mask, 16) & ~allowed == 0 for mask in caps)
                  and result.count("docker-default (enforce)") == len(names)
                  and len(re.findall(r"^NoNewPrivs:\s*1$", result, re.M)) == len(names)
                  and len(re.findall(r"^Seccomp:\s*2$", result, re.M)) == len(names)
                  and not {"ospfd", "bgpd", "ospf6d"}.intersection(names)
                  and result.splitlines()[-2:] == ["0", "0"], f"Effective controls failed: {role}")
        if role.startswith("r"):
            d.require({"watchfrr", "zebra", "mgmtd", "staticd"} <= set(names), "FRR startup incomplete")
            cfg = d.docker("exec", name, "vtysh", "-c", "show running-config")
            rid = f"10.203.44.{32 + int(role[1])}"
            d.require(re.search(rf"^hostname {role}$", cfg, re.M) and rid in cfg
                      and not re.search(r"^router (ospf6?|bgp)\b", cfg, re.M),
                      f"FRR running configuration differs: {role}")
            for config in spec["mounts"]:
                current = d.docker("exec", name, "cat", config["target"])
                d.require(current == (ROOT / config["source"]).read_text(),
                          f"FRR configuration content differs: {role}")
        fd = fds[name]
        links = json.loads(d.net_command(fd, "-j", "link", "show"))
        expected_links = {e["ifname"] for pair in PLAN["pairs"] for e in pair if e["name"] == name}
        d.require({v["ifname"] for v in links} ==
                  ({"lo", "eth0"} | (expected_links if after_links else set())),
                  f"Unexpected interfaces: {role}")
        d.require(addresses(fd, "eth0") == {spec["management"]+"/28"},
                  f"Unexpected eth0 IPv4: {role}")
        routes = json.loads(d.net_command(fd, "-j", "-4", "route", "show"))
        expected_routes = {("10.203.45.0/28", "eth0")}
        if after_links:
            expected_routes |= {(str(ipaddress.ip_interface(e["ipv4"]).network), e["ifname"])
                                for pair in PLAN["pairs"] for e in pair if e["name"] == name}
        d.require({(v.get("dst"), v.get("dev")) for v in routes} == expected_routes,
                  f"Unexpected IPv4 routes: {role}")
        print(f"PASS {role}: {len(names)} PIDs, confinement, interfaces and local routes")


def direct(manifest, fds):
    for pair in assert_all_pairs(manifest, fds, allow_absent=False):
        for source, target in (pair, pair[::-1]):
            d.require(addresses(fds[source["name"]], source["ifname"]) == {source["ipv4"]},
                      "Data address changed")
            src, dst = (v["ipv4"].split("/")[0] for v in (source, target))
            output = d.docker("exec", source["name"], "ping", "-4", "-I", src, "-c", "2", "-W", "1", dst)
            d.require(re.search(r"2 packets transmitted, 2 (?:packets )?received", output),
                      "Direct probe did not receive two replies")
            print(f"PASS {source['name']}:{source['ifname']} -> {target['name']}:{target['ifname']}")


def clean():
    manifest = load("manifest.json")
    state = current_state(manifest)
    ssh = manifest["ssh"]
    digest = ssh["sha256"] if ssh else None
    original = d.ssh_identity(SSH, digest) if digest else None
    d.require(original is None or list(original) == ssh["identity"], "SSH inode changed")
    d.require(digest is not None or not os.path.lexists(SSH), "Unrecorded SSH residue")
    with contextlib.ExitStack() as stack:
        fds, _ = pin_state(state, stack, manifest["stamps"])
        for pair in assert_all_pairs(manifest, fds, allow_absent=True):
            current_state(manifest)
            d.verify_pair(observed_pair(pair, fds), pair, [fds[e["name"]] for e in pair])
            d.net_command(fds[pair[0]["name"]], "link", "delete", "dev", pair[0]["ifname"])
            d.require(observed_pair(pair, fds) == [None, None], "Veth removal incomplete")
        if original is not None:
            d.require(d.ssh_identity(SSH, digest) == original, "SSH identity changed")
            d.verify_worker_lock()
            SSH.unlink()
    postclean()


def postclean():
    manifest = load("manifest.json")
    state = current_state(manifest)
    with contextlib.ExitStack() as stack:
        fds, _ = pin_state(state, stack, manifest["stamps"])
        d.require(not assert_all_pairs(manifest, fds, allow_absent=True), "Data pair remains")
        d.require(sorted(mount_paths(state, fds)) == sorted(manifest["sandbox_mounts"]),
                  "Sandbox set changed")
    baseline = load("baseline.json")["host"]
    current = json.loads(json.dumps(host()))
    for key in ("ssh", "hosts", "namespace_entries"):
        d.require(current[key] == baseline[key], f"Host residue: {key}")
    d.require(current["namespace_mounts"] ==
              sorted(baseline["namespace_mounts"] + manifest["sandbox_mounts"]),
              "Unexpected namespace mounts before Compose down")
    d.require(not (ROOT / f"clab-{PROJECT}").exists(), "Containerlab directory remains")
    print("PASS clean postconditions: six Compose nodes and management bridge preserved")


def unattached():
    d.require(not (STATE / "pre-attach.json").exists()
              and not os.path.lexists(SSH) and not (ROOT / f"clab-{PROJECT}").exists(),
              "Attachment status indeterminate; preserve state for reconciliation")
    baseline = load("baseline.json")["docker"]
    expected_images = images()
    visible = d.docker("ps", "-a", "--filter", f"label=com.docker.compose.project={PROJECT}",
                       "--format", "{{.ID}}").splitlines()
    by_name = {spec["name"]: role for role, spec in NODES.items()}
    owned_ids = set()
    for ident in visible:
        x = inspect("container", ident)
        role = by_name[x["Name"].removeprefix("/")]
        d.require(x["Image"] == expected_images[role]
                  and x["Config"]["Labels"]["com.docker.compose.service"] == role
                  and x["Id"] not in {row.split()[0] for row in baseline["containers"]},
                  "Unverified rollback container")
        owned_ids.add(x["Id"])
        if x["State"]["Running"]:
            node = {"name": x["Name"], "pid": x["State"]["Pid"]}
            with contextlib.ExitStack() as stack:
                fd, _ = pin(node, stack)
                links = json.loads(d.net_command(fd, "-j", "link", "show"))
                d.require({v["ifname"] for v in links} <= {"lo", "eth0"},
                          "Unexpected interface before unattached rollback")
    network_names = d.docker("network", "ls", "--filter",
                             f"label=com.docker.compose.project={PROJECT}",
                             "--format", "{{.Name}}").splitlines()
    d.require(network_names in ([], [BRIDGE]), "Unexpected rollback network")
    if network_names:
        bridge = inspect("network", BRIDGE)
        d.require(bridge["Internal"] and bridge["Labels"]["com.docker.compose.project"] == PROJECT
                  and set(bridge["Containers"]) <= owned_ids, "Unverified rollback bridge")
    print("PASS guarded pre-attachment rollback ownership")


def final():
    baseline = load("baseline.json")
    d.snapshot_matches(baseline["docker"])
    actual = json.loads(json.dumps(host()))
    for sample in (baseline["host"], actual):
        for kind in ("links", "addresses"):
            for row in sample[kind]:
                info = row.get("linkinfo", {})
                if info.get("info_kind") == "bridge":
                    info.get("info_data", {}).pop("gc_timer", None)
            sample[kind].sort(key=lambda row: json.dumps(row, sort_keys=True))
    d.require(actual == baseline["host"], "Host baseline changed: " + ", ".join(
        key for key in actual if actual[key] != baseline["host"][key]))
    print("PASS host and Docker baseline; only bridge gc_timer normalized")
