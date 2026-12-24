"""Evidence of run 65 without the bulk of the logs: the summary lines of the audit test on SQLite before the commit, the
mutation run, the two lab runs, the default suite and ruff; the runtime lock lines read before the work; the automation
check; the closing dry runs and the spot check. Anything that looks like a DSN, a token, a UUID or a long hex value other
than a fingerprint is redacted before writing.
Usage: r65_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []
LOCK = "AD-06c-lock-check-before.log"


def lines(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n")


def run_lines(name):
    """The tree, the times, the exit code and the last pytest summary line of one wrapped pytest log."""
    found = [line for line in lines(name) if line.startswith(("tree ", "started ", "ended ", "pytest exit=")) or re.search(r"^\d+ (passed|failed).*(passed|failed|skipped).* in [\d.]+s", line)]
    return [line[:200] for line in found]


keep += ["AUDIT TEST ON SQLITE BEFORE THE COMMIT (the test file not committed yet; the PostgreSQL variant is skipped without AMC_TEST_PG)"]
keep += ["AD-06c-audit-sqlite.log:"] + run_lines("AD-06c-audit-sqlite.log")
keep += ["", "MUTATION: app.support_desk.audit replaced by a no-op IN MEMORY; the test must fail (nothing is changed on disk)"]
keep += ["AD-06c-mutation.log:"]
for line in lines("AD-06c-mutation.log"):
    if line.startswith(("tree ", "MUTATION: ", "FAILED ", "E   AssertionError", "E    Right contains", "E     Right contains")) or re.search(r"^\d+ (failed|passed), \d+ (skipped|failed), \d+ deselected", line) or line.startswith("runner exit="):
        keep.append(line[:260])
keep += ["", "POSTGRESQL LAB (AMC_TEST_PG=1)"]
for name in ("AD-06c-lab-try1.log", "AD-06c-lab.log"):
    keep += [f"{name}:"] + run_lines(name)
keep += ["", "DEFAULT SUITE ON THE COMMITTED TREE, THEN RUFF"]
keep += ["AD-06c-default.log:"] + run_lines("AD-06c-default.log")
keep += ["AD-06c-ruff.log:"] + [line[:200] for line in lines("AD-06c-ruff.log")[:3]]
keep += ["", "RUNTIME LOCK READ BEFORE THE WORK (no file under app/ or migrations/ changed in this run, so nothing was appended)"]
keep += [f"{LOCK}:"] + [line.rstrip()[:120] for line in lines(LOCK) if re.match(r"(fingerprint\s*:|already recorded|RESULT)", line)]
keep += ["", "AUTOMATION COPY AND SCHEDULE"]
keep += [line[:200] for line in lines("AD-06c-automation-check.log") if "IDENTICAL" in line or "enabled:" in line]
keep += ["", "CLOSING SCRIPT: DRY RUNS, THEN THE REAL WRITE"]
for name in ("AD-06c-close-dry1.log", "AD-06c-close-dry2.log", "AD-06c-close-dry3.log", "AD-06c-close-dry4.log", "AD-06c-close-dry5.log", "AD-06c-close-dry6.log", "AD-06c-close.log"):
    verdict = [line for line in lines(name) if line.startswith("r65:") or line == "written" or line.startswith(("AssertionError", "SyntaxError"))]
    keep.append(f"{name}: " + " | ".join(part[:200] for part in verdict))
keep += ["", "SPOT CHECK OF THE WRITTEN RECORDS (read back from the committed files)"]
keep += ["AD-06c-spotcheck.log:"] + [line[:240] for line in lines("AD-06c-spotcheck.log") if line.strip()]
# The recorded fingerprint is public information of the ledger; the redacted fingerprint line gets its value back.
final = [m.group(1) for line in lines(LOCK) if (m := re.match(r"fingerprint\s*: ([0-9a-f]{64})", line))]
assert len(final) == 1, final
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|[0-9a-f]{32,}")
restored = 0


def keep_line(line):
    global restored
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    if red == "fingerprint                : <redacted>":
        red = red[: -len("<redacted>")] + final[restored]
        restored += 1
    return red


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert restored == 1 and "<redacted>@" not in text, (restored, text.count("<redacted>"))
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | fingerprint restored {restored}")
