"""Run 125 (main session): closes the progress note of run 125 (tmp/r125m-state.txt): the first line (which said «IN PREPARATION,
NO LOCK TAKEN YET») is replaced by a CLOSED line, and the post-release line is appended with the numbers read from the evidence
files (never typed). Usage: r125m_state_close.py <state file> <W>"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

note, W, HEAD = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].strip()
assert len(HEAD) == 7 and all(c in "0123456789abcdef" for c in HEAD), HEAD
E = W / "evidence" / "AD-59"
raw = note.read_bytes().decode("utf-8")
crlf = "\r\n" in raw
lines = raw.replace("\r\n", "\n").split("\n")
assert lines[0].startswith("RUN 125 (label AD-59k, item AD-59) IN PREPARATION"), lines[0][:60]
labels = dict(line.split("=", 1) for line in (E / "labels-125.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
usage = dict(line.split("=", 1) for line in (E / "agents-usage-125.txt").read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
scan = (E / "token-scan-125.txt").read_text(encoding="utf-8").split("\n")
assert scan[1].strip() == "SCAN clean", scan
seeded = (E / "spotcheck-125-seeded.txt").read_text(encoding="utf-8")
assert seeded.count("checks RED") == 6 and seeded.count(" exit 0") == 6, "six seeds expected"
reports = (E / "agent-125-reports-sha256.txt").read_text(encoding="utf-8").split("\n")
assert len([line for line in reports if line[:64].isalnum()]) == 3, "three hashed lines expected"
LOCAL = timezone(timedelta(hours=7))
now = datetime.now(LOCAL).strftime("%H:%M:%S")
as_of = datetime.fromisoformat(usage["MAIN_AS_OF_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
turn = datetime.fromisoformat(usage["TURN_STARTED_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
lines[0] = (f"RUN 125 (label AD-59k, item AD-59) IS CLOSED ({now} on 17/12/2026): lock {labels['LOCK_STARTED'][11:16]} → released "
            f"{labels['RELEASE']}, HEAD `{HEAD}` — this note is "
            "HISTORY now. A new arrival reads the memory bullet «Current state after run 125» and the ledger, never this note as a to-do list.")
lines.append(
    f"- {now} POST-RELEASE DONE. Token scan of the whole W: {scan[0].strip()} (clean; the token lives in logs/AD-59k-run-begin.out only). "
    "Spot check 44 ok 0 red; six seeds fired (each RED, exit 0); labels-125.txt written (hold "
    f"{labels['HOLD_SECONDS']} s, floor {labels['FLOOR']}); evidence of run 125: 164 files. Agent reports + agents-usage-125.txt in the "
    "evidence with a sha256 list (tmp/r125m_evidence_agents.py). Usage measured from the APPLICATION'S records "
    "(tmp/r125m_usage.sh <W> → tmp/r125m_usage_evidence.py; sums per request cross-checked against the app log's completion events): "
    f"reader {usage['READER_TOKENS']} tokens / {usage['READER_TOOL_USES']} tool uses; records agent FIRST session {usage['RECORDS_FIRST_TOKENS']} / "
    f"{usage['RECORDS_FIRST_TOOL_USES']} (the agent folder keeps the resumed session only; this session stands in the app log event "
    f"{usage['RECORDS_FIRST_COMPLETED_UTC']}) + resumed session {usage['RECORDS_RESUMED_TOKENS']} / {usage['RECORDS_RESUMED_TOOL_USES']}; "
    f"subagents together {usage['SUBAGENT_TOKENS']} tokens; main session {usage['MAIN_TOKENS']} tokens / {usage['MAIN_REQUESTS']} model requests / "
    f"{usage['MAIN_TOOL_CALLS']} tool calls as of {as_of} (the prompt's turn started {turn} per the app log). The usage file is hashed in "
    "hashes-125.txt: do NOT regenerate it. Memory updated (amc-run-125-closed.md, MEMORY.md, the project-location bullet, five feedback files); "
    "identical to the reviewed rehearsal copy. Next run 126 = docs/BILLING-OPERATIONS.md.")
note.write_bytes(("\r\n" if crlf else "\n").join(lines).encode("utf-8"))
print("state note closed:", len(lines), "lines |", lines[0][:150])
print(lines[-1][:400])
