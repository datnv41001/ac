"""Evidence of run 77 without the bulk of the logs: the pre-lock checks, the lock, the red run before the code, the SQLite and
lab runs of the new test file, the width check, the inventory test, ruff, the runtime lock, the lab migrate, the default suite,
the closing (the dry runs, the real write and the guard), the release, the token scan, the time labels and the read-back spot
check (each failed attempt keeps its own log). Anything that looks like a DSN, a token, a password, a UUID or a long hex value
other than the recorded fingerprints and commit hashes is redacted before writing.
Usage: r77_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    path = W / "logs" / name
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n") if path.exists() else []


def verdicts(name):
    picked = [line.strip()[:230] for line in lines(name) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", line)]
    return [f"{name}: " + " | ".join(picked[-1:])]


keep += ["PRE-LOCK CHECKS (read-only), THEN THE LOCK"]
keep += ["AD-56b-prelock.log:"] + [line[:200] for line in lines("AD-56b-prelock.log") if line.strip() and "stored chars" not in line and "copy chars" not in line and "python process" not in line]
keep += ["AD-56b-lock.txt: " + next((line[:200] for line in lines("AD-56b-lock.txt") if line.startswith("run lock")), "")]
for name in ("AD-56b-model-before.txt", "AD-56b-model-after.txt"):
    keep += [name + ": " + " | ".join(line.strip()[:120] for line in lines(name) if "model calls" in line)]
keep += ["", "THE NEW TEST FILE tests/test_webhooks.py: RED BEFORE ANY CODE, THEN SQLITE"]
keep += verdicts("AD-56b-red.log") + ["AD-56b-red.log: " + next((line.strip()[:200] for line in lines("AD-56b-red.log") if "ImportError" in line), "")]
for n in range(1, 6):
    keep += verdicts(f"AD-56b-green-{n}.log")
keep += ["what the SQLite runs showed: 1 and 2 red on four tests (the effect row was flushed before its event because the two tables are not linked in the ORM, so the foreign key failed; the SQLite guard refused the revocation itself; two bugs of the test: an administrator was expected to be refused a read where the sheet lets staff read, and the database helper was copied wrong); 3 to 5 green: 3 passed, 6 skipped"]
keep += ["", "THE SAME FILE ON THE POSTGRESQL LAB (AMC_TEST_PG=1)"]
for n in range(1, 4):
    keep += verdicts(f"AD-56b-lab-{n}.log")
keep += ["what the lab runs showed: 1 red on two tests (the answer of a replay was read after the commit, so the server answered 500 where SQLite has no row policy; the positive control of the raw SQL test named an event the API had already given an effect, so the key of the ledger refused it as it should); 2 red on one (the test); 3 green: 8 passed, 1 skipped"]
keep += ["", "BEFORE AND AROUND THE LAB MIGRATE"]
keep += ["AD-56b-widths-2.log: " + next((line.strip()[:200] for line in lines("AD-56b-widths-2.log") if line.startswith("RESULT")), "")]
keep += ["AD-56b-inventory.log: " + " | ".join(line.strip()[:160] for line in lines("AD-56b-inventory.log") if "passed" in line)]
keep += ["AD-56b-ruff.log, AD-56b-ruff-2.log, AD-56b-ruff-3.log: " + " | ".join(next((line.strip()[:80] for line in lines(name) if "checks" in line or "Found" in line), "") for name in ("AD-56b-ruff.log", "AD-56b-ruff-2.log", "AD-56b-ruff-3.log"))]
keep += ["AD-56b-lock-check-before.log: " + " | ".join(line.strip()[:120] for line in lines("AD-56b-lock-check-before.log") if "RESULT" in line)]
keep += ["AD-56b-lock-append.log: " + " | ".join(line.strip()[:120] for line in lines("AD-56b-lock-append.log") if "RESULT" in line or "frozen paths" in line)]
keep += ["AD-56b-lock-check-after-append.log: " + " | ".join(line.strip()[:120] for line in lines("AD-56b-lock-check-after-append.log") if "RESULT" in line)]
keep += ["AD-56b-migrate-1.log: " + " | ".join(line.strip()[:160] for line in lines("AD-56b-migrate-1.log") if "Migrations and releases" in line or "schema version 27 ready" in line)[:400]]
keep += ["AD-56b-lock-append-2.log: " + " | ".join(line.strip()[:120] for line in lines("AD-56b-lock-append-2.log") if "RESULT" in line)]
keep += ["AD-56b-lock-check-final.log: " + " | ".join(line.strip()[:120] for line in lines("AD-56b-lock-check-final.log") if "RESULT" in line)]
keep += ["", "THE DEFAULT SUITE ON THE COMMITTED ITEM TREE (the item commit 6818319 was made before the suite started)"]
keep += ["AD-56b-default.log:"] + [line[:260] for line in lines("AD-56b-default.log") if re.search(r"^(tree|started|ended|FAILED|ERROR|pytest exit)|\d+ (passed|failed).* in \d", line)]
keep += ["", "CLOSING (the dry runs and the real write printed to the console of the session; this file says what happened)"]
keep += ["What happened, in order: the closing script stopped twice on its own anchors before its first complete run (the tail sentence of the next work still carried the wording of run 75 because run 76 had not replaced it; the schedule note of the checkpoint lists its runs with the word «và», which the pattern lacked), "
         "then one complete dry run with ten lint findings (the comma form of the seconds and the collected count were not facts; five texts appended to the sheet began with a space). After the fixes the dry run had 0 problems. The whole preview was read as an old/new diff of every edited row and showed two faults the lint cannot see: the schedule row said «three runs» while listing four; "
         "the lab sentence of the checkpoint kept a space in front of its comma. After the fixes the real write, the shape check and the guard passed."]
keep += ["AD-56b-guard.log: " + " | ".join(line.strip()[:200] for line in lines("AD-56b-guard.log") if line.strip() and "token=" not in line)]
keep += ["AD-56b-shape.log: " + " | ".join(line.strip()[:200] for line in lines("AD-56b-shape.log") if "unterminated" in line or "new A row" in line)]
keep += ["", "RELEASE WITH THE RUN'S OWN TOKEN, TOKEN SCAN, TIME LABELS"]
keep += ["AD-56b-release.log:"] + [line[:200] for line in lines("AD-56b-release.log") if re.search(r"^(xác nhận lúc|git rev-parse HEAD|backup/HEAD|trùng khít|cây sạch|backup holds|khóa trước khi nhả|--- tiến trình|nhả khóa|run-status sau|tệp lab/)", line)]
keep += ["AD-56b-token-scan.log:"] + [line[:200] for line in lines("AD-56b-token-scan.log") if line.strip()]
keep += ["AD-56b-labels.txt:"] + [line for line in lines("AD-56b-labels.txt") if line.strip()]
keep += ["", "READ-BACK SPOT CHECK FROM THE COMMITTED FILES (the first five runs failed on bugs of the check itself: a nested key of the facts file, the same nested key again; a key the facts file never held; two search strings that lacked the last letter of a name)"]
for name in ("AD-56b-spotcheck-1.log", "AD-56b-spotcheck-2.log", "AD-56b-spotcheck-3.log", "AD-56b-spotcheck-4.log", "AD-56b-spotcheck-5.log", "AD-56b-spotcheck.log"):
    if (W / "logs" / name).exists():
        keep += [name + ": " + " | ".join(line[:200] for line in lines(name) if line.startswith(("FAILED", "RESULT", "KeyError", "ValueError", "AssertionError")))]
keep += [f"AD-56b-spotcheck.log ok lines: {sum(1 for line in lines('AD-56b-spotcheck.log') if line.startswith('ok | '))}"]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
KNOWN = ("17de091a", "3f627c5", "c483d65", "c0a29bb", "6818319", "be31773", "93486ec4bc28", "e620d81979d2")


def keep_line(line):
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    red = re.sub(r"\b[0-9a-f]{32,}\b", lambda m: "<redacted>" if not m.group(0).startswith(KNOWN) else m.group(0), red)
    return re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red).replace("AD-56b-run-begin.out", "<the log that holds the token>")


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert "<redacted>@" not in text and "token=" not in text and "AD-56b-run-begin.out" not in text, (text.count("<redacted>"),)
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | {len(text)} chars")
