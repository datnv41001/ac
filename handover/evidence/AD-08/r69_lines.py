"""Evidence of run 69 without the bulk of the logs: the summary lines of every attempt of the journey of the subscription page
(four runs until green), the three journeys on the committed tree, the default suite and ruff, the runtime lock read before the
work, the automation check, the closing dry runs, the spot check, the document shape check and the closing guard. The model
container is not running in this run, so there is no call log to keep. Anything that looks like a DSN, a token, a UUID or a long
hex value other than the recorded fingerprint is redacted before writing.
Usage: r69_lines.py <W> <out>"""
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
    found = [line for line in lines(name) if line.startswith(("tree ", "started ", "ended ", "pytest exit=", "ruff exit=")) or re.search(r"^\d+ (passed|failed|error)", line)]
    return [line[:200] for line in found]


def closing_lines(name):
    body = lines(name)
    verdict = [line for line in body if line.startswith("r69:") or line == "written" or line.startswith(("AssertionError", "SyntaxError", "KeyError", "ValueError", "IndexError", "AttributeError"))]
    return [f"{name}: " + " | ".join(part[:200] for part in verdict)]


keep += ["THE JOURNEY OF THE SUBSCRIPTION PAGE, EVERY ATTEMPT BEFORE THE COMMIT (attempt 1 and 3 red on the journey, attempt 2 red on the page: the notice after an action stayed empty)"]
for n in range(1, 5):
    name = f"AD-08b-browser-{n}.log"
    keep += [f"{name}:"] + run_lines(name)
    keep += [line[:600] for line in lines(name) if line.startswith("E   ")][:4]
keep += ["", "THREE JOURNEYS ON THE COMMITTED TREE"]
keep += ["AD-08b-browser.log:"] + run_lines("AD-08b-browser.log")
keep += ["", "DEFAULT SUITE ON THE COMMITTED TREE, THEN RUFF"]
keep += ["AD-08b-default.log:"] + run_lines("AD-08b-default.log")
keep += ["AD-08b-ruff.log:"] + [line[:200] for line in lines("AD-08b-ruff.log") if "checks passed" in line or "error" in line.lower()]
keep += ["", "RUNTIME LOCK: READ BEFORE THE WORK AND AFTER THE CODE COMMIT (no record in this run: only static files and documents changed)"]
LOCKS = ("AD-08b-lock-check-1.log", "AD-08b-lock-check-before.log")
for name in LOCKS:
    keep += [f"{name}:"] + [line.rstrip()[:120] for line in lines(name) if re.search(r"(fingerprint\s*:|already recorded|RESULT)", line) and "token" not in line.lower()]
keep += ["", "AUTOMATION COPY AND SCHEDULE"]
keep += [line[:200] for line in lines("AD-08b-automation-check.log") if "IDENTICAL" in line or "enabled:" in line]
keep += ["", "CLOSING SCRIPT: DRY RUNS, THEN THE REAL WRITE"]
closing = sorted((p for p in (W / "logs").glob("AD-08b-close-dry*.log")), key=lambda p: (len(p.name), p.name)) + [W / "logs" / "AD-08b-close.log"]
for path in closing:
    if path.exists():
        keep += closing_lines(path.name)
keep += ["", "SPOT CHECK OF THE WRITTEN RECORDS (read back from the committed files)"]
keep += ["AD-08b-spotcheck.log:"] + [line[:240] for line in lines("AD-08b-spotcheck.log") if line.strip()]
keep += ["", "DOCUMENT SHAPE CHECK"]
keep += ["AD-08b-shape.log:"] + [line[:200] for line in lines("AD-08b-shape.log") if " HEAD {" in line or "new A row cells" in line]
keep += ["", "CLOSING GUARD"]
keep += ["AD-08b-guard.log:"] + [line[:200] for line in lines("AD-08b-guard.log") if line.strip()]
# The recorded fingerprint is public information of the ledger; a redacted fingerprint line gets its value back.
final = [m.group(1) for name in LOCKS for line in lines(name) if (m := re.match(r"fingerprint\s*: ([0-9a-f]{64})", line))]
assert len(final) == 2 and final[0] == final[1] and final[0].startswith("8793d3b1a02d"), final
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
assert restored == len(final) and "<redacted>@" not in text and "token=" not in text and "AD-08b-run-begin.out" not in text, (restored, len(final), text.count("<redacted>"))
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | fingerprint restored {restored} of {len(final)} | {len(text)} chars")
