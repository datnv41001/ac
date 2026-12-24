"""Run 130 (main session): closes the progress note of run 130 (tmp/r130m-state.txt): the first line (which said «IN PREPARATION,
NO LOCK TAKEN YET») is replaced by a CLOSED line, and the post-release line is appended with the numbers read from the evidence
files (never typed). The seed count is counted in the seeded file of the evidence, not copied from a previous run.
Model: tmp/r129m_state_close.py (three roles in this run: reader, facts, records; run 130 has no documents agent).
Usage: r130m_state_close.py <state file> <W> <HEAD7>"""
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

note, W, HEAD = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].strip()
assert len(HEAD) == 7 and all(c in "0123456789abcdef" for c in HEAD), HEAD
E = W / "evidence" / "AD-61"
raw = note.read_bytes().decode("utf-8")
crlf = "\r\n" in raw
lines = raw.replace("\r\n", "\n").split("\n")
assert lines[0].startswith("RUN 130 (label AD-61a, item AD-61) IN PREPARATION"), lines[0][:60]
labels = dict(line.split("=", 1) for line in (E / "labels-130.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
assert labels["RUN"] == "130" and labels["LABEL"] == "AD-61a" and labels["ITEM"] == "AD-61" and labels["HEAD"] == HEAD, (labels.get("RUN"), labels.get("LABEL"), labels.get("ITEM"), labels.get("HEAD"), HEAD)  # the records commit of run 130 is HEAD: the run makes no item commit
usage = dict(line.split("=", 1) for line in (E / "agents-usage-130.txt").read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
scan = (E / "token-scan-130.txt").read_text(encoding="utf-8").split("\n")
assert scan[1].strip() == "SCAN clean", scan
seeded = (E / "spotcheck-130-seeded.txt").read_text(encoding="utf-8")
SEEDS = seeded.count(" exit 0")
assert SEEDS >= 1 and len([line for line in seeded.split("\n") if line.startswith("RED")]) == SEEDS, (SEEDS, len([line for line in seeded.split("\n") if line.startswith("RED")]))
spot = (W / "tmp" / "r130-spotcheck-stdout.txt").read_text(encoding="utf-8").strip().splitlines()
SPOT = [line for line in spot if re.search(r"\d+ ok, 0 red", line)]
assert SPOT, "the spot check line «N ok, 0 red» was not found"
reports = (E / "agent-130-reports-sha256.txt").read_text(encoding="utf-8").split("\n")
HASHED = len([line for line in reports if line[:64].isalnum()])
REPORTS = len([line for line in reports if "evidence/AD-61/agent-130-" in line and " <- " in line])
assert HASHED == REPORTS + 1 and 3 <= REPORTS <= 9, (HASHED, REPORTS)  # three reports, plus a second report and a saved final message per role at most
LOCAL = timezone(timedelta(hours=7))
now = datetime.now(LOCAL).strftime("%H:%M:%S")
as_of = datetime.fromisoformat(usage["MAIN_AS_OF_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
turn = datetime.fromisoformat(usage["TURN_STARTED_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")


def role_tokens(role):
    """the tokens of a role: one session (`<ROLE>_TOKENS`) or several (`<ROLE>_S<n>_TOKENS`)"""
    one = [int(v) for k, v in usage.items() if k == f"{role}_TOKENS"]
    many = [int(v) for k, v in usage.items() if re.fullmatch(rf"{role}_S\d+_TOKENS", k)]
    assert (one and not many) or (many and not one), (role, one, many)
    return sum(one or many)


def role_uses(role):
    keys = [k for k in usage if k == f"{role}_TOOL_USES" or re.fullmatch(rf"{role}_S\d+_TOOL_USES", k)]
    return sum(int(usage[k]) for k in keys)


ROLES = ("READER", "FACTS", "RECORDS")
assert sum(role_tokens(r) for r in ROLES) == int(usage["SUBAGENT_TOKENS"]), "the roles do not add up to the subagent total"
RELEASE = labels.get("RELEASE", "?")
lines[0] = (f"RUN 130 (label AD-61a, item AD-61) IS CLOSED ({now} on 18/12/2026): lock {labels['LOCK_STARTED'][11:16]} → released "
            f"{RELEASE}, HEAD `{HEAD}` — this note is "
            "HISTORY now. A new arrival reads the memory bullet «Current state after run 130» and the ledger, never this note as a to-do list.")
lines.append(
    f"- {now} POST-RELEASE DONE. Token scan of the whole W: {scan[0].strip()} (clean; the token lives in logs/AD-61a-run-begin.out only). "
    f"Spot check {SPOT[0].strip()}; {SEEDS} seed(s) fired (each RED, exit 0); labels-130.txt written; evidence of run 130 in evidence/AD-61 "
    "(hashes-130.txt). Agent reports + agents-usage-130.txt in the evidence with a sha256 list (tmp/r130m_evidence_agents.py). Usage measured "
    "from the APPLICATION'S records (tmp/r130m_usage.sh <W> → tmp/r130m_usage_evidence.py; sums per request cross-checked against the app "
    f"log's completion events): reader {role_tokens('READER')} tokens / {role_uses('READER')} tool uses; facts {role_tokens('FACTS')} tokens / "
    f"{role_uses('FACTS')} tool uses; records agent {role_tokens('RECORDS')} tokens / "
    f"{role_uses('RECORDS')} tool uses; "
    f"subagents together {usage['SUBAGENT_TOKENS']} tokens; main session {usage['MAIN_TOKENS']} tokens / {usage['MAIN_REQUESTS']} model "
    f"requests / {usage['MAIN_TOOL_CALLS']} tool calls as of {as_of} (over {usage['MAIN_TURNS']} turn(s); the first turn.started after the "
    f"release of run 129 was at {turn} per the app log). The usage file is hashed in hashes-130.txt: do NOT regenerate it. Memory updated "
    "(amc-run-130-closed.md, MEMORY.md, the project-location bullet, feedback files). AD-61 is IN_PROGRESS with its 15-field sheet in section 8 (opened, no code "
    "yet); next: run 131 opens with review 8 no. 16 and rà 32 no. 4, then part one of AD-61 by the sheet; part five waits for the owner's G-9; "
    "«từ chối phải có ghi chú» stays the owner's question.")
note.write_bytes(("\r\n" if crlf else "\n").join(lines).encode("utf-8"))
print("state note closed:", len(lines), "lines |", lines[0][:150])
print(lines[-1][:500])
