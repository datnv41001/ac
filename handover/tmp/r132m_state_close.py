"""Run 132 (main session): closes the progress note of run 132 (tmp/r132m-state.txt): the first line (which said «IN PREPARATION,
NO LOCK TAKEN YET») is replaced by a CLOSED line, and the post-release line is appended with the numbers read from the evidence
files (never typed). Written for THIS run: one agent role (reader, completed: its report is a verbatim copy), seeds of two kinds
in the seeded file (RED in this shape, or refused because they belong to the other shape), an item commit and a records commit
(or the records commit alone when the run had no item). Refuses to run twice (the first line must still say IN PREPARATION).
Usage: r132m_state_close.py <state file> <W> <repo> <HEAD7>"""
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

note, W, REPO, HEAD = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4].strip()
assert len(HEAD) == 7 and all(c in "0123456789abcdef" for c in HEAD), HEAD
E = W / "evidence" / "AD-61"


def kv(path):
    return dict(line.split("=", 1) for line in path.read_bytes().decode("utf-8").split("\n\n")[0].split("\n") if "=" in line)


raw = note.read_bytes().decode("utf-8")
crlf = "\r\n" in raw
lines = raw.replace("\r\n", "\n").split("\n")
assert lines[0].startswith("RUN 132 (label AD-61c, item AD-61) IN PREPARATION"), lines[0][:70]
assert not any(l.startswith("- ") and " POST-RELEASE DONE" in l for l in lines), "the note was already closed"
labels = kv(E / "labels-132.txt")
assert labels["RUN"] == "132" and labels["LABEL"] == "AD-61c" and labels["ITEM"] == "AD-61" and labels["HEAD"] == HEAD == labels["RECORDS_COMMIT"], (labels.get("RUN"), labels.get("LABEL"), HEAD)
assert labels["PARENT"] == "cef150e" and labels["REVIEW_AT_HEAD"] == "none", labels
head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
assert head == HEAD, (head, HEAD)
HI = labels["SHAPE"] == "item"
assert HI == ("ITEM_COMMIT" in labels), (labels["SHAPE"], "ITEM_COMMIT" in labels)
usage = kv(E / "agents-usage-132.txt")
assert usage["READER_STATUS"] == "completed", usage.get("READER_STATUS")
scan = [l for l in (E / "token-scan-132.txt").read_text(encoding="utf-8").split("\n") if l.strip()]
assert scan[-1].strip() == "SCAN clean" and len(scan) == 2, scan
seeded = (E / "spotcheck-132-seeded.txt").read_text(encoding="utf-8").split("\n")
RED = sum(1 for l in seeded if l.startswith("RED"))
REFUSED = sum(1 for l in seeded if "refuses to plant it" in l)
assert RED >= 1 and len([l for l in seeded if re.match(r"seed \d+ exit \d+", l)]) == RED + REFUSED, (RED, REFUSED)
spot = (W / "tmp" / "r132-spotcheck-stdout.txt").read_text(encoding="utf-8").strip().splitlines()
SPOT = [l for l in spot if re.search(r"\d+ ok, 0 red", l)]
assert len(SPOT) == 1, SPOT
reports = [l for l in (E / "agent-132-reports-sha256.txt").read_text(encoding="utf-8").split("\n") if l[:64].isalnum()]
COPIES = [l for l in reports if "evidence/AD-61/agent-132-" in l and " <- " in l]
USED = [l for l in reports if "evidence/AD-61/agents-usage-132.txt" in l]
assert len(reports) == len(COPIES) + len(USED) == 2 and len(COPIES) == 1 and not any("NOTE of the main session" in l for l in COPIES), (len(reports), len(COPIES), len(USED))  # the reader's report + the usage file
hashes = [l for l in (E / "hashes-132.txt").read_text(encoding="utf-8").split("\n") if l.strip()]
oldf = E / "secret-scan-old-findings-132.txt"
OLD = len([l for l in oldf.read_text(encoding="utf-8").split("\n") if " (char " in l]) if oldf.exists() else 0
LOCAL = timezone(timedelta(hours=7))


def sp(n):  # thousands with a space, as the other numbers of the note
    return f"{int(n):,}".replace(",", " ")


now = datetime.now(LOCAL).strftime("%H:%M:%S")
as_of = datetime.fromisoformat(usage["MAIN_AS_OF_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
turn = datetime.fromisoformat(usage["TURN_STARTED_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
ITEMTXT = (f"item commit `{labels['ITEM_COMMIT']}`, records commit = HEAD `{HEAD}`, new floor {labels['FLOOR']}" if HI else
           f"NO item commit (the tests of part two were not ready when the lock was taken; part two moves to run 133), records commit = HEAD `{HEAD}`, floor 1325/801/524/43 kept")
lines[0] = (f"RUN 132 (label AD-61c, item AD-61) IS CLOSED ({now} on 18/12/2026): lock {labels['LOCK_STARTED'][11:16]} → released {labels['RELEASE']} ({labels['HOLD_SECONDS']} s), {ITEMTXT} — "
            "this note is HISTORY now. A new arrival reads the memory bullet «Current state after run 132» and the ledger, never this note as a to-do list.")
lines.append(
    f"- {now} POST-RELEASE DONE. Token scan of the whole W: {scan[0].strip()[:170]} | {scan[1].strip()} (the token lives in logs/AD-61c-run-begin.out only). Spot check {SPOT[0].strip()}; "
    f"{RED} seed(s) went RED and {REFUSED} was refused (bound to the other shape). Evidence of run 132 in evidence/AD-61 ({len(hashes)} files in hashes-132.txt; labels say COPIES={labels['COPIES'].split(' ')[0]}): "
    f"copies + labels, summary-lines, tools and hashes by r132_evidence.py; the reader's report as a verbatim copy of the application's output file + agents-usage-132.txt with a sha256 list "
    f"({len(reports)} entries: the report and the usage file; tmp/r132m_evidence_agents.py). Usage measured from the APPLICATION'S records (tmp/r132m_usage.sh <W>): reader {sp(usage['READER_TOKENS'])} tokens / {usage['READER_TOOL_USES']} tool uses / "
    f"{usage['READER_REQUESTS']} model requests (completed); subagents together {sp(usage['SUBAGENT_TOKENS'])} tokens; main session {sp(usage['MAIN_TOKENS'])} tokens / {usage['MAIN_REQUESTS']} model requests / "
    f"{usage['MAIN_TOOL_CALLS']} tool calls as of {as_of} (over {usage['MAIN_TURNS']} turn(s); the first turn.started after the release of run 131 was at {turn} per the app log). "
    + (f"{OLD} secret-like hit(s) in files OLDER than this run are listed for the owner in secret-scan-old-findings-132.txt, left untouched. " if OLD else "No secret-like hit in a file older than this run was listed. ")
    + ("The ledger reader found three stale sentences (repaired in the records commit: the last sentence of «Việc kế», the status cell of the SAA-05 risk row, the PostgreSQL sentence of the Docker risk row) "
       "and one new finding (a two-minute difference of lock minutes in a committed review block: recorded in «Lượt trước», not repaired); the one new report of run 131 moved into the standing list. " if HI else
       "The ledger reader found three stale sentences (repaired in the records commit); the one new report of run 131 moved into the standing list. ")
    + "Memory updated (amc-run-132-closed.md replaces amc-run-132-in-progress.md, MEMORY.md, the project-location bullet, feedback/amc-rehearse-before-lock.md). AD-61 is IN_PROGRESS: parts one and two tested, "
    "parts three to five not written; next: run 133 takes the lock with `AD-61` for part three (error-response bodies of the routes of the four modules; T-06) — tests in one of the four module files for the matrix reader; "
    "review 17 opens at the head of run 139, the next rà 32 at run 163; part five waits for the owner's G-9; «từ chối phải có ghi chú», G-10 and the caller-set times of T-03 stay the owner's questions. "
    "Rehearsal clones and folders under tmp (r132-rec-clone*, r132-rec-w*, r132m-locktest-1, r132m-post-w-*, r132m-usage-w-1, r132m-memdir-1, the scratch clone tmp/r132-clone) wait for the owner's OK to be removed.")
note.write_bytes(("\r\n" if crlf else "\n").join(lines).encode("utf-8"))
print("state note closed:", len(lines), "lines |", lines[0][:170])
print(lines[-1][:500])
