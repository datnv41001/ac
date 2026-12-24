"""Run 113: write the message of the records commit and the title of the release from Git and from the facts file of the real write
(no hash or number typed by hand). Runs after the real write and before the records commit.
Usage: r113_messages.py <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, WLOG = Path(sys.argv[1]), Path(sys.argv[2])
T = Path(__file__).parent
E = T.parent / "evidence" / "AD-60"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("rev-parse", "--short", "HEAD")
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 112 records"), HEAD
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r113: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
F = json.loads((E / "closing-facts-113.json").read_text(encoding="utf-8"))
assert F["run"] == 113 and F["code"] == HEAD and F["provisional"] is False, (F["run"], F["code"], F["provisional"])
P, L, J, S = F["pg"], F["lab_journeys"], F["journeys"], F["shards"]
C = F["counters_after"]
assert len(F["pg"]["new"]) == len(P["new"]) and P["pg_passed"] + P["pg_failed"] + P["pg_skipped"] == P["collected"], P
subject = (f"AD-60 run 113 records: measurement of the closing arms on tree {HEAD}: full PostgreSQL suite {P['pg_passed']} passed, "
           f"{P['pg_failed']} failed ({len(P['new'])} new), {P['pg_skipped']} skipped; {J['runnable_files']} browser journey files on the lab branch {L['jl_passed']} passed, {L['jl_skipped']} skipped, {L['jl_failed']} failed")
body = (f"Ledger {M.group(1)} rows, archive +{M.group(2)}, lessons +{M.group(3)}. The rows «Bộ đầy đủ có PostgreSQL», «Sàn test», «Kiểm thử», «Lab», the item row (still IN_PROGRESS), "
        f"«Hạng mục đang làm», «Việc kế», «Kế tiếp», «Lượt trước», the checkpoint, the counters ({C[0]} locked, {C[1]} with progress, {C[2]} failed, {C[3]} without the lock, "
        f"{C[4]} since review 13, {C[5]} since ra 32 no. 3), the schedule row and its totals, the sheet fields 10, 11, 14 and 15 are updated; section 11 gains a risk row for the billing\n"
        f"journey (a stale plan change was accepted once in the preliminary run without the lab env, four parallel shards: {S['shard_passed']} passed, {S['shard_skipped']} skipped, "
        f"{S['shard_failed']} failed) and the row of AD-38 holds the new count ({J['browser_files']} files, {J['server_files']} of them need a running server).\n"
        "No code, no document and no test changed; the model was not called; the default suite was not rerun (the code tree equals the tree of the floor).\n"
        "Next run: close AD-60 at L3 in lab on these two measurements (no rerun when the code tree is unchanged; the module document and the MKT-14 line change in that run).")
(T / "r113-commit-msg-records.txt").write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
title = (f"AD-60 measurement run 113 on tree {HEAD} (full PostgreSQL suite {P['pg_passed']} passed, {P['pg_failed']} failed with {len(P['new'])} new, {P['pg_skipped']} skipped; "
         f"{J['runnable_files']} browser journey files on the lab branch {L['jl_passed']} passed, {L['jl_skipped']} skipped, {L['jl_failed']} failed; no code, no document, no model call); "
         f"AD-60 stays IN_PROGRESS, the closing at L3 in lab is the next run")
(T / "r113-release-title.txt").write_text(title + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {subject[:100]}… | title {len(title)} chars | code {HEAD}")
