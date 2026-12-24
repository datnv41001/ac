"""Evidence of run 67 without the bulk of the logs: the summary lines of every journey attempt before the commit and of the run on
the committed tree, the default suite and ruff; the runtime lock lines read before the work; the automation check; the closing dry
runs, the spot check, the document shape check and the closing guard. Anything that looks like a DSN, a token, a UUID or a long
hex value other than the recorded fingerprint is redacted before writing.
Usage: r67_lines.py <W> <out>"""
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


keep += ["STATEMENT-OF-WORK JOURNEY ON SQLITE, EVERY ATTEMPT BEFORE THE COMMIT (two red ones: the page scrolled sideways at 390 px after the form became a grid)"]
for name in [f"AD-07b-browser-{n}.log" for n in range(1, 7)]:
    keep += [f"{name}:"] + run_lines(name)
    keep += [line[:700] for line in lines(name) if line.startswith("E   AssertionError")]
keep += ["", "BOTH JOURNEYS ON THE COMMITTED TREE (the statement-of-work page and the support desk page)"]
keep += ["AD-07b-browser.log:"] + run_lines("AD-07b-browser.log")
keep += ["", "DEFAULT SUITE ON THE COMMITTED TREE, THEN RUFF"]
keep += ["AD-07b-default.log:"] + run_lines("AD-07b-default.log")
keep += ["AD-07b-ruff.log:"] + run_lines("AD-07b-ruff.log") + [line[:200] for line in lines("AD-07b-ruff.log") if "checks passed" in line or "error" in line.lower()]
LOCKS = ("AD-07b-lock-check-before.log",)
keep += ["", "RUNTIME LOCK READ BEFORE THE WORK (only static files changed in this run, so nothing was appended)"]
for name in LOCKS:
    keep += [f"{name}:"] + [line.rstrip()[:120] for line in lines(name) if re.search(r"(fingerprint\s*:|already recorded|RESULT|APPROV)", line) and "token" not in line.lower()]
keep += ["", "AUTOMATION COPY AND SCHEDULE"]
keep += [line[:200] for line in lines("AD-07b-automation-check.log") if "IDENTICAL" in line or "enabled:" in line]
keep += ["", "CLOSING SCRIPT: DRY RUNS, THEN THE REAL WRITE"]
closing = sorted((p for p in (W / "logs").glob("AD-07b-close-dry*.log")), key=lambda p: (len(p.name), p.name)) + [W / "logs" / "AD-07b-close.log"]
for path in closing:
    if not path.exists():
        continue
    body = lines(path.name)
    verdict = [line for line in body if line.startswith("r67:") or line == "written" or line.startswith(("AssertionError", "SyntaxError", "KeyError", "ValueError", "IndexError"))]
    keep.append(f"{path.name}: " + " | ".join(part[:200] for part in verdict))
keep += ["", "SPOT CHECK OF THE WRITTEN RECORDS (read back from the committed files)"]
keep += ["AD-07b-spotcheck.log:"] + [line[:240] for line in lines("AD-07b-spotcheck.log") if line.strip()]
keep += ["", "DOCUMENT SHAPE CHECK"]
keep += ["AD-07b-shape.log:"] + [line[:200] for line in lines("AD-07b-shape.log") if " HEAD {" in line or "new A row cells" in line]
keep += ["", "CLOSING GUARD"]
keep += ["AD-07b-guard.log:"] + [line[:200] for line in lines("AD-07b-guard.log") if line.strip()]
# The recorded fingerprint is public information of the ledger; a redacted fingerprint line gets its value back.
final = [m.group(1) for name in LOCKS for line in lines(name) if (m := re.match(r"fingerprint\s*: ([0-9a-f]{64})", line))]
assert final and all(value.startswith("2dccd09d4328") for value in final), final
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
assert restored == len(final) and "<redacted>@" not in text and "token=" not in text and "AD-07b-run-begin.out" not in text, (restored, len(final), text.count("<redacted>"))
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | fingerprint restored {restored} of {len(final)} | {len(text)} chars")
