#!/usr/bin/python3
"""Root-owned local supervisor for the approved lab lifecycle."""
import contextlib
from datetime import date, datetime, timezone
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import socket
import stat
import struct
import sys
import time

ROOT = Path("/usr/local/lib/jc-edgelink-sre")
LOCK = Path("/usr/local/jc-edgelink-d07-locks/jc-edgelink-sre.lock")
SOCKET, STATE = ROOT / "control.sock", ROOT / "active"
ACTIONS = {"lab-up", "lab-status", "lab-test", "lab-down"}
INPUTS = {
    "compose.yaml", "topology.clab.yml", "plan.json", "containerlab",
    "configs/frr/daemons", "configs/frr/vtysh.conf", "configs/frr/r1.conf",
    "configs/frr/r2.conf", "configs/frr/r3.conf",
    "d07.py", "support.py", "topology.py", "isolation.py", "preflight.py", "lifecycle.py",
}


class StartupRolledBack(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise ValueError(message)


def protected(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    require(kind(info.st_mode) and info.st_uid == info.st_gid == 0
            and not info.st_mode & 0o022 and (directory or info.st_nlink == 1),
            f"Unsafe protected path: {path}")
    return info


def verify_inputs():
    for directory in (ROOT, *ROOT.parents):
        protected(directory, directory=True)
    require(stat.S_IMODE(ROOT.stat().st_mode) == 0o700, "Lifecycle root must be 0700")
    sums = ROOT / "SHA256SUMS"
    protected(sums)
    entries = {}
    for line in sums.read_text().splitlines():
        require(re.fullmatch(r"[0-9a-f]{64}  [a-zA-Z0-9._/-]+", line), "Malformed checksum entry")
        digest, name = line.split("  ", 1)
        require(name in INPUTS and name not in entries, "Unexpected or duplicate input")
        entries[name] = digest
    require(entries.keys() == INPUTS, "Incomplete protected checksum manifest")
    for name, digest in entries.items():
        path = ROOT / name
        for directory in path.parents:
            protected(directory, directory=True)
        protected(path)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f"Protected input changed: {name}")


def owner(uid):
    path = ROOT / "authorization.json"
    protected(path)
    approval = json.loads(path.read_text())
    require(uid > 0 and uid == approval["operator_uid"], "Operator not authorized for this lab")
    return approval


def accept(approval):
    today = date.today()
    require(approval["scope"] == "jc-edgelink-sre lifecycle without dynamic routing"
            and date.fromisoformat(approval["approved_on"]) <= today
            < date.fromisoformat(approval["expires_on"]) <= preflight.RISK_LIMIT
            and approval["risk_reviewed"] is True, "Operational or risk authorization expired or absent")


def verify_lock(fd):
    info = os.fstat(fd)
    require(os.path.samestat(info, protected(LOCK)) and stat.S_IMODE(info.st_mode) == 0o600,
            "Lifecycle lock identity changed")


def claim():
    for directory in LOCK.parents:
        protected(directory, directory=True)
    protected(LOCK)
    fd = os.open(LOCK, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        verify_lock(fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BaseException:
        os.close(fd)
        raise
    return fd


def phase():
    return topo.load("phase.json")["phase"] if (STATE / "phase.json").exists() else "baseline"


def advance(value):
    support.save("phase.json", {"phase": value}, replace=True)


def compose(*args):
    return d.command(*preflight.COMPOSE, "-f", str(ROOT / "compose.yaml"), *args)


def clab(action, *flags):
    return d.command(str(ROOT / "containerlab"), action, "-t",
                     str(ROOT / "topology.clab.yml"), *flags)


def image_up():
    digest, config = support.FRR_MANIFEST, support.FRR_CONFIG
    existing = next((ref for ref in (digest, config) if preflight.image_present(ref)), None)
    if existing:
        support.approved_image(existing, digest, config)
    else:
        support.archive_identity()
    support.save("image-intent.json", {"imported": existing is None})
    if not existing:
        print(d.docker("image", "load", "--platform", "linux/amd64", "-i", str(ROOT / "frr.oci.tar")))
    d.docker("image", "tag", existing or digest, topo.TAG)
    topo.images()


def image_down():
    if not (STATE / "image-intent.json").exists():
        return
    baseline = topo.load("baseline.json")["docker"]["images"]
    imported = topo.load("image-intent.json")["imported"]
    digest, config = support.FRR_MANIFEST, support.FRR_CONFIG
    repo, tag = topo.TAG.rsplit(":", 1)
    rows = [line.split() for line in d.inventory()["images"]]
    tagged = any(parts[:2] == [repo, tag] for parts in rows)
    present = next((ref for ref in (digest, config) if preflight.image_present(ref)), None)
    if tagged:
        require(not any(line.split()[:2] == [repo, tag] for line in baseline),
                "FRR alias predates this run")
        ident = support.approved_image(topo.TAG, digest, config)
    elif present:
        ident = support.approved_image(present, digest, config)
    else:
        return
    if imported:
        require(not any(line.split()[-1] in {ident, digest, config} for line in baseline),
                "Refusing removal of baseline FRR image")
        allowed = ([repo, tag], ["<none>", "<none>"])
        require(all(parts[:2] in allowed for parts in rows if parts[-1] == ident)
                and not d.docker("ps", "-aq", "--filter", "ancestor=" + ident).strip(),
                "Imported FRR image has another reference or consumer")
    if tagged:
        d.docker("image", "rm", topo.TAG)
    if imported and preflight.image_present(ident):
        d.docker("image", "rm", ident)


def compose_ownership():
    nodes = {}
    for role, node in topo.NODES.items():
        ids = d.docker("ps", "-aq", "--no-trunc", "--filter", f"name=^/{node['name']}$").split()
        if ids:
            require(len(ids) == 1, "Ambiguous container name")
            x = topo.inspect("container", ids[0])
            labels = x["Config"]["Labels"]
            require(x["Name"] == "/" + node["name"] and
                    labels.get("com.docker.compose.project") == topo.PROJECT and
                    labels.get("com.docker.compose.service") == role, "Foreign cleanup endpoint")
            nodes[role] = {"id": x["Id"], "pid": x["State"]["Pid"], "image": x["Image"]}
    names = d.docker("network", "ls", "--filter", f"name=^{topo.BRIDGE}$",
                     "--format", "{{.Name}}").splitlines()
    bridge = None
    if names:
        require(names == [topo.BRIDGE], "Ambiguous bridge name")
        x = topo.inspect("network", topo.BRIDGE)
        require(x["Internal"] and x["Labels"].get("com.docker.compose.project") == topo.PROJECT
                and set(x["Containers"]) <= {v["id"] for v in nodes.values()}, "Foreign bridge or member")
        bridge = x["Id"]
    tagged_nodes = set(d.docker("ps", "-aq", "--no-trunc", "--filter",
                                f"label=com.docker.compose.project={topo.PROJECT}").split())
    tagged_networks = d.docker("network", "ls", "--filter",
        f"label=com.docker.compose.project={topo.PROJECT}", "--format", "{{.Name}}").splitlines()
    require(tagged_nodes == {node["id"] for node in nodes.values()} and tagged_networks == names,
            "Unexpected Compose project resource; refusing project-wide operations")
    return {"nodes": nodes, "bridge": bridge}


def finish_compose_down():
    proof = topo.load("down-proof.json")
    live = compose_ownership()
    require(live["bridge"] in (None, proof["bridge"]), "Bridge changed during recovery")
    for role, node in live["nodes"].items():
        saved = proof["nodes"].get(role)
        require(saved and node["id"] == saved["id"] and node["image"] == saved["image"]
                and node["pid"] in (0, saved["pid"]), "Container changed during recovery")
    require(not os.path.lexists(topo.SSH) and not (ROOT / f"clab-{topo.PROJECT}").exists(),
            "Link-layer host artifacts reappeared before Compose down")
    if live["nodes"] or live["bridge"]:
        print(compose("down"))
    advance("compose-down")


def down():
    if not (STATE / "baseline.json").exists():
        require(not list(STATE.iterdir()), "Incomplete baseline; preserve state for review")
        STATE.rmdir()
        return
    current = phase()
    if current not in ("compose-down", "image-down"):
        if current != "compose-down-intent":
            if (STATE / "pre-attach.json").exists():
                if not (STATE / "manifest.json").exists():
                    topo.capture(partial=True)
                manifest = topo.load("manifest.json")
                state = topo.current_state(manifest)
                with contextlib.ExitStack() as stack:
                    fds, _ = topo.pin_state(state, stack, manifest["stamps"])
                    topo.assert_all_pairs(manifest, fds, allow_absent=True)
                    if (STATE / "cut-intent.json").exists():
                        isolation.restore_link(manifest, fds)
                ssh = manifest["ssh"]
                if ssh is None:
                    require(not os.path.lexists(topo.SSH), "Undocumented SSH artifact")
                else:
                    seen = d.ssh_identity(topo.SSH, ssh["sha256"])
                    require(seen is None or list(seen) == ssh["identity"], "SSH inode changed")
                advance("destroying")
                print(clab("destroy", "--cleanup", "--keep-mgmt-net"))
                topo.clean()
                topo.postclean()
            elif current in ("creating", "starting", "nodes"):
                topo.unattached()
            else:
                require(compose_ownership() == {"nodes": {}, "bridge": None},
                        "Unexpected pre-creation resources")
            support.save("down-proof.json", compose_ownership(), replace=True)
            advance("compose-down-intent")
        finish_compose_down()
    if phase() != "image-down":
        image_down()
        advance("image-down")
    topo.final()


def up(approval):
    accept(approval)
    if STATE.exists():
        require(phase() == "ready", "Incomplete lifecycle; inspect status and use guarded lab-down")
        lab_status(require_ready=True)
        return
    preflight.check(ROOT, ROOT / "containerlab", ROOT / "frr.oci.tar")
    STATE.mkdir(mode=0o700)
    try:
        topo.baseline()
        advance("baseline")
        image_up()
        advance("creating")
        print(compose("create", "--pull", "never", "--no-build"))
        advance("starting")
        print(compose("start"))
        advance("nodes")
        state = topo.node_state()
        with contextlib.ExitStack() as stack:
            fds, _ = topo.pin_state(state, stack)
            topo.effective(state, fds, after_links=False)
        topo.attach_record()
        advance("attaching")
        print(clab("deploy", "--skip-post-deploy", "--skip-labdir-acl"))
        topo.capture()
        advance("addressing")
        topo.assign()
        manifest = topo.load("manifest.json")
        state = topo.current_state(manifest)
        with contextlib.ExitStack() as stack:
            fds, _ = topo.pin_state(state, stack, manifest["stamps"])
            isolation.observe(manifest, state, fds)
        advance("ready")
    except Exception as original:
        print(f"Startup failed: {original}")
        try:
            down()
        except Exception as cleanup:
            raise ValueError(f"Protected rollback stopped; state retained: {cleanup}") from original
        raise StartupRolledBack("Startup failed; guarded rollback completed") from original


def lab_status(require_ready=False):
    if not STATE.exists():
        require(compose_ownership() == {"nodes": {}, "bridge": None},
                "Lab-named resources have no protected state")
        print("Lab is down.")
        return
    current = phase()
    print(f"Lifecycle phase: {current}")
    if not (STATE / "manifest.json").exists() or current in (
            "compose-down-intent", "compose-down", "image-down"):
        for role, node in compose_ownership()["nodes"].items():
            print(f"{role}: {node['id'][:12]}, PID {node['pid']}")
        print("Full control checks require an intact active topology.")
        return
    manifest = topo.load("manifest.json")
    state = topo.current_state(manifest)
    with contextlib.ExitStack() as stack:
        fds, _ = topo.pin_state(state, stack, manifest["stamps"])
        links = topo.assert_all_pairs(manifest, fds, allow_absent=True)
        for pair in links:
            for e in pair:
                row = d.interface(fds[e["name"]], e["ifname"])
                print(f"{e['name']}:{e['ifname']} up={'UP' in row['flags']} "
                      f"carrier={'LOWER_UP' in row['flags']} "
                      f"IPv4={','.join(sorted(topo.addresses(fds[e['name']], e['ifname'])))}")
        if current == "ready" and len(links) == 6 and not (STATE / "cut-intent.json").exists():
            isolation.observe(manifest, state, fds)
        else:
            require(not require_ready, "Active topology is not ready")
            print("WARN unfinished recovery or link change; do not use lab-test")


def lab_test(approval):
    accept(approval)
    require(STATE.exists() and phase() == "ready"
            and not (STATE / "cut-intent.json").exists(), "Test requires a ready lifecycle")
    manifest = topo.load("manifest.json")
    state = topo.current_state(manifest)
    with contextlib.ExitStack() as stack:
        fds, _ = topo.pin_state(state, stack, manifest["stamps"])
        bridge = isolation.observe(manifest, state, fds)
        topo.direct(manifest, fds)
        isolation.boundary(manifest, state, fds, bridge)
        isolation.cut(manifest, state, fds)


def archive_state():
    history = ROOT / "history"
    history.mkdir(mode=0o700, exist_ok=True)
    protected(history, directory=True)
    destination = history / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    STATE.rename(destination)
    print(f"Protected evidence retained at {destination}")


def dispatch(action, approval):
    if action == "lab-up":
        up(approval)
    elif action == "lab-status":
        lab_status()
    elif action == "lab-test":
        lab_test(approval)
    elif STATE.exists():
        down()
    else:
        lab_status()


def receive(conn, limit):
    with conn.makefile("rb") as stream:
        data = stream.readline(limit + 1)
    require(data and len(data) <= limit and data.endswith(b"\n"), "Invalid supervisor message")
    return json.loads(data)


def serve(fd, uid):
    verify_lock(fd)
    recovering = STATE.exists()
    d.WORKER_LOCK = (fd, LOCK)
    if os.path.lexists(SOCKET):
        meta = SOCKET.lstat()
        require(stat.S_ISSOCK(meta.st_mode) and meta.st_uid == 0, "Unexpected supervisor socket")
        SOCKET.unlink()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(str(SOCKET))
        SOCKET.chmod(0o600)
        server.listen(1)
        server.settimeout(15)
        try:
            while True:
                try:
                    conn, _ = server.accept()
                except TimeoutError:
                    if not STATE.exists():
                        return
                    continue
                with conn:
                    conn.settimeout(5)
                    _, peer_uid, _ = struct.unpack("=3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
                    if peer_uid != 0:
                        continue
                    try:
                        request = receive(conn, 1024)
                        action = request["action"]
                        require(action in ACTIONS and request["operator"] == uid,
                                "Unauthorized supervisor request")
                    except (ValueError, OSError, KeyError, TypeError):
                        continue
                    buffer = io.StringIO()
                    code = 0
                    archive = False
                    with contextlib.redirect_stdout(buffer):
                        try:
                            verify_lock(fd)
                            verify_inputs()
                            if STATE.exists():
                                protected(STATE, directory=True)
                            require(not recovering or action in ("lab-status", "lab-down"),
                                    "Recovered supervisor permits inspection and guarded teardown only")
                            dispatch(action, owner(uid))
                        except StartupRolledBack as exc:
                            code = 1
                            archive = STATE.exists()
                            print(f"Lifecycle stopped: {exc}")
                        except Exception as exc:
                            code = 1
                            print(f"Lifecycle stopped: {exc}")
                        if STATE.exists():
                            verify_lock(fd)
                            protected(STATE, directory=True)
                            log_path = STATE / "actions.log"
                            if os.path.lexists(log_path):
                                protected(log_path)
                            with log_path.open("a") as log:
                                log.write(f"{datetime.now(timezone.utc).isoformat()} {action} status={code}\n")
                                log.write(buffer.getvalue())
                            if (action == "lab-down" and code == 0) or archive:
                                archive_state()
                    try:
                        conn.sendall(json.dumps({"code": code, "output": buffer.getvalue()}).encode() + b"\n")
                    except OSError:
                        pass  # Keep protected evidence after a disconnected client.
                    if not STATE.exists():
                        return
        finally:
            SOCKET.unlink(missing_ok=True)


def connect():
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        client.connect(str(SOCKET))
    except (FileNotFoundError, ConnectionRefusedError):
        client.close()
        return None
    return client


def main():
    require(len(sys.argv) == 2 and sys.argv[1] in ACTIONS, "Expected one approved lifecycle action")
    require(os.geteuid() == 0 and sys.stdin.isatty(), "Use the Project Owner's interactive sudo terminal")
    require(Path(__file__).resolve() == ROOT / "lifecycle.py", "Use the reviewed root-owned copy")
    os.umask(0o077)
    verify_inputs()
    uid = int(os.environ.get("SUDO_UID", "-1"))
    owner(uid)
    # Isolated Python imports project modules only from the verified root copy.
    sys.path.insert(0, str(ROOT))
    global preflight, topo, isolation, support, d
    import preflight
    import topology as topo
    import isolation
    import support
    d = support.d

    client = connect()
    if client is None:
        fd = claim()
        try:
            if os.fork() == 0:
                try:
                    os.setsid()
                    with open("/dev/null", "r+b") as devnull:
                        for descriptor in (0, 1, 2):
                            os.dup2(devnull.fileno(), descriptor)
                    serve(fd, uid)
                finally:
                    os._exit(0)
        finally:
            os.close(fd)
        for _ in range(30):
            client = connect()
            if client is not None:
                break
            time.sleep(0.1)
        require(client is not None, "Protected supervisor did not open its socket")
    with client:
        client.settimeout(900)
        client.sendall(json.dumps({"action": sys.argv[1], "operator": uid}).encode() + b"\n")
        result = receive(client, 1024 * 1024)
    print(result["output"], end="")
    return result["code"]


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, TypeError, KeyError) as exc:
        sys.exit(f"Lifecycle stopped: {exc}")
