"""Host sampler plus independent watchdog. The client receives a read-only lease for admission."""

import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

GIB = 1024**3
MAX_GAP = 3.0
CPU_WINDOW = 15.0


def write(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value), encoding="utf-8")
    temp.replace(path)


def process_generation(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    if fields[0] in {"Z", "X"}:
        raise ValueError("engine_dead")
    return int(fields[19])


def sample(lab, pid, generation):
    if process_generation(pid) != generation:
        raise ValueError("engine_generation")
    mem = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    status = dict(line.split(":", 1) for line in Path(f"/proc/{pid}/status").read_text().splitlines() if ":" in line)
    ticks = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    if process_generation(pid) != generation:
        raise ValueError("engine_generation")
    volumes = {
        key: shutil.disk_usage(path).free
        for key, path in {"lab": lab, "workspace": os.environ["GITHUB_WORKSPACE"], "docker": (lab / "docker-root").read_text().strip()}.items()
    }
    return dict(
        monotonic=time.monotonic(),
        utc=time.time(),
        available_kib=int(mem["MemAvailable"].split()[0]),
        disk_free=min(volumes.values()),
        volumes=volumes,
        engine_rss_kib=int(status["VmRSS"].split()[0]),
        cpu_ticks=ticks,
        engine_pid=pid,
        engine_generation=generation,
        observer_pid=os.getpid(),
    )


def assess(row, prev, high_since):
    if set(row["volumes"]) != {"lab", "workspace", "docker"} or min(row["volumes"].values()) != row["disk_free"]:
        raise ValueError("volume_sample")
    if row["available_kib"] < 2 * GIB // 1024 or row["disk_free"] < 4 * GIB:
        raise ValueError("ram_or_disk_floor")
    if row["engine_rss_kib"] <= 0 or len(row["cpu_ticks"]) != 8:
        raise ValueError("required_sample_missing")
    if prev is None:
        return None
    dt = row["monotonic"] - prev["monotonic"]
    if not 0 < dt <= MAX_GAP:
        raise ValueError("sample_gap")
    delta = [a - b for a, b in zip(row["cpu_ticks"], prev["cpu_ticks"], strict=True)]
    if min(delta) < 0 or sum(delta) <= 0:
        raise ValueError("invalid_cpu_sample")
    busy = 1 - (delta[3] + delta[4]) / sum(delta)
    row["host_busy_fraction"] = busy
    if busy <= 0.95:
        return None
    since = prev["monotonic"] if high_since is None else high_since
    if row["monotonic"] - since >= CPU_WINDOW:
        raise ValueError("host_cpu_saturated")
    return since


def observe(lab, pid, generation):
    control = lab / "control"
    prev = high = None
    try:
        with (lab / "out/resources.jsonl").open("x", buffering=1) as f:
            seq = 0
            while True:
                row = sample(lab, pid, generation)
                seq += 1
                row["sequence"] = seq
                try:
                    high = assess(row, prev, high)
                finally:
                    print(json.dumps(row), file=f)
                write(control / "beat.json", row)
                prev = row
                time.sleep(1)
    except Exception as exc:
        write(control / "stop.json", {"reason": str(exc)[:140], "monotonic": time.monotonic()})
        raise


def admit(control, now=None):
    if (control / "stop.json").exists():
        raise ValueError("observer_stop")
    row = json.loads((control / "beat.json").read_bytes())
    age = (time.monotonic() if now is None else now) - row["monotonic"]
    if not math.isfinite(age) or not 0 <= age <= MAX_GAP or row["sequence"] < 3:
        raise ValueError("heartbeat_or_preflight")
    assess(row, None, None)
    return row


def watch(lab, observer, client, engine_pid, generation, start_client, deadline):
    """Start only after three samples. On exception the caller tears down both recorded IDs."""
    started = time.monotonic()
    while time.monotonic() < deadline:
        if observer.poll() is not None:
            raise ValueError("observer_exit")
        if process_generation(engine_pid) != generation:
            raise ValueError("engine_identity_changed")
        control = lab / "control"
        if (control / "stop.json").exists():
            raise ValueError("resource_stop")
        if client is None and time.monotonic() - started < 8:
            path = control / "beat.json"
            if not path.exists() or json.loads(path.read_bytes())["sequence"] < 3:
                time.sleep(0.15)
                continue
        row = admit(control)
        if (row["observer_pid"], row["engine_pid"], row["engine_generation"]) != (observer.pid, engine_pid, generation):
            raise ValueError("observer_or_engine_identity")
        if client is None:
            client = start_client()
        if client.poll() is not None:
            if client.returncode:
                raise ValueError("client_exit")
            return
        time.sleep(0.15)
    raise TimeoutError("cleanup_reserve")


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=8).strip()


def resource(lab, role):
    cid = (lab / (role + ".cid")).read_text().strip()
    if not re.fullmatch(r"[0-9a-f]{64}", cid):
        raise ValueError("invalid_container_id")
    expected = os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"] + "-" + role
    fmt = '{{.Id}} {{index .Config.Labels "amc.mi04.owner"}}'
    if docker("inspect", "-f", fmt, cid) != cid + " " + expected:
        raise ValueError("foreign_resource")
    return cid


def supervise(lab, deadline):
    engine = resource(lab, "engine")
    client = resource(lab, "client")
    pid = int(docker("inspect", "-f", "{{.State.Pid}}", engine))
    generation = process_generation(pid)
    sampler = subprocess.Popen([sys.executable, __file__, "observe", str(lab), str(pid), str(generation)])
    try:
        watch(lab, sampler, None, pid, generation, lambda: subprocess.Popen(["docker", "start", "-a", client]), deadline)
        if docker("inspect", "-f", "{{.State.ExitCode}}", client) != "0":
            raise ValueError("container_exit")
    except BaseException as exc:
        write(lab / "out/observer-stop.json", {"reason": str(exc)[:140], "monotonic": time.monotonic()})
        # Stop generation and issuance immediately. Cleanup then verifies removal and ownership again.
        for role in ("engine", "client"):
            cid = resource(lab, role)
            if docker("inspect", "-f", "{{.State.Running}}", cid) == "true":
                docker("kill", cid)
        raise
    finally:
        sampler.terminate()
        sampler.wait(timeout=3)
        for name in ("stop", "beat"):
            path = lab / "control" / (name + ".json")
            if path.exists():
                shutil.copyfile(path, lab / "out" / ("observer-" + name + "-last.json"))


def cleanup(lab):
    result = {"removed": {}, "live": os.environ["LIVE"]}
    try:
        for role in ("client", "engine", "prep"):
            if not (lab / (role + ".cid")).exists():
                # A missing cidfile cannot authorize deletion. Detect a stranded labeled resource.
                label = os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"] + "-" + role
                if docker("ps", "-aq", "--filter", "label=amc.mi04.owner=" + label):
                    raise ValueError("missing_owned_cidfile")
                continue
            cid = resource(lab, role)
            state = json.loads(docker("inspect", "-f", "{{json .State}}", cid))
            write(lab / "out" / (role + "-state.json"), {k: state[k] for k in ("OOMKilled", "Running", "ExitCode")})
            docker("rm", "-f", cid)
            if cid in docker("ps", "-aq", "--no-trunc").splitlines():
                raise ValueError("removal_unverified")
            result["removed"][role] = cid
        deps = lab / "deps"
        if deps.exists():
            st = deps.lstat()
            if deps.is_symlink() or f"{st.st_dev}:{st.st_ino}" != (lab / "deps.identity").read_text().strip():
                raise ValueError("foreign_dependency_directory")
            shutil.rmtree(deps)
        result["dependencies_removed"] = not deps.exists()
        names = ["model"] if os.environ.get("AMC_MATCHED_ARM") != "B" else ["model", "model-2"]
        for name in names:
            weights = lab / (name + ".gguf")
            if weights.exists() or weights.is_symlink():
                st = weights.lstat()
                if weights.is_symlink() or f"{st.st_dev}:{st.st_ino}" != (lab / (name + ".identity")).read_text().strip():
                    raise ValueError("foreign_weights_file")
                weights.unlink()
        result.update(lab_containers_removed=True, weights_removed=all(not (lab / (n + ".gguf")).exists() for n in names))
    finally:
        write(lab / "out/cleanup.json", result)


if __name__ == "__main__":
    action, lab = sys.argv[1], Path(sys.argv[2])
    if action == "observe":
        observe(lab, int(sys.argv[3]), int(sys.argv[4]))
    elif action == "supervise":
        supervise(lab, float(sys.argv[3]))
    elif action == "cleanup":
        cleanup(lab)
