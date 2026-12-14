"""Read-only prerequisites for the approved local topology."""
import argparse
from datetime import date
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil

import support

d = support.d
BINARY = "780bf9fb99197a2f37f636777232e2a72ad386b0430dac1c26d253cbd844fd49"
RISK_LIMIT = date(2027, 3, 13)
DOCKER_VERSION = "29.10.1"
COMPOSE_VERSION = "v5.8.0"
ALPINE = "docker.io/library/alpine@" + support.ALPINE_MANIFEST
FRR_ALIAS = "jc-edgelink-frr:approved-17f17419eec9"
BRIDGE_CIDRS = (ipaddress.ip_network("10.203.44.0/24"), ipaddress.ip_network("10.203.45.0/28"))
COMPOSE = (*d.DOCKER, "compose", "--env-file", "/dev/null")


def image_present(digest):
    return any(row.split()[-1] == digest for row in d.inventory()["images"])


def address_check():
    routes = json.loads(d.command(d.IP, "-j", "-4", "route", "show", "table", "all"))
    prefixes = [r["dst"] for r in routes if r.get("dst") not in ("default", None)]
    for ident in d.docker("network", "ls", "-q").split():
        network = json.loads(d.docker("network", "inspect", ident))[0]
        for cfg in network["IPAM"].get("Config") or []:
            if cfg.get("Subnet"):
                prefixes.append(cfg["Subnet"])
    nets = [ipaddress.ip_network(prefix, strict=False) for prefix in prefixes]
    for pool in BRIDGE_CIDRS:
        d.require(not any(pool.overlaps(n) for n in nets), f"Address overlap: {pool}")


def verify_binary(path):
    d.require(path and Path(path).is_file(), "Containerlab binary unavailable")
    with Path(path).open("rb") as stream:
        d.require(hashlib.file_digest(stream, "sha256").hexdigest() == BINARY,
                  "Containerlab is not the approved v0.83.0 binary")


def check(lab, binary, archive):
    d.require(hasattr(os, "setns") and hasattr(os, "CLONE_NEWNET"),
              "Linux Python with setns is required")
    os_release = dict(line.split("=", 1) for line in Path("/etc/os-release").read_text().splitlines()
                      if "=" in line and not line.startswith("#"))
    d.require(os_release.get("ID", "").strip('"') == "ubuntu"
              and os_release.get("VERSION_ID", "").strip('"') == "24.04"
              and os.uname().machine == "x86_64", "Expected Ubuntu 24.04 Linux amd64")
    d.require(date.today() < RISK_LIMIT, "RA-001 or residual CVE acceptance needs review")
    for path in ("/usr/bin/docker", "/usr/bin/nsenter", "/usr/sbin/ip", "/usr/bin/ss",
                 "/usr/bin/ping", "/usr/bin/setpriv", "/bin/bash", "/usr/sbin/iptables", "/usr/sbin/ip6tables",
                 "/usr/sbin/iptables-save", "/usr/sbin/ip6tables-save", "/usr/sbin/nft"):
        d.require(os.access(path, os.X_OK), f"Required tool unavailable: {path}")
    d.require(len(os.sched_getaffinity(0)) >= 2, "Fewer than two logical CPUs available")
    memory = re.search(r"^MemAvailable:\s+(\d+)\s+kB", Path("/proc/meminfo").read_text(), re.M)
    d.require(memory and int(memory[1]) >= 4 * 1024 * 1024, "Less than 4 GiB available RAM")
    info = json.loads(d.docker("info", "--format", "{{json .}}"))
    d.require(info["ServerVersion"] == DOCKER_VERSION, "Docker version requires review")
    d.require(d.command(*COMPOSE, "version", "--short").strip().lstrip("v")
              == COMPOSE_VERSION.lstrip("v"), "Compose version requires review")
    options = info["SecurityOptions"]
    d.require(any(v.startswith("name=apparmor") for v in options)
              and any(v.startswith("name=seccomp") for v in options),
              "Docker AppArmor or seccomp unavailable")
    for path in (lab, Path(info["DockerRootDir"])):
        # The Docker data directory may be traversable only by root.
        try:
            space = shutil.disk_usage(path)
        except PermissionError:
            if os.geteuid() == 0:
                raise
            print("WARN Docker storage free space awaits the protected preflight")
            continue
        d.require(space.free >= 5 * 1024**3, f"Less than 5 GiB free: {path}")
    d.require("--pdeathsig" in d.command("/usr/bin/setpriv", "--help"), "setpriv parent-death support unavailable")
    verify_binary(binary)
    d.command(*COMPOSE, "-f", str(lab / "compose.yaml"), "config", "--quiet")
    support.approved_image(ALPINE, support.ALPINE_MANIFEST)
    manifest, config = support.FRR_MANIFEST, support.FRR_CONFIG
    if image_present(manifest):
        support.approved_image(manifest, manifest, config)
    elif image_present(config):
        support.approved_image(config, manifest, config)
    else:
        d.require(archive is not None, "Supply the already verified local FRR OCI archive")
        support.archive_identity(archive if os.geteuid() != 0 else None)
    address_check()
    print("PASS prerequisites, image pins, CIDRs and acceptance deadline")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--containerlab", default=shutil.which("containerlab"))
    args = parser.parse_args()
    check(Path(__file__).resolve().parents[1], args.containerlab, args.archive)
    print("The Project Owner's protected operational authorization is checked by the supervisor.")


if __name__ == "__main__":
    import sys
    try:
        main()
    except (ValueError, OSError, d.subprocess.SubprocessError) as exc:
        sys.exit(f"Preflight stopped: {exc}")
