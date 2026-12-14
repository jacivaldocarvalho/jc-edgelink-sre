#!/usr/bin/python3
"""Identity and inventory primitives from the approved D07 teardown."""
import hashlib
import json
import os
from pathlib import Path
import socket
import stat
import struct
import subprocess

DOCKER = ("/usr/bin/docker", "--host", "unix:///var/run/docker.sock")
NSENTER = "/usr/bin/nsenter"
IP = "/usr/sbin/ip"
ENV = {"PATH": "/usr/sbin:/usr/bin", "LC_ALL": "C"}
WORKER_LOCK = None
INVENTORY = {
    "images": ("image", "ls", "-a", "--digests", "--no-trunc", "--format",
               "{{.Repository}} {{.Tag}} {{.Digest}} {{.ID}}"),
    "containers": ("ps", "-a", "--no-trunc", "--format", "{{.ID}} {{.Names}} {{.State}}"),
    "networks": ("network", "ls", "--no-trunc", "--format", "{{.ID}} {{.Name}} {{.Driver}}"),
    "volumes": ("volume", "ls", "--format", "{{.Name}} {{.Driver}}"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_worker_lock():
    if WORKER_LOCK is not None:
        fd, path = WORKER_LOCK
        require(not Path(path).is_symlink() and os.path.samestat(os.fstat(fd), os.stat(path)),
                "Lifecycle lock identity changed")


def guarded_command(args, fds=()):
    if WORKER_LOCK is None:
        return args, fds
    verify_worker_lock()
    fd, path = WORKER_LOCK
    # Each direct worker inherits the locked open description and dies if its
    # supervisor exits. Docker may still finish an already submitted request.
    guard = (
        'parent=$1; fd=$2; lock=$3; shift 3; '
        '[[ $PPID == "$parent" && ! -L "$lock" && /proc/self/fd/$fd -ef "$lock" ]] || exit 90; '
        'exec "$@"'
    )
    return ("/usr/bin/setpriv", "--pdeathsig", "KILL", "/bin/bash", "-c", guard,
            "jc-edgelink-worker", str(os.getpid()), str(fd), str(path), *args), (*fds, fd)


def command(*args, fds=()):
    args, fds = guarded_command(args, fds)
    return subprocess.check_output(args, text=True, env=ENV, cwd="/", pass_fds=fds, timeout=180)


def docker(*args):
    return command(*DOCKER, *args)


def inventory():
    return {key: sorted(docker(*args).splitlines()) for key, args in INVENTORY.items()}


def protected_dir(path):
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == info.st_gid == 0
            and not info.st_mode & 0o022, f"Unprotected directory: {path}")


def regular_file(path, private=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    stream = os.fdopen(fd, "rb")
    info = os.fstat(fd)
    if not (stat.S_ISREG(info.st_mode) and info.st_uid == info.st_gid == 0
            and info.st_nlink == 1 and not info.st_mode & (0o077 if private else 0o022)):
        stream.close()
        raise ValueError(f"Unprotected file: {path}")
    return stream


def inspect_endpoint(endpoint, project, bridge):
    name = endpoint["name"]
    data = json.loads(docker("container", "inspect", name))[0]
    labels = data["Config"]["Labels"]
    networks = data["NetworkSettings"]["Networks"]
    require(data["Name"] == "/" + name and data["Id"] == endpoint["id"]
            and data["Image"] == endpoint["image"]
            and data["State"]["Running"] and data["State"]["Pid"] == endpoint["pid"]
            and labels["com.docker.compose.project"] == project
            and labels["com.docker.compose.service"] == endpoint["service"]
            and len(networks) == 1
            and next(iter(networks.values()))["NetworkID"] == bridge["id"],
            f"Endpoint identity changed: {name}")


def inspect_bridge(bridge, project, endpoints):
    data = json.loads(docker("network", "inspect", bridge["name"]))[0]
    require(data["Id"] == bridge["id"] and data["Internal"]
            and data["Driver"] == "bridge"
            and data["Labels"].get("com.docker.compose.project") == project
            and set(data["Containers"]) == {e["id"] for e in endpoints},
            "Compose bridge identity or membership changed")


def net_command(fd, *args):
    return command(NSENTER, f"--net=/proc/self/fd/{fd}", "--", IP, *args, fds=(fd,))


def interface(fd, name):
    return next((item for item in json.loads(net_command(fd, "-j", "-d", "link", "show"))
                 if item["ifname"] == name), None)


def peer_nsid(local_fd, peer_fd):
    """Resolve the pinned peer FD to its NSID as seen from the local namespace."""
    # Linux UAPI: RTM_GETNSID=90, RTM_NEWNSID=88, NETNSA_FD=3, NETNSA_NSID=1.
    header = struct.Struct("=IHHII")
    attribute = struct.Struct("=HH")
    request = header.pack(28, 90, 1, 1, 0)
    request += struct.pack("=BxxxHHi", socket.AF_UNSPEC, 8, 3, peer_fd)

    original = os.open("/proc/self/ns/net", os.O_RDONLY)
    try:
        os.setns(local_fd, os.CLONE_NEWNET)
        try:
            route = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, socket.NETLINK_ROUTE)
        finally:
            os.setns(original, os.CLONE_NEWNET)
    finally:
        os.close(original)

    with route:
        route.settimeout(3)
        route.bind((0, 0))
        route.sendto(request, (0, 0))
        response, _, flags, sender = route.recvmsg(4096)
        require(sender == (0, 0) and not flags & socket.MSG_TRUNC
                and len(response) >= 20, "Invalid namespace response")
        length, msg_type, _, sequence, _ = header.unpack_from(response)
        require(length == len(response) and msg_type == 88 and sequence == 1,
                "Kernel did not resolve the pinned peer namespace")

        ids = []
        offset = 20
        while offset < length:
            require(length - offset >= attribute.size, "Truncated namespace attribute")
            size, kind = attribute.unpack_from(response, offset)
            aligned = (size + 3) & ~3
            require(size >= attribute.size and offset + aligned <= length,
                    "Malformed namespace attribute")
            if kind == 1:
                require(size == 8, "Malformed namespace ID")
                ids.append(struct.unpack_from("=i", response, offset + 4)[0])
            offset += aligned
        require(len(ids) == 1 and ids[0] >= 0, "Peer namespace ID is indeterminate")
        return ids[0]


def verify_pair(interfaces, endpoints, pinned):
    if interfaces == [None, None]:
        return False
    require(all(interfaces), "Only one recorded veth endpoint is present")
    for index, (local, endpoint, peer) in enumerate(zip(interfaces, endpoints, reversed(endpoints))):
        require(local.get("linkinfo", {}).get("info_kind") == "veth"
                and local.get("ifindex") == endpoint["ifindex"]
                and local.get("link_index") == peer["ifindex"]
                and local.get("address") == endpoint["mac"],
                f"veth identity changed: {endpoint['ifname']}")
        link_nsid = local.get("link_netnsid")
        require(type(link_nsid) is int and link_nsid >= 0
                and link_nsid == peer_nsid(pinned[index], pinned[1 - index]),
                f"veth peer namespace is indeterminate or changed: {endpoint['ifname']}")
    return True


def ssh_identity(path, expected):
    try:
        stream = regular_file(path)
    except FileNotFoundError:
        return None
    with stream:
        info = os.fstat(stream.fileno())
        require(hashlib.file_digest(stream, "sha256").hexdigest() == expected,
                "SSH artifact hash changed")
    return (info.st_dev, info.st_ino)


def snapshot_matches(baseline):
    current = inventory()
    require(current == baseline, "Inventory differs: " + ", ".join(
        key for key in INVENTORY if current[key] != baseline[key]))
