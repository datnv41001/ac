"""Run 113: copy the evidence of the run into evidence/AD-60 under the label 113 after the token scan says clean, and write the
SHA-256 list of the tools of the run. No file holding the lock token is copied (the token is read from the run-begin record and
never printed). A log is copied redacted when it holds JWT-like strings (long tracebacks of the lab tests print fixture tokens).
Usage: r113_evidence.py <W> <token scan log>"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

W = Path(sys.argv[1])
E, L, T = W / "evidence" / "AD-60", W / "logs", W / "tmp"
scan = Path(sys.argv[2]).read_text(encoding="utf-8", errors="replace")
SM = re.search(r"files scanned (\d+) \| files holding the token (\d+) \[(.*?)\]\nSCAN (clean|DIRTY)", scan, re.S)
assert SM and SM.group(4) == "clean" and SM.group(2) == "1" and "AD-60t-run-begin.out" in SM.group(3), SM and SM.group(0)
begin = (L / "AD-60t-run-begin.out").read_text(encoding="utf-8").splitlines()
token = next(line[len("token="):] for line in begin if line.startswith("token="))
assert len(token) >= 16
facts = json.loads((E / "closing-facts-113.json").read_text(encoding="utf-8"))
assert facts["run"] == 113 and facts["provisional"] is False
LOGS = ["AD-60t-lock.txt", "AD-60t-pg-full-1.exit", "AD-60t-automation.log", "AD-60t-model-before.txt", "AD-60t-model-after.txt", "AD-60t-lab-versions.log",
        "AD-60t-journeys-lab-1.log", "AD-60t-journey-billing-probe.log"] + [f"AD-60t-journeys-shard-{n}-1.log" for n in (1, 2, 3, 4)]
for n in (1, 2, 3, 4):
    LOGS.append(f"AD-60t-journeys-shard-{n}-1.log")
LOGS = sorted(set(LOGS)) + ["AD-60t-write.out", "AD-60t-docshape.out", "AD-60t-backup.log", "AD-60t-release.log"]
TMP = ["r113-dry-final.out", "r113-read-w.txt", "r113-read-full.txt", "r113_preview.txt", "r113-prewrite.out", "r113-spans.txt", "r113-rowsay.txt", "r113-floor-rows.txt",
       "r113-pg-row-w.txt", "r113-lab-kiemthu-w.txt", "r113-full-collected.txt", "r113-journey-collected.txt", "r113-journey-counts.txt", "r113-shards.txt", "r113-server-files-collect.txt",
       "r113-journey-excluded.txt", "r113-ledger-read.txt", "r113-agent-meta.json", "r113-helper-meta.json", "r113-remarks.json", "r113-ledger-w.txt", "r113-state.txt", "r113-state2.txt",
       "r113-commit-msg-records.txt", "r113-release-title.txt"] + [f"r113-shard-{n}.txt" for n in (1, 2, 3, 4)] + sorted(p.name for p in T.glob("r113-dry-p*.out"))
REDACTED, copied = [], 0
JWT = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")
for name in sorted(set(LOGS)):
    path = L / name
    if not path.exists():
        continue
    raw = path.read_bytes().decode("utf-8", errors="replace")
    assert token not in raw and token not in raw.replace("\r", ""), f"the token is inside {name}"
    if path.name == "AD-60t-release.log":
        raw = "".join(line + "\n" for line in raw.replace("\r\n", "\n").split("\n") if "token=" not in line)
    hits = JWT.findall(raw)
    if hits:
        raw = JWT.sub("<redacted-fixture-token>", raw)
        REDACTED.append((name, len(hits)))
    target = E / (Path(name).stem.replace("AD-60t-", "") + "-113" + Path(name).suffix)
    target.write_text(raw.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
    copied += 1
for name in sorted(set(TMP)):
    path = T / name
    if not path.exists():
        continue
    raw = path.read_bytes().decode("utf-8", errors="replace")
    assert token not in raw, f"the token is inside {name}"
    (E / (Path(name).stem.replace("r113-", "") + "-113" + Path(name).suffix)).write_text(raw.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
    copied += 1
tools = sorted(p for p in T.glob("r113*") if p.suffix in (".py", ".sh") and p.is_file())
(E / "tools-113-sha256.txt").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in tools), encoding="utf-8", newline="\n")
print(f"evidence copied: {copied} files with the label 113; redacted logs (JWT-like strings replaced): {REDACTED}; tools hashed: {len(tools)}; token found in none of them")
