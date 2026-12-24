"""Run 130: the message of the records commit, the title of the release and the two-line release text, from the write log,
closing-facts-130.json and the numstat of the STAGED tree (git diff --cached --numstat: r130_c.sh stages the two record
documents BEFORE this tool runs). No hash or number is typed by hand: every number comes from the facts file or the numstat
(the preview's «ledger lines» counts each new or changed row once, the numstat counts every added line, so the two are
related but not equal — both are printed, neither is called the other). The release text reads the «Lượt trước» cell back
from the written ledger the same way tmp/release_text.py does. The workspace W is inferred from the write log
(<W>/logs/AD-61a-write.out); the three files go to <W>/tmp/ next to the other scripts of the run.
Usage: r130_messages.py records <repo> <write log>"""
import json
import re
import subprocess
import sys
from pathlib import Path

assert sys.argv[1] == "records", "mode records"
repo, WLOG = Path(sys.argv[2]), Path(sys.argv[3])
W = WLOG.parent.parent
T = W / "tmp"
F = json.loads((W / "evidence" / "AD-61" / "closing-facts-130.json").read_text(encoding="utf-8"))
assert F["run"] == 130 and F["item"] == "AD-61", (F["run"], F["item"])
EN_ORD = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth",
          11: "eleventh", 12: "twelfth", 13: "thirteenth", 14: "fourteenth", 15: "fifteenth", 16: "sixteenth", 17: "seventeenth",
          18: "eighteenth", 19: "nineteenth", 20: "twentieth"}


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


HEAD = git("log", "-1", "--format=%h")
write = WLOG.read_text(encoding="utf-8")
M = re.search(r"r130: ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", write)
assert M and M.group(4) == "0", write[-200:]
assert HEAD == F["head"] == "7dbd3be", (HEAD, F["head"])  # the records go on top of the records of run 129
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-59 run 129 records"), git("log", "-1", "--format=%s", "HEAD")
NS = {}
for line in git("diff", "--cached", "--numstat", "--", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n"):
    added, removed, name = line.split("\t")
    NS[name] = (int(added), int(removed))
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
# The preview counts each NEW OR CHANGED row once (Closing skips rows equal to an old row); the numstat counts every added
# line, including blank separator lines the sheet brings and the old counterpart of every changed row. So numstat added is
# greater than or equal to the preview number, and neither number is the other (run 129: preview 17 / numstat +17 -41;
# its archive: preview 24 / numstat +32). The exact relations asserted here (main session finding F15):
assert sorted(NS) == sorted([LEDGER, ARCHIVE]), NS
assert NS[ARCHIVE][1] == 0, NS  # the archive only gains lines
assert NS[LEDGER][0] >= int(M.group(1)) and NS[LEDGER][1] <= int(M.group(1)), (NS[LEDGER], M.group(1))
assert NS[ARCHIVE][0] >= int(M.group(2)), (NS[ARCHIVE], M.group(2))
C, I, S = F["counters_after"], F["items"], F["sheet"]
assert C == [130, 128, 2, 45, 7, 31] and I["total"] == 62 and I["done"] == 26 and I["tally"]["IN_PROGRESS"] == 1, (C, I)
assert F["calls"]["before"] == F["calls"]["after"] == 0 and F["fingerprint"]["count"] == 223 and F["fingerprint"]["no_append"] is True, (F["calls"], F["fingerprint"])
assert S["field10"] <= F["caps"][0] and S["field11"] <= F["caps"][1], S
assert F["carried"]["ad070809"] == [2, 2, 2] and F["carried"]["ad575860"] == [2, 2, 2] and F["carried"]["stage"] == 2 and F["carried"]["dec12"] == 1, F["carried"]
subject = (f"AD-61 run {F['run']} records: AD-61 opened by its 15-field sheet in section 8 before any code ({EN_ORD[F['decisions']]} design decision in archive part B, "
           f"{EN_ORD[F['sources']]} sources in part C), item IN_PROGRESS ({I['tally']['IN_PROGRESS']} of {I['total']}); no code, no test, no model call, no fingerprint append "
           f"(tests/ is outside the fingerprint scope)")
body = (f"Ledger numstat +{NS[LEDGER][0]} −{NS[LEDGER][1]} lines, archive numstat +{NS[ARCHIVE][0]} −{NS[ARCHIVE][1]}, lessons +{M.group(3)} "
        f"(git diff --cached --numstat of the staged tree; the preview counted {M.group(1)} new or changed ledger lines and {M.group(2)} new archive rows — "
        f"the preview counts each changed row once, the numstat counts every added line, so the numbers are related but not equal). "
        f"The item opens before any code: the sheet ({S['chars']} characters; field 10 {S['field10']}, field 11 {S['field11']} characters, within {F['caps'][0]} and {F['caps'][1]}) "
        f"stands in section 8 after the sheet of AD-35 with the fifteen labels of the earlier sheets; it splits AD-61 into five parts of one run each "
        f"(raw SQL for the revision cursor and the database-set clock, cross-tenant audit events, error response bodies, instruction text and HTML tags, "
        f"the line-3 sweep last and waiting for the owner's G-9 answer; G-10 is not a condition of any part). The item row is IN_PROGRESS; "
        f"the item count {I['total']}, DONE {I['done']}, OPEN {I['tally'].get('OPEN')}, IN_PROGRESS {I['tally']['IN_PROGRESS']}, BLOCKED-OWNER {I['tally']['BLOCKED-OWNER']}; "
        f"counters after the run {C[0]}, {C[1]}, {C[2]}, {C[3]}, {C[4]}, {C[5]} (derived from the previous row plus one by the closing library). "
        f"No file under app/, migrations/ or tests/ changed, so no test ran (the default suite is due «when code changes»); the floor stays the "
        f"measurement of tree {F['floor_tree']} ({F['floor'][0]} collected, {F['floor'][1]} passed, {F['floor'][2]} skipped, {F['floor'][3]} subtests). "
        f"The lock was taken {F['gap']} minutes after run 129 released it ({F['prev_release']}); model calls before/after: "
        f"{F['calls']['before']}/{F['calls']['after']}; the app reported the schedule `enabled` {F['app']['enabled']}, `{F['app']['status']}` — the "
        f"{EN_ORD[F['ordinal_after']]} consecutive active run, a fact of the automation check of part A. The runtime lock check returns APPROVED at fingerprint "
        f"{F['fingerprint']['fp']} no. {F['fingerprint']['count']} and this run never appends (no file under app/, migrations/ or catalog/ changes). "
        f"The facts of the sheet were verified by command: the author clause of the two pointer triggers, the two clock_timestamp lines of the incident "
        f"trigger, ROUTES of tests/test_error_response_hygiene.py, zero instruction-text or HTML-tag hits in tests/, and innerHTML stands in no module "
        f"script (the app/static scan finds it only in app.js and knowledge.js); the caller-set times (handed_over_at, closed_at, p_now of dunning_run) go to «Chờ chủ dự án» "
        f"as a question for the owner. The carried «Chỉ báo, chưa sửa» and «Bản đọc vẫn báo, chưa sửa» lists move with their counts re-read by command "
        f"(the closing counts of AD-07/08/09 and AD-57/58/60 still {F['carried']['ad070809'][0]} each, the stage-end sentence {F['carried']['stage']}, "
        f"the decision item {F['decisions_ad59_rows']} part-B rows naming AD-59). "
        f"The full ledger read of run {F['run']} ran before the lock (agent-130-read.txt: {F['reader']['lines']} ledger lines of 7dbd3be, "
        f"{F['reader']['tokens']} tokens, {F['reader']['requests']} requests, {F['reader']['tools']} tool uses; no stop request found). "
        f"The closing script was written by a records agent and rehearsed on scratch clones. Facts in $W/evidence/AD-61/closing-facts-130.json; "
        f"logs $W/logs/AD-61a-* (the token-bearing files excluded).\n"
        f"Next run {F['next_run']}: review 8 no. {F['next_review_no']} and the {EN_ORD[F['next_scan_no']]} rà 32 open at the head, then part one of `AD-61` by fields 8, 10 and 11 of the sheet "
        f"(tests first, red on a deliberately weakened copy, green on SQLite and the PostgreSQL lab, matrix row, ruff, default suite when the test count changes).")
for number in (F["head"], F["gap"], F["calls"]["before"], F["calls"]["after"], F["app"]["enabled"], F["fingerprint"]["fp"], F["fingerprint"]["count"],
               NS[LEDGER][0], NS[LEDGER][1], NS[ARCHIVE][0], NS[ARCHIVE][1], M.group(1), M.group(2), M.group(3), S["chars"], S["field10"], S["field11"],
               C[0], C[1], C[2], C[3], C[4], C[5], I["total"], I["done"], I["tally"].get("OPEN"), I["tally"]["IN_PROGRESS"], I["tally"]["BLOCKED-OWNER"],
               F["floor"][0], F["floor"][1], F["floor"][2], F["floor"][3], F["reader"]["lines"], F["reader"]["tokens"], F["reader"]["requests"],
               F["reader"]["tools"], F["decisions"], F["sources"], F["ordinal_after"], F["next_run"], F["next_review_no"], F["next_scan_no"],
               F["caps"][0], F["caps"][1], F["decisions_ad59_rows"], F["carried"]["ad070809"][0], F["carried"]["ad575860"][0], F["carried"]["stage"]):
    assert str(number) in subject + body, number
msg = T / "r130-commit-msg-records.txt"
msg.write_text(subject + "\n\n" + body + "\n", encoding="utf-8", newline="\n")
title = (f"Run {F['run']}: AD-61 opened by its 15-field sheet before code ({F['decisions']} decision, {F['sources']} sources), item IN_PROGRESS; no code, no test, no model call; "
         f"{I['done']} of {I['total']} items DONE, {I['tally']['IN_PROGRESS']} in progress; next run {F['next_run']}: review 8 no. {F['next_review_no']} and the {EN_ORD[F['next_scan_no']]} rà 32, then part one of AD-61")
(T / "r130-release-title.txt").write_text(title + "\n", encoding="utf-8", newline="\n")
ledger = (repo / LEDGER).read_text(encoding="utf-8")
assert re.search(rf"\| Lượt đã lấy khóa, tính dồn \| {F['run']} \|", ledger), F["run"]
lprow = next(line for line in ledger.splitlines() if line.startswith("| Lượt trước |"))
cell = re.match(r"\| Lượt trước \| (.*?) \|\s*$", lprow).group(1)
assert not re.search(r"token=", cell, re.I)
text = T / "r130-release-text.txt"
text.write_text(title + "\n" + cell + "\n", encoding="utf-8", newline="\n")
print(f"records subject: {len(subject)} chars | body {len(body)} chars | title {len(title)} chars | cell {len(cell)} chars | head {HEAD} | numstat ledger {NS[LEDGER]} archive {NS[ARCHIVE]} | preview {M.group(1)}/{M.group(2)}")
