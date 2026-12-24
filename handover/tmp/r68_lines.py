"""Evidence of run 68 without the bulk of the logs: the summary lines of every attempt of the new test file on SQLite (six
runs until green) and of the two runs on the PostgreSQL lab, the three module files and the two journeys on the committed tree,
the default suite and ruff, the audit mutation on both branches, the runtime lock reads and the two records, the two lab
migrate attempts (exit codes only), the automation check, the closing dry runs, the spot check, the document shape check and
the closing guard. Anything that looks like a DSN, a token, a UUID or a long hex value other than the recorded fingerprints is
redacted before writing.
Usage: r68_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    path = W / "logs" / name
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n") if path.exists() else []


def run_lines(name):
    """The tree, the times, the exit code and the last pytest summary line of one wrapped pytest log."""
    found = [line for line in lines(name) if line.startswith(("tree ", "started ", "ended ", "pytest exit=", "migrate exit=")) or re.search(r"^\d+ (passed|failed|error)", line)]
    return [line[:200] for line in found]


def closing_lines(name):
    body = lines(name)
    verdict = [line for line in body if line.startswith("r68:") or line == "written" or line.startswith(("AssertionError", "SyntaxError", "KeyError", "ValueError", "IndexError", "AttributeError"))]
    return [f"{name}: " + " | ".join(part[:200] for part in verdict)]


keep += ["THE NEW TEST FILE AND THE IDENTIFIER INVENTORY ON SQLITE, EVERY ATTEMPT (the first red on two tests: a pure test's helper row and a SQLite trigger written the wrong way round)"]
for n in range(1, 8):
    name = f"AD-08a-sqlite-{n}.log"
    keep += [f"{name}:"] + run_lines(name)
    keep += [line[:600] for line in lines(name) if line.startswith("E   ")]
keep += ["", "THE NEW TEST FILE ON THE POSTGRESQL LAB, BOTH ATTEMPTS (the first red on one test: a proof of identity lasts one transaction)"]
for n in (1, 2):
    name = f"AD-08a-lab-{n}.log"
    keep += [f"{name}:"] + run_lines(name) + [line[:600] for line in lines(name) if line.startswith("E   ")]
keep += ["", "THREE MODULE FILES ON THE POSTGRESQL LAB AND BOTH JOURNEYS ON THE COMMITTED TREE"]
keep += ["AD-08a-lab.log:"] + run_lines("AD-08a-lab.log")
keep += ["AD-08a-browser.log:"] + run_lines("AD-08a-browser.log")
keep += ["", "DEFAULT SUITE ON THE COMMITTED TREE, THEN RUFF"]
keep += ["AD-08a-default.log:"] + run_lines("AD-08a-default.log")
keep += ["AD-08a-ruff.log:"] + [line[:200] for line in lines("AD-08a-ruff.log") if "checks passed" in line or "error" in line.lower()]
keep += ["", "THE AUDIT TEST WITH THE RECORDING OF AUDIT SWITCHED OFF IN MEMORY (expected red)"]
for name in ("AD-08a-mutation.log", "AD-08a-mutation-pg.log"):
    keep += [f"{name}:"] + [line[:240] for line in lines(name) if re.search(r"^\d+ (failed|passed)|^FAILED |^tree ", line)]
for name in ("AD-08a-mutation-trace.txt", "AD-08a-mutation-trace-pg.txt"):
    keep += [f"{name}:"] + [line[:120] for line in lines(name) if line.strip() in ("RED", "swapped: module app.billing.audit")]
keep += ["", "RUNTIME LOCK: READ BEFORE THE WORK, THEN TWO RECORDS (the second after the rule that keeps an editor to the moves of the clock moved into the trigger)"]
LOCKS = ("AD-08a-lock-check-before.log", "AD-08a-lock-check-after-2.log")
for name in LOCKS:
    keep += [f"{name}:"] + [line.rstrip()[:120] for line in lines(name) if re.search(r"(fingerprint\s*:|already recorded|RESULT)", line) and "token" not in line.lower()]
for name in ("AD-08a-lock-check-1.log", "AD-08a-lock-check-2.log", "AD-08a-lock-append.log", "AD-08a-lock-append-2.log"):
    keep += [f"{name}:"] + [line.rstrip()[:120] for line in lines(name) if re.search(r"(already recorded|RESULT|reviewed_runtime\(\) now)", line)]
keep += ["", "LAB MIGRATE, TWO ATTEMPTS (exit codes only: the first stopped on a row policy that named OLD and NEW in its WITH CHECK expression)"]
for n in (1, 2):
    name = f"AD-08a-lab-migrate-{n}.log"
    keep += [f"{name}:"] + [line[:200] for line in lines(name) if line.startswith(("started ", "ended ", "migrate exit=")) or "Migrations and releases are current." in line]
    keep += [line[:200] for line in lines(name) if "missing FROM-clause entry" in line]
keep += ["", "AUTOMATION COPY AND SCHEDULE"]
keep += [line[:200] for line in lines("AD-08a-automation-check.log") if "IDENTICAL" in line or "enabled:" in line]
keep += ["", "CLOSING SCRIPT: DRY RUNS, THEN THE REAL WRITE"]
closing = sorted((p for p in (W / "logs").glob("AD-08a-close-dry*.log")), key=lambda p: (len(p.name), p.name)) + [W / "logs" / "AD-08a-close.log"]
for path in closing:
    if path.exists():
        keep += closing_lines(path.name)
keep += ["", "SPOT CHECK OF THE WRITTEN RECORDS (read back from the committed files)"]
keep += ["AD-08a-spotcheck.log:"] + [line[:240] for line in lines("AD-08a-spotcheck.log") if line.strip()]
keep += ["", "DOCUMENT SHAPE CHECK"]
keep += ["AD-08a-shape.log:"] + [line[:200] for line in lines("AD-08a-shape.log") if " HEAD {" in line or "new A row cells" in line]
keep += ["", "CLOSING GUARD"]
keep += ["AD-08a-guard.log:"] + [line[:200] for line in lines("AD-08a-guard.log") if line.strip()]
# The recorded fingerprints are public information of the ledger; a redacted fingerprint line gets its value back.
final = [m.group(1) for name in LOCKS for line in lines(name) if (m := re.match(r"fingerprint\s*: ([0-9a-f]{64})", line))]
assert len(final) == 2 and final[0].startswith("2dccd09d4328") and final[1].startswith("8793d3b1a02d"), final
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|[0-9a-f]{32,}")
restored = 0


def keep_line(line):
    global restored
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    if red.startswith("fingerprint") and red.rstrip().endswith(": <redacted>"):
        red = red[: -len("<redacted>")] + final[restored]
        restored += 1
    return red


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert restored == len(final) and "<redacted>@" not in text and "token=" not in text and "AD-08a-run-begin.out" not in text, (restored, len(final), text.count("<redacted>"))
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | fingerprint restored {restored} of {len(final)} | {len(text)} chars")
