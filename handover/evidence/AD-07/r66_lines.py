"""Evidence of run 66 without the bulk of the logs: the summary lines of the commercial tests on SQLite (every attempt),
the audit mutation, the lab runs (every attempt) and the lab migrate attempts, the two default-suite runs and ruff; the
runtime lock lines; the automation check; the closing dry runs, the spot check and the document shape check. Anything that
looks like a DSN, a token, a UUID or a long hex value other than the recorded fingerprint is redacted before writing.
Usage: r66_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n")


def run_lines(name):
    """The tree, the times, the exit code and the last pytest summary line of one wrapped pytest log."""
    found = [line for line in lines(name) if line.startswith(("tree ", "started ", "ended ", "pytest exit=")) or re.search(r"^\d+ (passed|failed|error)", line)]
    return [line[:200] for line in found]


keep += ["COMMERCIAL TESTS ON SQLITE, EVERY ATTEMPT (the PostgreSQL variants are skipped without AMC_TEST_PG)"]
for name in ("AD-07a-sqlite-1.log", "AD-07a-sqlite-2.log", "AD-07a-sqlite-3.log", "AD-07a-sqlite-4.log", "AD-07a-sqlite-5.log", "AD-07a-sqlite-6.log", "AD-07a-pin-sqlite.log"):
    keep += [f"{name}:"] + run_lines(name)
keep += ["", "MUTATION: app.commercial.audit replaced by a no-op IN MEMORY; the audit test must fail (nothing is changed on disk)"]
keep += ["AD-07a-mutation.log:"]
for line in lines("AD-07a-mutation.log"):
    if line.startswith(("tree ", "MUTATION: ", "FAILED ", "E   assert", "E   AssertionError")) or re.search(r"^\d+ failed, \d+ skipped, \d+ deselected", line):
        keep.append(line[:260])
keep += ["", "POSTGRESQL LAB (AMC_TEST_PG=1), EVERY ATTEMPT"]
for name in ("AD-07a-lab-1.log", "AD-07a-lab-2.log", "AD-07a-lab-3.log", "AD-07a-lab-4.log", "AD-07a-lab.log"):
    keep += [f"{name}:"] + run_lines(name)
keep += ["", "LAB MIGRATE: FOUR ATTEMPTS BEFORE THE RUNTIME FINGERPRINT WAS RECORDED, ONE AFTER"]
for name in ("AD-07a-lab-migrate-1.log", "AD-07a-lab-migrate-2.log", "AD-07a-lab-migrate-3.log", "AD-07a-lab-migrate-4.log", "AD-07a-lab-migrate-5.log"):
    found = [line[:200] for line in lines(name) if line.startswith(("tree ", "started ", "ended ")) or line.strip() == "AMC schema version 27 ready" or line.startswith("migrate exit=")
             or "Unsupported adapter, role or skill version for director" in line]
    keep += [f"{name}:"] + sorted(set(found), key=found.index)
keep += ["", "DEFAULT SUITE, FIRST RUN ON THE MODULE COMMIT (RED ON THE PINNED INVENTORY), THEN RUFF"]
keep += ["AD-07a-default-red.log:"] + run_lines("AD-07a-default-red.log")
keep += [line[:400] for line in lines("AD-07a-default-red.log") if line.startswith("FAILED ") or line.startswith("E   assert") or line.startswith("E   AssertionError")]
keep += ["AD-07a-ruff.log:"] + [line[:200] for line in lines("AD-07a-ruff.log")[:3]]
keep += ["", "DEFAULT SUITE, SECOND RUN ON THE COMMIT WITH THE PIN AND THE SWEEP"]
keep += ["AD-07a-default.log:"] + run_lines("AD-07a-default.log")
LOCKS = ("AD-07a-lock-check-before.log", "AD-07a-lock-check-fence.log", "AD-07a-lock-append.log")
keep += ["", "RUNTIME LOCK (before the work; after the module; after the append)"]
for name in LOCKS:
    keep += [f"{name}:"] + [line.rstrip()[:120] for line in lines(name) if re.search(r"(fingerprint\s*:|already recorded|RESULT|APPROV)", line) and "token" not in line.lower()]
keep += ["", "AUTOMATION COPY AND SCHEDULE"]
keep += [line[:200] for line in lines("AD-07a-automation-check.log") if "IDENTICAL" in line or "enabled:" in line]
keep += ["", "CLOSING SCRIPT: DRY RUNS, THEN THE REAL WRITE"]
for name in [f"AD-07a-close-dry{n}.log" for n in range(1, 10)] + ["AD-07a-close.log"]:
    verdict = [line for line in lines(name) if line.startswith("r66:") or line == "written" or line.startswith(("AssertionError", "SyntaxError", "KeyError"))]
    keep.append(f"{name}: " + " | ".join(part[:200] for part in verdict))
keep += ["", "SPOT CHECK OF THE WRITTEN RECORDS (read back from the committed files)"]
keep += ["AD-07a-spotcheck.log:"] + [line[:240] for line in lines("AD-07a-spotcheck.log") if line.strip()]
keep += ["", "DOCUMENT SHAPE CHECK"]
keep += ["AD-07a-shape.log:"] + [line[:200] for line in lines("AD-07a-shape.log") if " HEAD {" in line]
# The recorded fingerprints are public information of the ledger (the one before the work and the one appended in this run);
# a redacted fingerprint line gets its value back.
final = [m.group(1) for name in LOCKS for line in lines(name) if (m := re.match(r"fingerprint\s*: ([0-9a-f]{64})", line))]
assert sorted({value[:12] for value in final}) == ["2dccd09d4328", "99b81f5d8492"] and final[-1].startswith("2dccd09d4328"), final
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
assert restored == len(final) and "<redacted>@" not in text and "token" not in text.lower(), (restored, len(final), text.count("<redacted>"))
assert "AD-07a-run-begin.out" not in text
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | fingerprint restored {restored} of {len(final)} | {len(text)} chars")
