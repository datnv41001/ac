"""Evidence of run 63 without the bulk of the logs: the red run, the summary line of every lab try, the refusal of the first
migration, the removal of the draft objects, and the fingerprint lines; anything that looks like a DSN, a token or a long hex
value other than a fingerprint is redacted before writing.
Usage: r63_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n")


def summary(name):
    """The last pytest summary line, or the exit line when the run did not get that far."""
    found = [line for line in lines(name) if re.search(r"^\d+ (passed|failed|skipped|error)", line) or "ModuleNotFoundError" in line or "SyntaxError" in line]
    return (found or ["no summary line"])[-1][:200]


red = lines("AD-06a-red.log")
keep += ["RED (before any module code)"] + [line[:200] for line in red[:2]] + [line for line in red if "ModuleNotFoundError" in line or line.startswith(("1 error", "pytest exit="))]
keep += ["", "LAB TRIES (the last one is the run that passed)"]
for n in range(1, 6):
    keep.append(f"try {n}: {summary(f'AD-06a-lab-try{n}.log')} | exit " + next((line.split("=")[1] for line in lines(f"AD-06a-lab-try{n}.log") if line.startswith("pytest exit=")), "?"))
first = lines("AD-06a-red.log")
keep += ["", "MIGRATION OF THE LAB"]
for name in ("AD-06a-lab-migrate.log", "AD-06a-lab-migrate-2.log", "AD-06a-lab-migrate-3.log"):
    keep += [f"{name}:"] + [line[:200] for line in lines(name) if line.startswith(("AMC schema version", "Migrations and releases", "ValueError", "Command failed"))]
keep += ["", "DRAFT OBJECTS REMOVED FROM THE LAB"] + [line[:200] for line in lines("AD-06a-lab-reinstall.log") if line.startswith(("rows removed", "draft objects"))]
keep += ["", "RUNTIME LOCK"] + [line.rstrip()[:120] for line in lines("AD-06a-lock-check-final.log") if re.match(r"(fingerprint\s+:|already recorded|RESULT)", line)]
keep += ["", "EVIDENCE RUNS"]
for name in ("AD-06a-sqlite.log", "AD-06a-lab.log", "AD-06a-default.log"):
    keep += [f"{name}:"] + [line[:200] for line in lines(name) if line.startswith(("tree ", "started ", "ended ", "pytest exit=")) or re.search(r"^\d+ (passed|failed).*(passed|failed|skipped).* in [\d.]+s", line)]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|[0-9a-f]{32,}|token=[^\s]+")
FP = re.compile(r"(fingerprint\s+: )")


def redact(line):
    line = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    return line


text = "\n".join(redact(line) for line in keep) + "\n"
# The recorded fingerprint is public information of the ledger and stays on its own line.
final = next((m.group(2) for line in lines("AD-06a-lock-check-final.log") if (m := re.match(r"fingerprint\s+(: ([0-9a-f]{64}))", line))), None)
assert final, "no fingerprint line"
text = re.sub(r"(fingerprint\s+: )<redacted>", lambda m: m.group(1) + final, text)
assert f"fingerprint                : {final}" in text, "the fingerprint line was not restored"
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept")
