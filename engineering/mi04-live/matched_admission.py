"""Host-only resource admission before downloading either study arm."""

import json
import os
from pathlib import Path
import shutil
import sys

GIB = 1024**3


def admit(available, free):
    if available < 13 * GIB or set(free) != {"lab", "workspace", "docker"} or min(free.values()) < 12 * GIB:
        raise ValueError("matched_runner_capacity")


if __name__ == "__main__":
    lab = Path(sys.argv[1])
    mem = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    ram = int(mem["MemAvailable"].split()[0]) * 1024
    paths = {"lab": lab, "workspace": os.environ["GITHUB_WORKSPACE"], "docker": (lab / "docker-root").read_text().strip()}
    disk = {name: shutil.disk_usage(path).free for name, path in paths.items()}
    (lab / "out/matched-admission.json").write_text(json.dumps(dict(arm=os.environ["AMC_MATCHED_ARM"], ram_bytes=ram, disk_bytes=disk)))
    admit(ram, disk)
