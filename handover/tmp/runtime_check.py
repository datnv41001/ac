"""Print whether the checked-out runtime is an approved one. Read-only; run from anywhere."""

import json
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(repo))
sys.stdout.reconfigure(encoding="utf-8")

from migrations.runtime_bundle import approved_adapter_digests, runtime_identity, runtime_fingerprint, reviewed_runtime  # noqa: E402

identity = runtime_identity()
pins = dict(
    line.strip().split("==")
    for line in (repo / "requirements-registry.txt").read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith("#")
)
fingerprint = runtime_fingerprint()
lock = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))
entry = lock["fingerprints"].get(fingerprint)

handoff = (repo / "HANDOFF.md").read_text(encoding="utf-8")
# HANDOFF.md lists the interpreter as "3.12.16" while the lock file says "cpython-3.12.16".
short = identity["python"].removeprefix("cpython-")
rows = re.findall(r"^\|\s*(" + re.escape(short) + r")\s*\|\s*`([0-9a-f]{64})`\s*\|", handoff, re.MULTILINE)
print("HANDOFF rows for this interpreter:", len(rows))
recorded = rows[0][1] if len(rows) == 1 else None

print("python                  :", identity["python"])
print("packages equal to pins  :", identity["packages"] == pins, "(%d pins)" % len(pins))
print("computed fingerprint    :", fingerprint)
print("present in lock file    :", entry is not None, "| lock python:", entry and entry["python"], "| approved adapters:", entry and len(entry["adapters"]))
print("reviewed_runtime()      :", reviewed_runtime(), "| approved adapter digests:", len(approved_adapter_digests()))
print("HANDOFF.md row          :", identity["python"], "->", recorded)
print("HANDOFF row matches     :", recorded == fingerprint)
sys.exit(0 if entry is not None and reviewed_runtime() and identity["packages"] == pins and recorded == fingerprint else 1)
