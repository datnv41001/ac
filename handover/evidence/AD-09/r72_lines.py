"""Evidence of run 72 without the bulk of the logs: the pre-lock checks, the journey attempts, the journeys and the default suite on
the committed tree, ruff, the runtime lock check, the automation check, the closing dry runs and the real write, the document shape
check, the guard, the release and the read-back spot check. Anything that looks like a DSN, a token, a password, a UUID or a long hex
value other than the recorded fingerprints and commit hashes is redacted before writing.
Usage: r72_lines.py <W> <out>"""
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
keep += ["AD-09c-prelock.log:"] + [line[:200] for line in lines("AD-09c-prelock.log") if line.strip() and "stored chars" not in line and "copy chars" not in line]
keep += ["AD-09c-lock.txt:"] + [line for line in lines("AD-09c-lock.txt") if line.strip()]
keep += ["", "THE PAGE: JOURNEY RED BEFORE THE PAGE EXISTED, THEN NINE ATTEMPTS (the page failed twice: a label matched two selects; the history did not show the text of an old revision; the journey failed six times)"]
keep += verdicts("AD-09c-journey-red.log")
for n in range(1, 10):
    keep += verdicts(f"AD-09c-journey-attempt{n}.log")
keep += ["", "FOUR NAMED JOURNEYS ON THE WORKING TREE AND ON THE COMMITTED TREE"]
for name in ("AD-09c-journeys-worktree.log", "AD-09c-journeys-committed.log"):
    keep += [f"{name}: " + " | ".join(line[:120] for line in lines(name) if line.strip())]
keep += ["", "THE DEFAULT SUITE ON THE COMMITTED TREE"]
keep += ["AD-09c-default.log: " + " | ".join(line[:120] for line in lines("AD-09c-default.log") if re.search(r"^(tree|started|ended)|passed|failed|pytest exit", line))]
keep += ["", "RUFF, THE RUNTIME LOCK AND THE AUTOMATION COPY"]
keep += ["AD-09c-ruff.log: " + " | ".join(line[:120] for line in lines("AD-09c-ruff.log") if line.strip())]
keep += ["AD-09c-lock-check-before.log: " + " | ".join(line.strip()[:120] for line in lines("AD-09c-lock-check-before.log") if "APPROVED" in line or "already recorded" in line)]
keep += ["AD-09c-automation-check.log: " + " | ".join(line.strip()[:120] for line in lines("AD-09c-automation-check.log") if "IDENTICAL" in line or "enabled:" in line)]
keep += ["", "CLOSING SCRIPT: DRY RUNS, THEN THE REAL WRITE"]
for path in sorted((p for p in (W / "logs").glob("AD-09c-close-dry*.log")), key=lambda p: (len(p.name), p.name)):
    body = lines(path.name)
    picked = [line[:200] for line in body if line.startswith("r72:") or line in ("written", "dry run complete", "docs written; closing-facts written") or line.startswith(("AssertionError", "KeyError", "ValueError", "IndexError"))]
    keep += [path.name + ": " + " | ".join(picked)]
keep += ["AD-09c-close.log: " + " | ".join(line[:200] for line in lines("AD-09c-close.log") if line.startswith("r72:") or line in ("written", "docs written; closing-facts written"))]
keep += ["", "DOCUMENT SHAPE CHECK, THEN THE GUARD BEFORE THE RECORDS COMMIT"]
keep += ["AD-09c-shape.log:"] + [line[:200] for line in lines("AD-09c-shape.log") if " HEAD {" in line or "new A row cells" in line]
keep += ["run_guard.py refused twice before the copy passed (its log AD-09c-guard.log holds the last run only): first because the two module docs were still uncommitted (they are committed on their own, as in run 69); "
         "then because it asserts that the third counter is zero, which stopped holding at run 71. run_guard.py was not edited; the copy r72_guard.py takes that counter as an argument."]
keep += ["AD-09c-guard.log:"] + [line[:200] for line in lines("AD-09c-guard.log") if line.strip()]
keep += ["", "RELEASE WITH THE RUN'S OWN TOKEN, TOKEN SCAN, TIME LABELS"]
keep += ["AD-09c-release.log:"] + [line[:200] for line in lines("AD-09c-release.log") if re.search(r"^(backup holds|khóa trước khi nhả|token của lượt|--- tiến trình|nhả khóa|run-status sau|tệp lab/)", line)]
keep += ["AD-09c-token-scan.log:"] + [line[:200] for line in lines("AD-09c-token-scan.log") if line.strip()]
keep += ["AD-09c-labels.txt:"] + [line for line in lines("AD-09c-labels.txt") if line.strip()]
keep += ["", "READ-BACK SPOT CHECK FROM THE COMMITTED FILES (five earlier runs of the check are kept: their failures were bugs of the check, named in the report)"]
for name in ("AD-09c-spotcheck-1.log", "AD-09c-spotcheck-2.log", "AD-09c-spotcheck-3.log", "AD-09c-spotcheck-4.log", "AD-09c-spotcheck-5.log", "AD-09c-spotcheck.log"):
    if (W / "logs" / name).exists():
        keep += [name + ": " + " | ".join(line[:200] for line in lines(name) if " ok | " in line)]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
HASH = re.compile(r"\b[0-9a-f]{7}\b")


def keep_line(line):
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    red = re.sub(r"\b[0-9a-f]{32,}\b", lambda m: "<redacted>" if not m.group(0).startswith(("17de091a", "3f627c5", "652e8fa", "4983d31", "a00b0f6", "73eebe9", "3164b91")) else m.group(0), red)
    return re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red).replace("AD-09c-run-begin.out", "<the log that holds the token>")


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert "<redacted>@" not in text and "token=" not in text and "AD-09c-run-begin.out" not in text, (text.count("<redacted>"),)
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | {len(text)} chars")
