"""Evidence of run 79 without the bulk of the logs: the pre-lock checks, the lock, the tests of the receiver at the head of the run
and their skip reasons, the journey (red before the fixes, green three times after them), the clock, the two fixes (every red
run kept on its own line, the runtime lock, ruff), the default suite, the closing (the dry runs, the check of the preview, the real
write, the guard), the release, the token scan, the time labels and the read-back spot check (each failed attempt keeps its own
line). Anything that looks like a DSN, a token, a password, a UUID or a long hex value other than the recorded fingerprints and
commit hashes is redacted before writing.
Usage: r79_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    path = W / "logs" / name
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n") if path.exists() else []


def last(name):
    return next((line.strip()[:160] for line in reversed(lines(name)) if re.search(r"^\d+ (passed|failed|error)", line)), "(no verdict line)")


def picked(name, pattern, width=200):
    return " | ".join(line.strip()[:width] for line in lines(name) if re.search(pattern, line))


keep += ["PRE-LOCK CHECKS (read-only), THEN THE LOCK"]
keep += ["AD-56d-prelock.log: " + " | ".join(line[:200] for line in lines("AD-56d-prelock.log") if line.strip() and "stored chars" not in line and "copy chars" not in line)]
keep += ["AD-56d-lock.txt: " + next((line[:200] for line in lines("AD-56d-lock.txt") if line.startswith("run lock")), "")]
for name in ("AD-56d-model-before.txt", "AD-56d-model-after.txt"):
    keep += [name + ": " + " | ".join(line.strip()[:140] for line in lines(name) if "model calls" in line)]
keep += ["", "THE TESTS OF THE RECEIVER AT THE HEAD OF THE RUN (the same code as run 78)"]
for name in ("AD-56d-webhooks-sqlite.log", "AD-56d-webhooks-lab.log"):
    keep += [f"{name}: {last(name)}"]
keep += ["skip reasons on SQLite (AD-56d-webhooks-sqlite-rs.log): " + " | ".join(line.strip()[:150] for line in lines("AD-56d-webhooks-sqlite-rs.log") if line.startswith("SKIPPED"))]
keep += ["", "THE JOURNEY tests/browser_webhooks.py ON THE TREE b2528be (1 failed), THEN THREE RUNS AFTER THE TWO FIXES"]
for name in ("AD-56d-browser.log", "AD-56d-browser2.log", "AD-56d-browser3.log", "AD-56d-browser4.log"):
    keep += [f"{name}: " + next((line[:160] for line in lines(name) if line.startswith("tree ")), "") + " | " + last(name) + " | " + picked(name, r"^pytest exit")]
keep += ["AD-56d-browser.log, the assertion: " + " | ".join(line.strip()[:200] for line in lines("AD-56d-browser.log") if line.startswith("E     At index"))]
keep += ["what the first run showed: at index 1 of the list of events the page held the posting where the journey expects the mail; the list is ordered by the stamp and then by the random id, and two deliveries in a row can carry the same stamp"]
keep += ["", "THE CLOCK THE RECEIVER READS ON THIS MACHINE (AD-56d-clock.log)"]
keep += [" | ".join(line.strip()[:200] for line in lines("AD-56d-clock.log") if line.strip())]
keep += ["", "FIX 1: THE STAMP OF EACH EVENT MOVES PAST THE NEWEST ONE OF ITS ENDPOINT. RED FIRST, THEN THE RUNTIME LOCK, THEN GREEN"]
for name in ("AD-56d-order-red-sqlite.log", "AD-56d-order-red-lab.log"):
    keep += [f"{name}: {last(name)} | " + picked(name, r"^pytest exit")]
keep += ["AD-56d-order-red-sqlite.log, the assertion: " + " | ".join(line.strip()[:200] for line in lines("AD-56d-order-red-sqlite.log") if line.startswith("E   assert"))]
for name in ("AD-56d-lock-check-1.log", "AD-56d-lock-append.log", "AD-56d-lock-check-2.log"):
    keep += [name + ": " + picked(name, r"RESULT|already recorded")]
keep += ["FIX 2: THE RACE BRANCH NAMES THE ENDPOINT BY VALUES READ BEFORE ITS WRITE AND READS THE ANSWER BEFORE THE COMMIT. RED FIRST (PostgreSQL only), THEN THE RUNTIME LOCK, THEN GREEN"]
keep += [f"AD-56d-race-red-lab.log: {last('AD-56d-race-red-lab.log')} | " + picked("AD-56d-race-red-lab.log", r"^pytest exit") + f" | ObjectDeletedError in the server tracebacks: {sum(1 for line in lines('AD-56d-race-red-lab.log') if 'ObjectDeletedError' in line)} lines"]
for name in ("AD-56d-lock-check-3.log", "AD-56d-lock-append-2.log", "AD-56d-lock-check-4.log"):
    keep += [name + ": " + picked(name, r"RESULT|already recorded")]
keep += ["", "THE WHOLE FILE AFTER EACH CHANGE (each red of the test itself keeps its own line)"]
keep += ["AD-56d-webhooks2-sqlite.log: " + last("AD-56d-webhooks2-sqlite.log")]
keep += ["AD-56d-webhooks2-lab.log: " + last("AD-56d-webhooks2-lab.log") + " | the test pinned constant ids and met the rows its own red run had left in the lab database: " + picked("AD-56d-webhooks2-lab.log", r"duplicate key value violates unique constraint")[:160]]
keep += ["AD-56d-webhooks3-sqlite.log: " + last("AD-56d-webhooks3-sqlite.log") + " | AD-56d-webhooks3-lab.log: " + last("AD-56d-webhooks3-lab.log") + " | the test read ids from a list it had emptied (IndexError), a red of the test itself"]
keep += ["AD-56d-webhooks4-sqlite.log: " + last("AD-56d-webhooks4-sqlite.log") + " | AD-56d-webhooks4-lab.log: " + last("AD-56d-webhooks4-lab.log")]
keep += ["AD-56d-reading-sqlite.log: " + last("AD-56d-reading-sqlite.log") + " | AD-56d-reading-lab.log: " + last("AD-56d-reading-lab.log")]
keep += ["AD-56d-ruff.log: " + picked("AD-56d-ruff.log", r"All checks passed|Found")]
keep += ["", "THE DEFAULT SUITE ON THE COMMITTED TREE (the item commit 00baf8e was made before the suite started; the ledger alone was uncommitted, holding two notes of the sheet written before each code change)"]
keep += ["AD-56d-default.log:"] + [line[:260] for line in lines("AD-56d-default.log") if re.search(r"^(tree|uncommitted files|started|ended|FAILED|ERROR|pytest exit)|\d+ (passed|failed).* in \d", line)]
keep += ["", "CLOSING"]
for n in (1, 2, 3, 4):
    name = f"AD-56d-closing-dry{n}.log"
    keep += [name + ": " + " | ".join(line.strip()[:200] for line in lines(name) if "problems" in line or "Error" in line or "AssertionError" in line)]
keep += ["what happened, in order: dry run 1 stopped in the helper that reads a verdict (an exit code of a log read against no expectation); dry run 2 stopped on a seconds value that is a string; dry run 3 had 0 problems and the whole preview was read as an old/new diff of every edited row; "
         "a count of phrases then caught that the schedule row still said seventy-seven runs with progress (the count before this run instead of after); dry run 4 had 0 problems and the count was clean; then the real write, the shape check and the guard passed"]
keep += ["AD-56d-closing-write.log: " + " | ".join(line.strip()[:200] for line in lines("AD-56d-closing-write.log") if line.strip())]
keep += ["AD-56d-guard.log: " + " | ".join(line.strip()[:200] for line in lines("AD-56d-guard.log") if line.strip() and "token=" not in line)]
keep += ["AD-56d-shape.log: " + " | ".join(line.strip()[:200] for line in lines("AD-56d-shape.log") if "unterminated" in line or "new A row" in line)]
keep += ["AD-56d-guard-2.log (two lessons for the lessons file, drafted in r79_lessons.py): the guard refused because the ledger and the archive were not part of the change; the lessons file was restored to HEAD and the two lessons are left for the next records write"]
keep += ["", "RELEASE WITH THE RUN'S OWN TOKEN, TOKEN SCAN, TIME LABELS"]
keep += ["AD-56d-release.log:"] + [line[:200] for line in lines("AD-56d-release.log") if re.search(r"^(xác nhận lúc|git rev-parse HEAD|backup/HEAD|trùng khít|cây sạch|backup holds|khóa trước khi nhả|--- tiến trình|nhả khóa|run-status sau|tệp lab/)", line)]
keep += ["AD-56d-token-scan.log:"] + [line[:200] for line in lines("AD-56d-token-scan.log") if line.strip()]
keep += ["labels-79.txt:"] + [line for line in (W / "evidence" / "AD-56" / "labels-79.txt").read_text(encoding="utf-8").split("\n") if line.strip()]
keep += ["", "READ-BACK SPOT CHECK FROM THE COMMITTED FILES (the first three runs failed on needles of the check itself: a key that a zero count leaves out, a comparison with a list, the case of a letter, a line index used on a string; one finding was real: the chain of «Sàn test» no longer names the floor of run 78)"]
for name in ("AD-56d-spotcheck-1.log", "AD-56d-spotcheck-2.log", "AD-56d-spotcheck-3.log", "AD-56d-spotcheck.log"):
    if (W / "logs" / name).exists():
        keep += [name + ": " + " | ".join(line[:230] for line in lines(name) if line.startswith(("FAILED", "RESULT", "NOTE", "KeyError", "ValueError", "AssertionError")))]
keep += [f"AD-56d-spotcheck.log ok lines: {sum(1 for line in lines('AD-56d-spotcheck.log') if line.startswith('ok | '))}"]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
KNOWN = ("00baf8e", "dee4985", "b2528be", "9fa285f", "6818319", "c0a29bb", "0c931a4d9456", "d7e34236fe71", "93486ec4bc28", "3f627c5", "d75599b", "060b128", "5e66d86")


def keep_line(line):
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    red = re.sub(r"\b[0-9a-f]{32,}\b", lambda m: "<redacted>" if not m.group(0).startswith(KNOWN) else m.group(0), red)
    return re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red).replace("AD-56d-run-begin.out", "<the log that holds the token>")


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert "<redacted>@" not in text and "token=" not in text and "AD-56d-run-begin.out" not in text, (text.count("<redacted>"),)
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | {len(text)} chars")
