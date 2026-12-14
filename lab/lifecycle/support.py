#!/usr/bin/python3
"""Capture protected D07 evidence within the supervised lifecycle."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import tarfile

ROOT = Path("/usr/local/lib/jc-edgelink-sre")
STATE = ROOT / "active"
PROJECT = "jc-edgelink-sre"
SSH = Path(f"/etc/ssh/ssh_config.d/clab-{PROJECT}.conf")
spec = importlib.util.spec_from_file_location("d07_approved", Path(__file__).with_name("d07.py"))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def save(name, value, replace=False):
    target = STATE / name
    if not replace and os.path.lexists(target):
        raise FileExistsError(target)
    # The supervisor serializes writers. An interrupted write cannot replace a record.
    import tempfile
    fd, name = tempfile.mkstemp(dir=STATE, prefix=f".{target.name}.")
    try:
        with os.fdopen(fd, "w") as output:
            json.dump(value, output, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(name, target)
        directory = os.open(STATE, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.lexists(name):
            os.unlink(name)


FRR_MANIFEST = "sha256:17f17419eec91833e640fcec9cf2d41cc8b230d8de8ffd013b9dc7291fe64c25"
FRR_CONFIG = "sha256:330a7588cc99d58144d83290180646a47cf37f1fafc9eb8ed8188b24a9eea714"
FRR_ARCHIVE = "0e49eedb6150a2bd933f46abc84b24cf6f74adc1c3109a1a851a516fd47f7a64"
ALPINE_MANIFEST = "sha256:9a02d613f3a6d99870f9a9dd74a8cd2fe7cd1e61ff8d0b44381464e26b8b8d0d"


def archive_identity(path=None):
    if path is None:
        stream = d.regular_file(ROOT / "frr.oci.tar", private=True)
    else:
        stream = path.open("rb")
    with stream:
        d.require(hashlib.file_digest(stream, "sha256").hexdigest() == FRR_ARCHIVE,
                  "FRR archive hash differs")
        stream.seek(0)
        with tarfile.open(fileobj=stream) as archive:
            index = json.load(archive.extractfile("index.json"))
            d.require([item["digest"] for item in index["manifests"]] == [FRR_MANIFEST],
                      "Unexpected OCI manifest")
            for digest in (FRR_MANIFEST, FRR_CONFIG):
                data = archive.extractfile("blobs/sha256/" + digest[7:]).read()
                d.require(hashlib.sha256(data).hexdigest() == digest[7:],
                          "OCI blob hash differs")
                if digest == FRR_MANIFEST:
                    d.require(json.loads(data)["config"]["digest"] == FRR_CONFIG,
                              "Manifest references a different OCI config")


def approved_image(ref, manifest, config=None):
    data = json.loads(d.docker("image", "inspect", ref))[0]
    descriptor = (data.get("Descriptor") or {}).get("digest")
    d.require(descriptor == manifest and data["Os"] == "linux"
              and data["Architecture"] == "amd64", f"Unverified manifest: {ref}")
    # The containerd image store may expose the manifest as Docker Id.
    # Other stores may expose the independently verified config digest.
    d.require(data["Id"] in {manifest, config}, f"Unexpected Docker image ID: {ref}")
    return data["Id"]


def stable_rows(*args):
    rows = json.loads(d.command(d.IP, "-j", "-d", *args))
    for row in rows:
        for field in ("expires", "used", "age", "lastuse"):
            row.pop(field, None)
        for address in row.get("addr_info", []):
            for field in ("valid_life_time", "preferred_life_time"):
                address.pop(field, None)
    return sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))


def ssh_inventory():
    result = {}
    for entry in sorted(SSH.parent.iterdir()):
        info = entry.lstat()
        value = {"type": stat.S_IFMT(info.st_mode), "mode": stat.S_IMODE(info.st_mode),
                 "uid": info.st_uid, "gid": info.st_gid}
        if stat.S_ISREG(info.st_mode):
            with entry.open("rb") as stream:
                value["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
        elif stat.S_ISLNK(info.st_mode):
            value["target"] = os.readlink(entry)
            d.require(entry.resolve(strict=True).is_file(), "Unresolved SSH symlink")
            with entry.resolve(strict=True).open("rb") as stream:
                value["target_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
        else:
            raise ValueError(f"Unsupported SSH entry type: {entry}")
        result[entry.name] = value
    return result


def host():
    return {
        "links": stable_rows("link", "show"),
        "addresses": stable_rows("address", "show"),
        "ipv4_routes": stable_rows("-4", "route", "show", "table", "all"),
        "ipv6_routes": stable_rows("-6", "route", "show", "table", "all"),
        "ssh": ssh_inventory(),
        "hosts": hashlib.sha256(Path("/etc/hosts").read_bytes()).hexdigest(),
        "namespace_entries": sorted((p.name, os.readlink(p) if p.is_symlink()
                                     else p.stat().st_ino)
                                    for p in Path("/run/netns").glob("*")),
        "namespace_mounts": sorted(line.split()[4] for line in
                                   Path("/proc/self/mountinfo").read_text().splitlines()
                                   if " - nsfs " in line or "/netns/" in line.split()[4]),
    }
