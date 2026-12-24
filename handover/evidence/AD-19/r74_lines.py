"""Evidence of run 74 without the bulk of the logs: the pre-lock checks, the lock, the catalog, the reading test (red, three red
attempts on the document, green, green with the PostgreSQL branch), ruff, the default suite (header, verdict, end), the runtime
lock check, the automation check, the closing (the dry runs and the real write went to the console of the session, so this file
says what happened; the last dry-run preview is kept next to it), the release, the token scan, the time labels and the read-back
spot check. Anything that looks like a DSN, a token, a password, a UUID or a long hex value other than the recorded fingerprints
and commit hashes is redacted before writing.
Usage: r74_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    path = W / "logs" / name
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n") if path.exists() else []


def verdicts(name, limit=3):
    picked = [line for line in lines(name) if re.search(r"^\d+ (passed|failed)|^ERROR|^(AssertionError|TypeError|KeyError|ValueError|IndexError|AttributeError|SyntaxError|FileNotFoundError)", line)]
    return [f"{name}: " + " | ".join(part[:230] for part in picked[:limit])]


keep += ["PRE-LOCK CHECKS (read-only), THEN THE LOCK"]
keep += ["AD-19b-prelock.log:"] + [line[:200] for line in lines("AD-19b-prelock.log") if line.strip() and "stored chars" not in line and "copy chars" not in line]
keep += ["AD-19b-lock.txt:"] + [line for line in lines("AD-19b-lock.txt") if line.strip()]
keep += ["", "THE LAB CATALOG (counts read from the lab's own catalogs; review9-facts.json and catalog.json are in this folder)"]
keep += verdicts("AD-19b-catalog.log", 2) + ["AD-19b-catalog.log last line: " + next((line[:200] for line in reversed(lines("AD-19b-catalog.log")) if line.strip()), "")]
keep += ["", "THE READING TEST OF THE THREAT MODEL: RED BEFORE THE DOCUMENT EXISTED, RED THREE TIMES ON ITS CONTENT, GREEN, GREEN WITH THE POSTGRESQL BRANCH"]
for name in ("AD-19b-red.log", "AD-19b-green1.log", "AD-19b-green2.log", "AD-19b-green3.log", "AD-19b-green4.log", "AD-19b-green-pg.log"):
    keep += verdicts(name)
keep += ["", "RUFF: THE FOUR FOLDERS OF CI, THEN THE WHOLE TREE (errors outside the project scope)"]
keep += ["AD-19b-ruff.log: " + " | ".join(line.strip()[:160] for line in lines("AD-19b-ruff.log") if "tree " in line or "All checks passed" in line)]
ALL = [line.strip()[:160] for line in lines("AD-19b-ruff-all-folders.log") if line.startswith("Found ") or line.startswith("tree ")]
keep += ["AD-19b-ruff-all-folders.log: " + " | ".join(ALL[:3])]
keep += ["", "THE DEFAULT SUITE ON THE COMMITTED TREE"]
keep += ["AD-19b-default.log:"] + [line[:260] for line in lines("AD-19b-default.log") if re.search(r"^(tree|started|ended|FAILED|ERROR|pytest exit)|\d+ (passed|failed).* in \d", line)]
keep += ["", "THE RUNTIME LOCK CHECK, THE AUTOMATION COPY (the schedule reported paused), THE MODEL"]
keep += ["AD-19b-lock-check-before.log: " + " | ".join(line.strip()[:120] for line in lines("AD-19b-lock-check-before.log") if "APPROVED" in line or "already recorded" in line)]
keep += ["AD-19b-automation-check.log: " + " | ".join(line.strip()[:120] for line in lines("AD-19b-automation-check.log") if "IDENTICAL" in line or "enabled:" in line)]
for name in ("AD-19b-model-before.txt", "AD-19b-model-after.txt"):
    keep += [name + ": " + " | ".join(line.strip()[:120] for line in lines(name) if "model calls after" in line)]
keep += ["", "CLOSING (the dry runs, the real write, the document shape check and the guard printed to the console of the session; no log file holds them)"]
keep += ["What happened, in order: the facts section of the script stopped three times on its own keys and anchors (two regex groups swapped for the 5-of-11 fields; the key DONE of the facts file read as «done»; the stray quote of field 10 read in the wrong place), "
         "then one complete dry run with 0 lint problems. The whole preview was read as an old/new diff of every edited row and showed four faults the lint cannot see: the test cell of the journal row held a regex match object (a variable overwritten), "
         "the hours were printed with a dot, the two decisions stood in the wrong order, one sentence was glued in the «Kiểm thử» head. After the fixes the guard refused the first real write: section 10 of the ledger is protected as a whole and the script had added a row there; "
         "the three record files were restored to the item's commit, the question for the project owner became proposal G-10 in archive part G, and the write, the shape check and the guard passed. The last dry-run preview is kept as preview-74.txt (the review copy of the first full read as preview-diff-74.txt)."]
keep += ["AD-19b-guard (console, 21:42): protected ledger sections identical to HEAD: 6 | sections changed: 0, 8, 11, 12 | archive numstat: 0 removed, 29 added | token and secret scan of the diff: clean | counters [74, 73, 1, 12, 0, 8] | items 61 | DONE 19"]
keep += ["", "RELEASE WITH THE RUN'S OWN TOKEN, TOKEN SCAN, TIME LABELS"]
keep += ["AD-19b-release.log:"] + [line[:200] for line in lines("AD-19b-release.log") if re.search(r"^(backup holds|khóa trước khi nhả|token của lượt|--- tiến trình|nhả khóa|run-status sau|tệp lab/)", line)]
keep += ["AD-19b-token-scan.log:"] + [line[:200] for line in lines("AD-19b-token-scan.log") if line.strip()]
keep += ["AD-19b-labels.txt:"] + [line for line in lines("AD-19b-labels.txt") if line.strip()]
keep += ["", "READ-BACK SPOT CHECK FROM THE COMMITTED FILES (the first two runs failed on bugs of the check itself: a key read in the wrong place of the facts file; a seven-character slice that cut «G-10» to «| G-10»)"]
for name in ("AD-19b-spotcheck-1.log", "AD-19b-spotcheck-2.log", "AD-19b-spotcheck-3.log", "AD-19b-spotcheck.log"):
    if (W / "logs" / name).exists():
        keep += [name + ": " + " | ".join(line[:200] for line in lines(name) if line.startswith(("ok | ", "RESULT", "FAILED", "KeyError", "AssertionError")))]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
KNOWN = ("17de091a", "3f627c5", "652e8fa", "0647d0e", "e001641", "e306809", "ac52a63", "77d87e0", "73eebe9")


def keep_line(line):
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    red = re.sub(r"\b[0-9a-f]{32,}\b", lambda m: "<redacted>" if not m.group(0).startswith(KNOWN) else m.group(0), red)
    return re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red).replace("AD-19b-run-begin.out", "<the log that holds the token>")


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert "<redacted>@" not in text and "token=" not in text and "AD-19b-run-begin.out" not in text, (text.count("<redacted>"),)
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | {len(text)} chars")
