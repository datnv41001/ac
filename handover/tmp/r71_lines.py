"""Evidence of run 71 without the bulk of the logs: the pre-lock checks, the resume marker with the file times around the stall,
the closing dry runs and the real write, the two guards (the one for runs with progress refused this run by design; the one for a
run without a verified result passed), the document shape check and the release. Anything that looks like a DSN, a token, a
password or a long hex value other than the recorded fingerprints is redacted before writing.
Usage: r71_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    path = W / "logs" / name
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n") if path.exists() else []


def closing_lines(name):
    body = lines(name)
    verdict = [line for line in body if line.startswith("r71:") or line in ("written", "facts written", "dry run complete") or line.startswith(("AssertionError", "SyntaxError", "KeyError", "ValueError", "IndexError", "AttributeError"))]
    return [f"{name}: " + " | ".join(part[:200] for part in verdict)]


keep += ["PRE-LOCK CHECKS (read-only), THEN THE LOCK"]
keep += ["AD-09b-prelock.log:"] + [line[:200] for line in lines("AD-09b-prelock.log") if line.strip() and "stored chars" not in line and "copy chars" not in line]
keep += ["AD-09b-lock.txt:"] + [line for line in lines("AD-09b-lock.txt") if line.strip()]
keep += ["", "THE STALL: file times around it (the lock was taken at 12:09:04; the turn stood still until 13:09:58; nothing was written in between)"]
keep += ["AD-09b-resume.log:"] + [line.replace(str(W), "$W")[:200] for line in lines("AD-09b-resume.log") if line.strip()]
keep += ["", "CLOSING SCRIPT: DRY RUNS, THEN THE REAL WRITE"]
for path in sorted((p for p in (W / "logs").glob("AD-09b-close-dry*.log")), key=lambda p: (len(p.name), p.name)) + [W / "logs" / "AD-09b-close.log"]:
    if path.exists():
        keep += closing_lines(path.name)
keep += ["", "CLOSING GUARD: the tool for runs with progress refused this run by design; the same checks for a run without a verified result passed"]
keep += ["AD-09b-guard-productive-only.log:"] + [line[:200] for line in lines("AD-09b-guard-productive-only.log") if line.strip().startswith(("AssertionError", "protected", "sections changed"))]
keep += ["AD-09b-guard.log:"] + [line[:200] for line in lines("AD-09b-guard.log") if line.strip()]
keep += ["", "DOCUMENT SHAPE CHECK"]
keep += ["AD-09b-shape.log:"] + [line[:200] for line in lines("AD-09b-shape.log") if " HEAD {" in line or "new A row cells" in line]
keep += ["", "RELEASE WITH THE RUN'S OWN TOKEN"]
keep += ["AD-09b-release.log:"] + [line[:200] for line in lines("AD-09b-release.log") if re.search(r"^(backup holds|khóa trước khi nhả|token của lượt|--- tiến trình|nhả khóa|run-status sau|tệp lab/)", line)]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|[0-9a-f]{32,}")


def keep_line(line):
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    return re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red)


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert "<redacted>@" not in text and "token=" not in text and "AD-09b-run-begin.out" not in text, (text.count("<redacted>"),)
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | {len(text)} chars")
