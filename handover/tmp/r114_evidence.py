"""Run 114: copy the evidence of the run into evidence/AD-60 under the label 114 after the token scan says clean, and write the
SHA-256 list of the tools of the run. No file holding the lock token is copied (the token is read from the run-begin record and
never printed). A log is copied redacted when it holds JWT-like strings.
Usage: r114_evidence.py <W> <token scan log>"""
import hashlib
import json
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
E, L, T = W / "evidence" / "AD-60", W / "logs", W / "tmp"
scan = Path(sys.argv[2]).read_text(encoding="utf-8", errors="replace")
SM = re.search(r"files scanned (\d+) \| files holding the token (\d+) \[(.*?)\]\nSCAN (clean|DIRTY)", scan, re.S)
assert SM and SM.group(4) == "clean" and SM.group(2) == "1" and "AD-60u-run-begin.out" in SM.group(3), SM and SM.group(0)
begin = (L / "AD-60u-run-begin.out").read_text(encoding="utf-8").splitlines()
token = next(line[len("token="):] for line in begin if line.startswith("token="))
assert len(token) >= 16
facts = json.loads((E / "closing-facts-114.json").read_text(encoding="utf-8"))
assert facts["run"] == 114 and facts["items"]["done"] == 25 and facts["counters_after"] == [114, 112, 2, 27, 7, 15]
LOGS = ["AD-60u-lock.txt", "AD-60u-automation.log", "AD-60u-model-before.txt", "AD-60u-model-after.txt", "AD-60u-write.out", "AD-60u-docshape.out",
        "AD-60u-docshape-doc.out", "AD-60u-backup.log", "AD-60u-release.log", "AD-60u-dry-1.out"]
for path in sorted(L.glob("AD-60u-*.log")) + sorted(L.glob("AD-60u-*.out")):
    if path.name not in LOGS and "run-begin" not in path.name and "model-before.out" not in path.name and "model-after.out" not in path.name:
        LOGS.append(path.name)
TMP = sorted(p.name for p in T.iterdir() if p.is_file() and p.name.startswith("r114") and p.suffix in (".txt", ".out", ".json", ".md"))
REDACTED, copied, missing = [], 0, []
JWT = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")


def clean(raw, name):
    assert token not in raw and token not in raw.replace("\r", ""), f"the token is inside {name}"
    if name == "AD-60u-release.log":
        raw = "".join(line + "\n" for line in raw.replace("\r\n", "\n").split("\n") if "token=" not in line)
    hits = JWT.findall(raw)
    if hits:
        raw = JWT.sub("<redacted-fixture-token>", raw)
        REDACTED.append((name, len(hits)))
    return raw.replace("\r\n", "\n")


for name in sorted(set(LOGS)):
    path = L / name
    if not path.exists():
        missing.append(name)
        continue
    target = E / (Path(name).stem.replace("AD-60u-", "") + "-114" + Path(name).suffix)
    target.write_text(clean(path.read_bytes().decode("utf-8", errors="replace"), name), encoding="utf-8", newline="\n")
    copied += 1
for name in TMP:
    path = T / name
    if path.name in ("r114-dry1-err.txt", "r114-write-err.txt") and path.stat().st_size == 0:
        continue
    target = E / (re.sub(r"^r114[-_]", "", path.stem).replace("-rehearsal", "").replace("_", "-") + "-114" + path.suffix)
    if target.exists():
        target = E / (target.stem + "-x" + path.suffix)
    target.write_text(clean(path.read_bytes().decode("utf-8", errors="replace"), name), encoding="utf-8", newline="\n")
    copied += 1
tools = sorted(p for p in T.glob("r114*") if p.suffix in (".py", ".sh") and p.is_file())
(E / "tools-114-sha256.txt").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in tools), encoding="utf-8", newline="\n")
print(f"evidence copied: {copied} files with the label 114 (logs {len(set(LOGS)) - len(missing)}, tmp {len(TMP)}); missing logs {missing}; redacted (JWT-like strings replaced): {REDACTED}; tools hashed: {len(tools)}; token found in none of them")
