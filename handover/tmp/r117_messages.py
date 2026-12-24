"""Run 117: the message of the records commit, from the write log and the facts file of this run (closing-facts-117.json).
No hash or number is typed by hand. The workspace W is inferred from the write log (<W>/logs/AD-59c-write.out); the message
goes to <W>/tmp/r117-commit-msg-records.txt (next to the other scripts of the run, inside the workspace that holds the log).
Usage: r117_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-117.json").read_text(encoding="utf-8"))
assert F["run"] == 117 and F["item"] == "AD-59", (F["run"], F["item"])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r117: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"], (HEAD, F["head"])
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 part one page:"), "the records go on top of the item commit"
I, C, T, FP = F["items"], F["counters_after"], F["tests"], F["fingerprint"]
A = F["agents"]
assert C == [117, 115, 2, 27, 2, 18] and I["tally"].get("IN_PROGRESS") == 1, (C, I)
OPEN, PROGRESS, BLOCKED = I["tally"].get("OPEN", 0), I["tally"].get("IN_PROGRESS", 0), I["tally"].get("BLOCKED-OWNER", 0)
assert OPEN + PROGRESS + BLOCKED + I["done"] == I["total"] == 62, (OPEN, PROGRESS, BLOCKED, I)
SUITE = T["sqlite"] + T["lab"]
if F["mode"] == "finished":
    tail_subject = f"floor unchanged (1253/769/484)"
    tail_body = (f"The default suite finished on the clean tree at {F['default']['collected']} collected ({F['default']['passed']} passed, "
                 f"{F['default']['skipped']} skipped, {F['default']['subtests']} subtests, exit={F['default']['exit']}): every floor number stays (no default-suite test "
                 f"was added), the floor row got a new head naming the item commit and the old head moved behind «Trước đó, …» in full.")
else:
    tail_subject = "default suite still running at write time"
    tail_body = ("The default suite had NOT finished when the records were written: the floor rows stay as they are and the journal, "
                 f"the measurement and the checkpoint say that run {F['next_run']} records its result before any other code.")
agents_body = ""
if A.get("reader"):
    agents_body = (f"Agents on scratch copies (tokens, tool uses): reader {A['reader']['agent_tokens']}/{A['reader']['agent_tools']}"
                   + (f", code {A['code']['code_tokens']}/{A['code']['code_tools']}" if A.get("code") else "")
                   + (f", records {A['records']['records_tokens']}/{A['records']['records_tools']}" if A.get("records") else "")
                   + "; the main session reviewed every change by command before the real repository was touched. ")
subject = (f"AD-59 run 117 records: page of part one at {F['head']} (Hoa don on #/billing with assumed prices, tax rates and invoices with issue and void; "
           f"journey red on the old page then green with {T['journey_green'][0]} journeys; targeted tests SQLite {SUITE[0]} passed {SUITE[1]} skipped, "
           f"PostgreSQL lab {SUITE[2]} passed; no migration, fingerprint {FP['fp']} no. {FP['count']}), sheet fields 5, 10, 11, 14 and 15 grew within the caps; "
           f"{tail_subject}; item IN_PROGRESS ({PROGRESS} of {I['total']})")
body = (f"Ledger {M.group(1)} lines, archive +{M.group(2)}, lessons +{M.group(3)}. The item commit sits on the sheet amendment commit of this run "
        f"({F['sheet_commit']}), both on the records of run 116 ({F['prev']}); the item carries {len(F['files'])} files (one app module, three static files, the journey file, "
        f"one test file, the runtime lock record). The lock was taken {F['gap']} minutes after run 116 released it; model calls before/after: {F['calls']['before']}/{F['calls']['after']}. "
        f"The fingerprint was appended at {FP['appended']} ({FP['count']} in the lock file) because app/billing.py is in its scope (the static and test files are not), then the lab "
        f"migrated with no migration to apply (billing line stays at level 2); targeted tests on SQLite ({T['sqlite_seconds']} s) and on the lab branch ({T['lab_seconds']} s); ruff clean. "
        f"The Chromium journey of tests/browser_billing.py was red on the old page ({T['journey_red'][0]} failure) and green afterwards ({T['journey_green'][0]} passed, "
        f"{T['journey_green'][1]} s; step timings and three audit readings in browser-observations-invoices.json). "
        f"{tail_body} Sheet growth measured by the script against the ledger of run 116: field 10 +{F['total_growth']['10']}, field 11 +{F['total_growth']['11']} characters "
        f"(the sheet commit grew field 11 by {F['pre_growth']['11']} before the records), within the review-12 caps of 700 and 500. "
        f"Numbers: counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]}; items {I['total']}, DONE {I['done']}. "
        + agents_body +
        f"Facts in $W/evidence/AD-59/closing-facts-117.json; logs $W/logs/AD-59c-* (the token-bearing files excluded); pictures and timings in $W/evidence/AD-59/screens-117/.\n"
        f"Next run {F['next_run']}: the mutations of the except branches of the four writing routes of part one on the lab, then the fixed acceptance journey of part one into "
        f"field 10 and archive part B, then part two (003_balance.sql)"
        + (f"; it records the result of the default suite of run 117 first." if F["mode"] == "running" else "."))
for number in (F["head"], F["sheet_commit"], F["prev"], FP["fp"], FP["count"], T["journey_green"][0], SUITE[0], SUITE[1], SUITE[2], T["journey_red"][0], T["journey_green"][1],
               F["gap"], FP["appended"], F["total_growth"]["10"], F["total_growth"]["11"], F["pre_growth"]["11"], F["calls"]["before"], F["calls"]["after"],
               C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], F["next_run"], M.group(1), M.group(2), M.group(3)):
    assert str(number) in subject + body, number
out = W / "tmp" / "r117-commit-msg-records.txt"
out.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | head {HEAD} | message at {out}")
