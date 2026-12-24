"""Evidence of run 64 without the bulk of the logs: the summary line of every journey attempt with the server exceptions it
logged, the lab tries of the startup fence test, the runtime lock lines, the evidence runs and ruff. Anything that looks like a
DSN, a token or a long hex value other than a fingerprint is redacted before writing.
Usage: r64_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []
LOCKS = ("AD-06b-lock-check-before.log", "AD-06b-lock-check-fence.log", "AD-06b-lock-append.log")


def lines(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n")


def summary(name):
    """The last pytest summary line, or the exit line when the run did not get that far."""
    found = [line for line in lines(name) if re.search(r"^\d+ (passed|failed|skipped|error)", line)]
    return (found or ["no summary line"])[-1][:200]


def code(name):
    return next((line.split("=")[1] for line in lines(name) if line.startswith("pytest exit=")), "?")


numbered = sorted(((int(re.search(r"-(\d+)\.log$", p.name).group(1)), p.name) for p in (W / "logs").glob("AD-06b-browser-*.log") if re.search(r"-\d+\.log$", p.name)))
keep += [f"BROWSER JOURNEY ATTEMPTS ({len(numbered)} runs before the final file of the test; server exceptions are lines «Exception in ASGI»)"]
keep += [f"attempt {n}: {summary(name)} | exit {code(name)} | server exceptions {sum('Exception in ASGI' in line for line in lines(name))}" for n, name in numbered]
keep += ["", "FINAL RUNS ON THE COMMITTED TREE"]
for name in ("AD-06b-lab.log", "AD-06b-browser.log", "AD-06b-default.log"):
    keep += [f"{name}:"] + [line[:200] for line in lines(name) if line.startswith(("tree ", "started ", "ended ", "pytest exit=")) or re.search(r"^\d+ (passed|failed).*(passed|failed|skipped).* in [\d.]+s", line)]
keep += ["", "LAB TRIES OF THE STARTUP FENCE TEST (the first called begin() on a connection that had already begun)"]
for name in ("AD-06b-lab-fence-1.log", "AD-06b-lab-fence-2.log"):
    keep += [f"{name}: {summary(name)}"]
keep += ["", "RUNTIME LOCK"]
for name in LOCKS:
    keep += [f"{name}:"] + [line.rstrip()[:120] for line in lines(name) if re.match(r"(fingerprint\s*:|already recorded|RESULT)", line)]
keep += ["", "RUFF"] + [line[:200] for line in lines("AD-06b-ruff.log")][:3]
# The recorded fingerprints are public information of the ledger; each redacted fingerprint line gets its own back, in the order read.
final = [m.group(1) for name in LOCKS for line in lines(name) if (m := re.match(r"fingerprint\s*: ([0-9a-f]{64})", line))]
assert len(final) >= 3 and final[0] != final[1] and set(final[1:]) == {final[1]}, final
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|[0-9a-f]{32,}|token=[^\s]+")
restored = 0


def keep_line(line):
    global restored
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    if re.match(r"^fingerprint\s*: <redacted>$", red):
        red = re.sub(r"<redacted>$", final[restored], red)
        restored += 1
    return red


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert restored == len(final) and all(line.endswith(value) for line, value in zip([l for l in text.split("\n") if l.startswith("fingerprint")], final)), (restored, len(final))
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {restored} fingerprint lines restored")
