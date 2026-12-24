"""Run 81: the measured facts of the run read from the logs, the sheet, the archive and the lock file. Read-only; nothing is typed by hand.
Usage: r81_facts.py <repo> <W> <out>"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
L = []
LOGS = ["quotes-red-sqlite", "quotes1-sqlite", "quotes2-sqlite", "quotes3-sqlite", "quotes4-sqlite", "quotes5-sqlite", "quotes6-sqlite",
        "quotes1-lab", "quotes2-lab", "quotes3-lab", "commercial-sqlite", "commercial-lab", "inventory", "ruff1", "ruff2", "ruff-final",
        "lock-check-1", "lock-check-2", "lab-up", "lab-migrate-1", "widths"]
VERDICT = re.compile(r"(?:(\d+) failed)?(?:,? ?(\d+) passed)?(?:,? ?(\d+) skipped)?(?:,? ?(\d+) errors?)?(?:, ?(\d+) subtests? passed)? in ([\d.]+)s")


def verdict(text):
    """The last verdict line of one pytest log."""
    for part in reversed(text.split("\n")):
        found = VERDICT.search(part)
        if found and re.search(r"\d+ (passed|failed|error)", part):
            return part.strip()[:160], found.groups()
    return None, None


for name in LOGS:
    path = W / "logs" / f"AD-58b-{name}.log"
    text = path.read_text(encoding="utf-8", errors="replace")
    line, groups = verdict(text)
    stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%H:%M:%S")
    marks = [mark for mark in ("No module named", "F821", "All checks passed", "APPROVABLE", "APPROVED", "Migrations and releases are current",
                               "columns too narrow", "schema version 27 ready", "near \"%\"", "ObjectDeletedError", "OperationalError", "42501", "55000")
             if mark in text]
    L.append(f"LOG {name}: mtime {stamp}; verdict {line!r}; marks {marks}")
    fails = [part.strip()[:200] for part in text.split("\n") if part.startswith(("FAILED", "ERROR"))]
    for fail in fails[:8]:
        L.append("    " + fail)
app = W / "logs" / "AD-58b-lock-append-1.log"
if app.exists():
    L.append("APPEND mtime " + datetime.fromtimestamp(app.stat().st_mtime).strftime("%H:%M:%S"))
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
L.append(f"FINGERPRINTS count {len(KEYS)}; last three {[k[:12] for k in KEYS[-3:]]}")
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
start = next(i for i, r in enumerate(LEDGER) if r.startswith("### AD-58 · "))
end = next(i for i in range(start + 1, len(LEDGER)) if LEDGER[i].startswith(("### ", "## ")))
L.append(f"SHEET lines {start + 1}-{end}; heading {LEDGER[start]!r}")
for i in range(start, end):
    m = re.match(r"^\| (\d+)\. ([^|]+) \|", LEDGER[i])
    if m:
        row = LEDGER[i]
        L.append(f"FIELD {m.group(1)} {m.group(2).strip()!r} len {len(row)}")
        L.append("    HEAD: " + row[:330])
        L.append("    TAIL: " + row[-520:])
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
heads = [(i + 1, r) for i, r in enumerate(ARCHIVE) if r.startswith("#")]
L.append("ARCHIVE headings: " + repr(heads))
rows = [(i + 1, r) for i, r in enumerate(ARCHIVE) if r.startswith("| 2026-12-14")]
for n, r in rows:
    L.append(f"ARCHIVE row {n}: {r[:260]}")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
numbered = [r for r in LESSONS if re.match(r"^\d+\. ", r)]
L.append(f"LESSONS count {len(numbered)}; last number {re.match(r'^(\d+)\.', numbered[-1]).group(1)}")
L.append("LESSON last HEAD: " + numbered[-1][:300])
k = next(i for i, r in enumerate(LEDGER) if r.startswith("**Checkpoint cho lượt kế"))
CP = LEDGER[k]
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
L.append(f"CHECKPOINT MIDDLE ({a1 - a0} chars): " + CP[a0:a1])
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(len(L), "lines written;", sum(len(x) for x in L), "chars")
