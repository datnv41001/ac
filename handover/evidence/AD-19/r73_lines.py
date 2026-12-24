"""Evidence of run 73 without the bulk of the logs: the pre-lock checks, the lock, the inventory and the sheet of AD-19, the full
PostgreSQL suite (header, summary, the failing and the skipped tests, the end), the runtime lock check, the automation check, the
closing dry runs and the real write, the document shape check, the guard, the release and the read-back spot check. Anything that
looks like a DSN, a token, a password, a UUID or a long hex value other than the recorded fingerprints and commit hashes is redacted
before writing.
Usage: r73_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    path = W / "logs" / name
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n") if path.exists() else []


def verdicts(name):
    body = lines(name)
    picked = [line for line in body if re.search(r"^\d+ (passed|failed)|^ERROR|^(AssertionError|TypeError|KeyError|ValueError|IndexError|AttributeError|SyntaxError)", line)]
    return [f"{name}: " + " | ".join(part[:230] for part in picked[:3])]


keep += ["PRE-LOCK CHECKS (read-only), THEN THE LOCK"]
keep += ["AD-19a-prelock.log:"] + [line[:200] for line in lines("AD-19a-prelock.log") if line.strip() and "stored chars" not in line and "copy chars" not in line]
keep += ["AD-19a-lock.txt:"] + [line for line in lines("AD-19a-lock.txt") if line.strip()]
keep += ["", "THE INVENTORY AND THE SHEET OF AD-19 (written and committed while the full suite ran in the background)"]
for name in ("AD-19a-inventory.log", "AD-19a-brief-dry.log", "AD-19a-brief-write.log", "AD-19a-shape-brief.log"):
    keep += verdicts(name)
keep += ["", "THE DEFAULT SUITE WITH THE POSTGRESQL BRANCH ON THE LAB (run with -rs so that every skipped test is named)"]
keep += ["AD-19a-pg-full.log:"] + [line[:260] for line in lines("AD-19a-pg-full.log")
                                   if re.search(r"^(tree|started|ended|FAILED|SKIPPED|ERROR|pytest exit)|\d+ (passed|failed).* in \d", line)]
keep += ["", "THE RUNTIME LOCK CHECK AND THE AUTOMATION COPY"]
keep += ["AD-19a-lock-check-before.log: " + " | ".join(line.strip()[:120] for line in lines("AD-19a-lock-check-before.log") if "APPROVED" in line or "already recorded" in line)]
keep += ["AD-19a-automation-check.log: " + " | ".join(line.strip()[:120] for line in lines("AD-19a-automation-check.log") if "IDENTICAL" in line or "enabled:" in line)]
keep += ["AD-19a-model-after.txt: " + " | ".join(line.strip()[:120] for line in lines("AD-19a-model-after.txt") if "model calls after" in line)]
keep += ["", "CLOSING SCRIPT: DRY RUNS, THEN THE REAL WRITE (the first dry runs used placeholder facts to test the anchors before the suite ended)"]
for path in sorted((p for p in (W / "logs").glob("AD-19a-close-dry*.log")), key=lambda p: (len(p.name), p.name)):
    body = lines(path.name)
    picked = [line[:200] for line in body if line.startswith("r73:") or line in ("written", "dry run complete", "docs written; closing-facts written", "closing-facts written")
              or line.startswith(("AssertionError", "KeyError", "ValueError", "IndexError", "TypeError", "AttributeError"))]
    keep += [path.name + ": " + " | ".join(picked)]
keep += ["AD-19a-close.log: " + " | ".join(line[:200] for line in lines("AD-19a-close.log") if line.startswith("r73:") or line in ("written", "closing-facts written"))]
keep += ["", "DOCUMENT SHAPE CHECK, THEN THE GUARD BEFORE THE RECORDS COMMIT"]
keep += ["AD-19a-shape.log:"] + [line[:200] for line in lines("AD-19a-shape.log") if " HEAD {" in line or "new A row cells" in line or line.strip().startswith(("RESULT", "OK"))]
keep += ["AD-19a-guard.log:"] + [line[:200] for line in lines("AD-19a-guard.log") if line.strip()]
keep += ["", "RELEASE WITH THE RUN'S OWN TOKEN, TOKEN SCAN, TIME LABELS"]
keep += ["AD-19a-release.log:"] + [line[:200] for line in lines("AD-19a-release.log") if re.search(r"^(backup holds|khóa trước khi nhả|token của lượt|--- tiến trình|nhả khóa|run-status sau|tệp lab/)", line)]
keep += ["AD-19a-token-scan.log:"] + [line[:200] for line in lines("AD-19a-token-scan.log") if line.strip()]
keep += ["AD-19a-labels.txt:"] + [line for line in lines("AD-19a-labels.txt") if line.strip()]
keep += ["", "READ-BACK SPOT CHECK FROM THE COMMITTED FILES (the first run of the check failed on two bugs of the check itself: the «Lượt trước» row was compared with «3 lỗi,» where the row has «3 lỗi («, and the report block was counted without its closing blank line; r73_debug.py printed the facts and the records were right)"]
for name in ("AD-19a-spotcheck-1.log", "AD-19a-spotcheck-2.log", "AD-19a-spotcheck-3.log", "AD-19a-spotcheck.log"):
    if (W / "logs" / name).exists():
        keep += [name + ": " + " | ".join(line[:200] for line in lines(name) if " ok | " in line or line.startswith("RESULT"))]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")


def keep_line(line):
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    red = re.sub(r"\b[0-9a-f]{32,}\b", lambda m: "<redacted>" if not m.group(0).startswith(("17de091a", "3f627c5", "652e8fa", "0647d0e")) else m.group(0), red)
    return re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red).replace("AD-19a-run-begin.out", "<the log that holds the token>")


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert "<redacted>@" not in text and "token=" not in text and "AD-19a-run-begin.out" not in text, (text.count("<redacted>"),)
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | {len(text)} chars")
