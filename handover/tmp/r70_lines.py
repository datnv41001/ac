"""Evidence of run 70 without the bulk of the logs: the summary lines of every attempt of the new test file on SQLite (eight
runs: the first red at collection, green from the sixth) and of the three runs on the PostgreSQL lab plus the final one on the
committed tree, the four module files on the lab, the three journeys, the default suite and ruff on the committed tree, the two
mutations on both branches, the runtime lock reads and the two records, the two lab migrate runs and the re-installation of the
line, the automation check, the closing dry runs, the spot check, the document shape check and the closing guard. Anything that
looks like a DSN, a token, a UUID, a password or a long hex value other than the recorded fingerprints is redacted before writing.
Usage: r70_lines.py <W> <out>"""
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
    verdict = [line for line in body if line.startswith("r70:") or line == "written" or line == "facts written" or line.startswith(("AssertionError", "SyntaxError", "KeyError", "ValueError", "IndexError", "AttributeError"))]
    return [f"{name}: " + " | ".join(part[:200] for part in verdict)]


def first_errors(name, word):
    """The first line of each failure of one lab log: the test and the error class, without the values of the fixtures."""
    found = []
    for line in lines(name):
        if line.startswith("FAILED ") or line.startswith("E    sqlalchemy.exc.") or (line.startswith("E   ") and word in line):
            found.append(line[:200])
    return found


keep += ["THE NEW TEST FILE AND THE IDENTIFIER INVENTORY ON SQLITE, EVERY ATTEMPT (the first red at collection: the module did not exist yet; then four test errors and two controls that failed for a reason of the test itself)"]
for n in range(1, 9):
    name = f"AD-09a-sqlite-{n}.log"
    keep += [f"{name}:"] + run_lines(name)
    keep += [line[:300] for line in lines(name) if line.startswith("E   ")][:4]
keep += ["", "THE NEW TEST FILE WITH THE THREE OTHER MODULE FILES ON THE POSTGRESQL LAB, THREE ATTEMPTS ON THE UNCOMMITTED TREE"]
for n in (1, 2, 3):
    name = f"AD-09a-lab-{n}.log"
    keep += [f"{name}:"] + run_lines(name) + first_errors(name, "StringDataRightTruncation")
keep += ["", "FOUR MODULE FILES ON THE POSTGRESQL LAB AND THREE JOURNEYS ON THE COMMITTED TREE"]
keep += ["AD-09a-lab.log:"] + run_lines("AD-09a-lab.log")
keep += ["AD-09a-browser.log:"] + run_lines("AD-09a-browser.log")
keep += ["", "DEFAULT SUITE ON THE COMMITTED TREE, THEN RUFF"]
keep += ["AD-09a-default.log:"] + run_lines("AD-09a-default.log")
keep += ["AD-09a-ruff-final.log:"] + [line[:200] for line in lines("AD-09a-ruff-final.log") if "checks passed" in line or "ruff exit" in line]
keep += ["", "TWO MUTATIONS IN MEMORY (the recording of audit switched off; the client filter of the application removed), EXPECTED RED"]
for kind in ("audit", "scope"):
    for name in (f"AD-09a-mutation-{kind}.log", f"AD-09a-mutation-{kind}-pg.log", f"AD-09a-mutation-attempt1-{kind}-without-test-pg.log"):
        if (W / "logs" / name).exists():
            keep += [f"{name}:"] + [line[:240] for line in lines(name) if re.search(r"^\d+ (failed|passed)|^FAILED |^tree ", line)]
    for name in (f"AD-09a-mutation-{kind}-trace.txt", f"AD-09a-mutation-{kind}-trace-pg.txt"):
        keep += [f"{name}:"] + [line[:120] for line in lines(name) if line.strip() in ("RED", "stayed green", f"swapped: module app.influence.{kind if kind == 'audit' else 'visible'}") or line.startswith("HTTP errors raised") or line.startswith("assert 200 == 404")]
keep += ["", "RUNTIME LOCK: READ BEFORE THE WORK, TWO CHECKS BEFORE EACH RECORD, TWO RECORDS"]
LOCKS = ("AD-09a-lock-check-before.log", "AD-09a-lock-check-1.log", "AD-09a-lock-check-2.log", "AD-09a-lock-check-3.log", "AD-09a-lock-append-1.log", "AD-09a-lock-append-2.log")
for name in LOCKS:
    keep += [f"{name}:"] + [line.rstrip()[:120] for line in lines(name) if re.search(r"(fingerprint\s*:|already recorded|RESULT|reviewed_runtime\(\) now)", line) and "token" not in line.lower()]
keep += ["", "LAB MIGRATE, TWICE, AND THE RE-INSTALLATION OF THE LINE IN BETWEEN (exit codes and the row counts of the removed synthetic rows only)"]
for n in (1, 2):
    name = f"AD-09a-lab-migrate-{n}.log"
    keep += [f"{name}:"] + [line[:200] for line in lines(name) if line.startswith(("started ", "ended ", "migrate exit=")) or "Migrations and releases are current." in line]
keep += ["AD-09a-lab-reinstall.log:"] + [line[:200] for line in lines("AD-09a-lab-reinstall.log") if line.strip()]
keep += ["", "AUTOMATION COPY AND SCHEDULE"]
keep += [line[:200] for line in lines("AD-09a-automation-check.log") if "IDENTICAL" in line or "enabled:" in line]
keep += ["", "CLOSING SCRIPT: DRY RUNS, THEN THE REAL WRITE"]
closing = sorted((p for p in (W / "logs").glob("AD-09a-close-dry*.log")), key=lambda p: (len(p.name), p.name)) + [W / "logs" / "AD-09a-close.log"]
for path in closing:
    if path.exists():
        keep += closing_lines(path.name)
keep += ["", "SPOT CHECK OF THE WRITTEN RECORDS (read back from the committed files)"]
keep += ["AD-09a-spotcheck.log:"] + [line[:240] for line in lines("AD-09a-spotcheck.log") if line.strip()]
keep += ["", "DOCUMENT SHAPE CHECK"]
keep += ["AD-09a-shape.log:"] + [line[:200] for line in lines("AD-09a-shape.log") if " HEAD {" in line or "new A row cells" in line]
keep += ["", "CLOSING GUARD"]
keep += ["AD-09a-guard.log:"] + [line[:200] for line in lines("AD-09a-guard.log") if line.strip()]
# The recorded fingerprints are public information of the ledger; a redacted fingerprint line gets its value back.
final = [m.group(1) for name in LOCKS for line in lines(name) if (m := re.match(r"fingerprint\s*: ([0-9a-f]{64})", line))]
assert len(final) == 8 and final[0].startswith("8793d3b1a02d") and {value[:12] for value in final[1:]} == {"0601b901cf6a", "17de091a4f70"}, [value[:12] for value in final]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|[0-9a-f]{32,}")
restored = 0


def keep_line(line):
    global restored
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    red = re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red)
    if red.startswith("fingerprint") and red.rstrip().endswith(": <redacted>"):
        red = red[: -len("<redacted>")] + final[restored]
        restored += 1
    return red


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert restored == len(final) and "<redacted>@" not in text and "token=" not in text and "AD-09a-run-begin.out" not in text, (restored, len(final), text.count("<redacted>"))
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | fingerprint restored {restored} of {len(final)} | {len(text)} chars")
