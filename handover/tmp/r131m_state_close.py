"""Run 131 (main session): closes the progress note of run 131 (tmp/r131m-state.txt): the first line (which said «IN PREPARATION,
NO LOCK TAKEN YET») is replaced by a CLOSED line, and the post-release line is appended with the numbers read from the evidence
files (never typed). Written for THIS run (the copy generated from the run-130 tool was not used): two commits (an item commit
AND a records commit), four roles (reader, tests, review, records — the records agent stopped, its file in the evidence is the
main session's NOTE), seeds of two kinds in the seeded file (RED in this shape, or refused because they belong to the other shape).
Refuses to run twice (the first line must still say IN PREPARATION).
Usage: r131m_state_close.py <state file> <W> <HEAD7>"""
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

note, W, HEAD = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].strip()
assert len(HEAD) == 7 and all(c in "0123456789abcdef" for c in HEAD), HEAD
E = W / "evidence" / "AD-61"


def kv(path):
    return dict(line.split("=", 1) for line in path.read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)


raw = note.read_bytes().decode("utf-8")
crlf = "\r\n" in raw
lines = raw.replace("\r\n", "\n").split("\n")
assert lines[0].startswith("RUN 131 (label AD-61b, item AD-61) IN PREPARATION"), lines[0][:70]
labels = kv(E / "labels-131.txt")
assert labels["RUN"] == "131" and labels["LABEL"] == "AD-61b" and labels["ITEM"] == "AD-61" and labels["HEAD"] == HEAD == labels["RECORDS_COMMIT"], (labels.get("RUN"), labels.get("LABEL"), HEAD)
assert labels["SHAPE"] == "item" and labels["ITEM_COMMIT"] != HEAD, labels
usage = kv(E / "agents-usage-131.txt")
scan = [l for l in (E / "token-scan-131.txt").read_text(encoding="utf-8").split("\n") if l.strip()]
assert scan[-1].strip() == "SCAN clean" and len(scan) == 2, scan
seeded = (E / "spotcheck-131-seeded.txt").read_text(encoding="utf-8").split("\n")
RED = sum(1 for l in seeded if l.startswith("RED"))
REFUSED = sum(1 for l in seeded if "refuses to plant it" in l)
assert RED >= 1 and len([l for l in seeded if re.match(r"seed \d+ exit \d+", l)]) == RED + REFUSED, (RED, REFUSED)
spot = (W / "tmp" / "r131-spotcheck-stdout.txt").read_text(encoding="utf-8").strip().splitlines()
SPOT = [l for l in spot if re.search(r"\d+ ok, 0 red", l)]
assert len(SPOT) == 1, SPOT
reports = [l for l in (E / "agent-131-reports-sha256.txt").read_text(encoding="utf-8").split("\n") if l[:64].isalnum()]
REPORTS = [l for l in reports if "evidence/AD-61/agent-131-" in l and " <- " in l]
NOTES = [l for l in REPORTS if "NOTE of the main session" in l]
assert len(reports) == len(REPORTS) + 1 and len(REPORTS) == 6 and len(NOTES) == 1, (len(reports), len(REPORTS), len(NOTES))  # read, tests, review + the saved final messages of review and tests, + the NOTE about records
hashes = [l for l in (E / "hashes-131.txt").read_text(encoding="utf-8").split("\n") if l.strip()]
LOCAL = timezone(timedelta(hours=7))


def sp(n):  # thousands with a space, as the other numbers of the note
    return f"{int(n):,}".replace(",", " ")


now = datetime.now(LOCAL).strftime("%H:%M:%S")
as_of = datetime.fromisoformat(usage["MAIN_AS_OF_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
turn = datetime.fromisoformat(usage["TURN_STARTED_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
ROLES = ("READER", "TESTS", "REVIEW", "RECORDS")
assert sum(int(usage[f"{r}_TOKENS"]) for r in ROLES) == int(usage["SUBAGENT_TOKENS"]), "the roles do not add up to the subagent total"
assert [usage[f"{r}_STATUS"] for r in ROLES] == ["completed", "completed", "completed", "failed"], [usage.get(f"{r}_STATUS") for r in ROLES]
agents = "; ".join(f"{r.lower()} {int(usage[f'{r}_TOKENS']):,} tokens / {usage[f'{r}_TOOL_USES']} tool uses".replace(",", " ") for r in ROLES)
agents += f" (the records agent STOPPED at {usage['RECORDS_ENDED_LOCAL']} on «{usage['RECORDS_ERROR']}»: status failed, no final report; its numbers are the counter at its last completed request and the counts it started)"
SUBT = f"{int(usage['SUBAGENT_TOKENS']):,}".replace(",", " ")  # apart from the line: a method on a run of adjacent literals would hit every comma of that run
lines[0] = (f"RUN 131 (label AD-61b, item AD-61) IS CLOSED ({now} on 18/12/2026): lock {labels['LOCK_STARTED'][11:16]} → released {labels['RELEASE']} ({labels['HOLD_SECONDS']} s), item commit "
            f"`{labels['ITEM_COMMIT']}`, records commit = HEAD `{HEAD}`, new floor {labels['FLOOR']} — this note is HISTORY now. A new arrival reads the memory bullet «Current state after run 131» "
            "and the ledger, never this note as a to-do list.")
lines.append(
    f"- {now} POST-RELEASE DONE. Token scan of the whole W: {scan[0].strip()[:160]} | {scan[1].strip()} (the token lives in logs/AD-61b-run-begin.out only). Spot check {SPOT[0].strip()}; "
    f"{RED} seed(s) went RED and {REFUSED} was refused (bound to the no-item shape). Evidence of run 131 in evidence/AD-61 ({len(hashes)} files in hashes-131.txt): 30 copies + labels, summary-lines, "
    f"tools and hashes by the records agent's r131_evidence.py (repaired and rehearsed by the main session); agent reports + agents-usage-131.txt with a sha256 list ({len(REPORTS)} files: "
    f"{len(REPORTS) - len(NOTES)} verbatim reports, {len(NOTES)} NOTE about the stopped records agent; tmp/r131m_evidence_agents.py). Usage measured from the APPLICATION'S records (tmp/r131m_usage.sh <W>): "
    f"{agents}; subagents together {SUBT} tokens; main session {sp(usage['MAIN_TOKENS'])} tokens / {usage['MAIN_REQUESTS']} model requests / "
    f"{usage['MAIN_TOOL_CALLS']} tool calls as of {as_of} (over {usage['MAIN_TURNS']} turn(s); the first turn.started after the release of run 130 was at {turn} per the app log; turns with zero model "
    "requests = the provider's usage limit). The usage file is hashed in hashes-131.txt: do NOT regenerate it. Memory updated (amc-run-131-closed.md, feedback/amc-usage-limit-stall-and-takeover.md, "
    "MEMORY.md, the project-location bullet, three feedback files). AD-61 is IN_PROGRESS: part one tested (tests only), parts two to five not written; next: run 132 takes the lock with `AD-61` for part two "
    "(audit events of one tenant not visible to another; T-06); review 17 opens at the head of run 139, the next rà 32 at run 163; part five waits for the owner's G-9; «từ chối phải có ghi chú», G-10 and "
    "the caller-set times of T-03 stay the owner's questions. Rehearsal clones and folders under tmp (the records agent's, the own rehearsal's, the lock-test sandboxes, the evidence rehearsals "
    "r131m-ev-w-1..3, the post-release rehearsals r131m-post-w-1..4, the memory copy) wait for the owner's OK to be removed.")
note.write_bytes(("\r\n" if crlf else "\n").join(lines).encode("utf-8"))
print("state note closed:", len(lines), "lines |", lines[0][:160])
print(lines[-1][:420])
