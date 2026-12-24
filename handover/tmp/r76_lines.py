"""Evidence of run 76 without the bulk of the logs: the pre-lock checks, the lock, the research (the charter, the gate document, the
inventory of the repository), the closing (the dry runs and the real write went to the console of the session, so this file says what
happened; the last dry-run preview is kept next to it), the guard, the shape check, the release, the token scan, the time labels and
the read-back spot check (each failed attempt keeps its own log). Anything that looks like a DSN, a token, a password, a UUID or a long
hex value other than the recorded fingerprints and commit hashes is redacted before writing.
Usage: r76_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    path = W / "logs" / name
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n") if path.exists() else []


keep += ["PRE-LOCK CHECKS (read-only), THEN THE LOCK"]
keep += ["AD-56a-prelock.log:"] + [line[:200] for line in lines("AD-56a-prelock.log") if line.strip() and "stored chars" not in line and "copy chars" not in line]
keep += ["AD-56a-lock.txt:"] + [line[:200] for line in lines("AD-56a-lock.txt") if line.strip() and "python process" not in line]
keep += ["", "NO TEST, NO RUFF, NO MIGRATION IN THIS RUN: no file under app/, migrations/ or tests/ was touched (the default floor stays the one measured on tree c483d65 in run 75)"]
for name in ("AD-56a-model-before.txt", "AD-56a-model-after.txt"):
    keep += [name + ": " + " | ".join(line.strip()[:120] for line in lines(name) if "model calls" in line)]
keep += ["", "CLOSING (the dry runs, the real write, the document shape check and the guard printed to the console of the session; no log file holds the dry runs)"]
keep += ["What happened, in order: the reader agent read the wrapped ledger in full (474 lines) while the session researched the sources; the script of the sheet and the records was compiled before every run. "
         "Its facts section stopped nine times on its own code before anything was written (git grep exits with 1 when nothing matches; four times a list of document lines was read under a wrong name; twice a field-number assertion split on the wrong characters; the layout assertion of the sheet one line off; the stem of the item row), "
         "then one complete dry run with 0 lint problems. The whole preview was read as an old/new diff of every edited row and showed three faults the lint cannot see: four places gave the opening time as the lock time while the sheet gave the writing time; "
         "one clause of the checkpoint about a run that never arrives had been dropped; nothing recorded that section 10 of the ledger already holds the row about production KMS, which the reader agent had reported (a proposal G-11 drafted for it was dropped before any write). "
         "After the fixes (opening time, the clause, one lesson) a second dry run and a second full read passed; the real write, the shape check and the guard passed. Three guards of the small patch scripts refused on counts typed instead of read (a leftover mention in a comment, a count of placeholders, a count of name uses); each was read from the file and corrected, and nothing was written by a refused patch."]
keep += ["AD-56a-guard.log: " + " | ".join(line.strip()[:200] for line in lines("AD-56a-guard.log") if line.strip() and "token=" not in line)]
keep += ["AD-56a-shape.log: " + " | ".join(line.strip()[:200] for line in lines("AD-56a-shape.log") if "unterminated" in line or "new A row" in line)]
keep += ["", "RELEASE WITH THE RUN'S OWN TOKEN, TOKEN SCAN, TIME LABELS"]
keep += ["AD-56a-release.log:"] + [line[:200] for line in lines("AD-56a-release.log") if re.search(r"^(xác nhận lúc|git rev-parse HEAD|backup/HEAD|trùng khít|cây sạch|backup holds|khóa trước khi nhả|--- tiến trình|nhả khóa|run-status sau|tệp lab/)", line)]
keep += ["AD-56a-token-scan.log:"] + [line[:200] for line in lines("AD-56a-token-scan.log") if line.strip()]
keep += ["AD-56a-labels.txt:"] + [line for line in lines("AD-56a-labels.txt") if line.strip()]
keep += ["", "READ-BACK SPOT CHECK FROM THE COMMITTED FILES (the first seven runs failed on bugs of the check itself; three of them ran the unpatched check because a guard of the patch had refused: a nested key of the facts file; a numstat line read as two fields instead of three; "
         "a line index compared with a character index; the assumption that no other decision or source row carries the same date; a placeholder count typed instead of read; the count of unterminated rows printed twice per file; the key order of the source rows, newest on top)"]
for name in ("AD-56a-spotcheck-1.log", "AD-56a-spotcheck-2.log", "AD-56a-spotcheck-3.log", "AD-56a-spotcheck-4.log", "AD-56a-spotcheck-5.log", "AD-56a-spotcheck-6.log", "AD-56a-spotcheck-7.log", "AD-56a-spotcheck.log"):
    if (W / "logs" / name).exists():
        keep += [name + ": " + " | ".join(line[:200] for line in lines(name) if line.startswith(("FAILED", "RESULT", "KeyError", "ValueError", "AssertionError")))]
keep += [f"AD-56a-spotcheck.log ok lines: {sum(1 for line in lines('AD-56a-spotcheck.log') if line.startswith('ok | '))}"]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
KNOWN = ("17de091a", "3f627c5", "c483d65", "e7d32d0", "c0a29bb", "e001641", "0647d0e", "e7d32d0e")


def keep_line(line):
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    red = re.sub(r"\b[0-9a-f]{32,}\b", lambda m: "<redacted>" if not m.group(0).startswith(KNOWN) else m.group(0), red)
    return re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red).replace("AD-56a-run-begin.out", "<the log that holds the token>")


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert "<redacted>@" not in text and "token=" not in text and "AD-56a-run-begin.out" not in text, (text.count("<redacted>"),)
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | {len(text)} chars")
