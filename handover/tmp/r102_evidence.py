"""Run 102: copy evidence into $W/evidence/AD-60/ and write summary-lines-102.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r102_evidence.py <repo> <W> <agent folder>"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
LABEL, RUN = "AD-60k", 102
F = json.loads((E / "closing-facts-102.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-102.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
begin = (W / "logs" / f"{LABEL}-run-begin.out").read_text(encoding="utf-8", errors="replace")
secret = re.search(r"token=(\S+)", begin).group(1)
assert len(secret) >= 12
N, FL, T, J, D, CA, CB, G, S = F["review"], F["floor"], F["facts"], F["journey"], F["default"], F["counters_after"], F["counters_before"], F["grown"], F["steps"]
CODE, P1, P2, FAILED, SOLO = F["code"], F["page1"], F["page2"], F["failed"], F["solo"]
SECS = D["seconds"].replace(".", ",")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def read(path):
    return path.read_bytes()


suite_end = (W / "logs" / f"{LABEL}-default.log").stat().st_mtime
dry = sorted((W / "logs").glob("AD-60k-r102-dry*.log"), key=lambda p: p.stat().st_mtime)
kinds = {}
drylog = b""
for path in dry:
    text = path.read_text(encoding="utf-8", errors="replace")
    tail = [line for line in text.split("\n") if line.strip()]
    when = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%H:%M:%S")
    if "problems 0" not in text:
        kind = "stopped before a preview: " + (tail[-2][:110] if len(tail) >= 2 else "")
    elif path.stat().st_mtime < suite_end:
        kind = "provisional: read a placeholder of the default-suite log while the suite was still running"
    else:
        kind = "against the real default-suite log (below the floor by one)"
    kinds[path.name] = kind
    drylog += f"--- {path.name} (written {when}; {kind}; last line): {tail[-1][:120] if tail else ''}\n".encode("utf-8")
assert len(dry) == 7 and sum("problems 0" in p.read_text(encoding="utf-8", errors="replace") for p in dry) == 4, sorted(kinds.items())
# The preview of the real write against the last complete dry run: only the hour of the write may differ.
last_dry = (W / "tmp" / "r102_preview_dry7.txt").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
written = (W / "tmp" / "r102_preview_write.txt").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert len(last_dry) == len(written) == 37, (len(last_dry), len(written))  # 18 ledger rows, 5 archive lines, 1 lesson line and the block names
differ = [(a, b) for a, b in zip(last_dry, written) if a != b]
hour_only = [(a, b) for a, b in differ if a.replace("02:42", "02:43") == b]
minutes = [(a, b) for a, b in differ if (a, b) not in hour_only]
assert len(differ) == 9 and len(hour_only) == 8 and len(minutes) == 1 and minutes[0][0].startswith("| 2026-12-14, 23:44 đến 02:42 ") \
    and minutes[0][0].replace("02:42", "02:43").replace("Lượt giữ khóa 177 phút", "Lượt giữ khóa " + str(F["lock_minutes"]) + " phút") == minutes[0][1], (len(differ), len(hour_only))
same_after_hour = True  # eight rows differ by the hour of the write only; the archive journal row also by the minutes the lock was held
printed = ("===== every change of every changed row, complete dry run 4 (provisional), read before the write =====\n").encode("utf-8") + (W / "tmp" / "r102-changes.txt").read_bytes() \
    + ("\n===== every change of every changed row, complete dry run 7 (real suite log), read before the write =====\n").encode("utf-8") + (W / "tmp" / "r102-changes7-new.txt").read_bytes() \
    + (f"\n===== the real write against dry run 7: {len(differ)} of 37 lines differ: {len(hour_only)} only by the hour of the write (02:42 -> 02:43), "
   f"the archive journal row also by the minutes the lock was held (177 -> {F['lock_minutes']}) =====\n").encode("utf-8")
logs = [f"{LABEL}-journey-red.log", *[f"{LABEL}-journey-{n}.log" for n in ("1", "2", "2b-unpatched", "3")], f"{LABEL}-journey-old.log", *[f"{LABEL}-single-{n}.log" for n in ("1", "2", "3")]]
assert all((W / "logs" / name).exists() for name in logs)
copies = {
    "preview-102.txt": read(W / "tmp" / "r102_preview_write.txt"), "lock-102.txt": read(W / "logs" / f"{LABEL}-lock.txt"),
    "prelock-102.log": read(W / "logs" / f"{LABEL}-prelock.log"), "prewrite-102.log": read(W / "logs" / f"{LABEL}-prewrite.log"),
    "release-102.txt": read(W / "tmp" / "r102-release.txt"), "shape-records-102.log": read(W / "logs" / f"{LABEL}-shape.log"),
    "model-before-102.txt": read(W / "logs" / f"{LABEL}-model-before.txt"), "model-after-102.txt": read(W / "logs" / f"{LABEL}-model-after.txt"),
    "r102-write-102.log": read(W / "logs" / f"{LABEL}-r102-write.log"), "backup-102.log": read(W / "logs" / f"{LABEL}-backup.log"),
    "dry-runs-102.log": drylog, "rows-printed-102.txt": printed, "guard-args-102.txt": b"r72_guard.py <repo> <lab/RUN.lock> 102 100 2 27 3 3 62 23\n",
    "default-102.log": read(W / "logs" / f"{LABEL}-default.log"), "ruff-102.log": read(W / "logs" / f"{LABEL}-ruff-1.log"),
    "fp-check-102.log": read(W / "logs" / f"{LABEL}-fp-check-pre.log"), "run-status-102.log": ("run lock: item=AD-60 started=2026-12-14T23:44:55 age=169 minutes (read at 02:33, before the short close; token withheld)\n").encode("utf-8"),
}
# The evidence folder is shared by the runs of AD-60, so every copy carries its run label: the first run of this tool wrote journey-N.log
# over the files of run 100 (repaired by r102_restore_evidence.py and r102_restore_evidence2.py).
for name in logs:
    copies[("journey-102-" + name.split("journey-")[1]) if "journey-" in name else name] = read(W / "logs" / name)
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
report = (agent / "output.txt").read_bytes()
assert str(N["lines"]) in report.decode("utf-8", errors="replace") and meta["totalTokens"] == N["agent"]["agent_tokens"] and meta["totalToolUseCount"] == N["agent"]["agent_tool_uses"], (meta["totalTokens"], N["agent"])
copies["ledger-read-report-102.txt"] = report
copied = 0
WITHHELD = [0]
for name, data in copies.items():
    if name == "prelock-102.log":
        data = re.sub(rb"keys: [A-Z_ ]+", b"keys: <names withheld>", data)
    if name == "preview-102.txt":
        assert f"ghi lúc {LABELS['AT']} ngày".encode("utf-8") in data, name
    if name == "default-102.log":
        data, WITHHELD[0] = re.subn(rb"'password': '[0-9a-f]+'", b"'credential': '<synthetic fixture value withheld>'", data)
        assert WITHHELD[0] >= 1, WITHHELD
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
TOOLS = []
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r102[a-z0-9_]*\.(py|txt)$", path.name):
        data = path.read_bytes()
        assert secret.encode() not in data, path.name
        (E / path.name).write_bytes(data)
        TOOLS.append(path.name)
        copied += 1
assert {"r102.py", "r102_spotcheck.py", "r102_hash_flow.py", "r102_evidence.py", "r102_prewrite.py", "r102_changes.py", "r102_patch_close3.py", "r102_patch_js.py", "r102_patch_test.py"} <= set(TOOLS), sorted(TOOLS)
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
item = git("log", "-1", "--format=%h %ad", "--date=format:%Y-%m-%d %H:%M:%S", "HEAD~1")
numstat = [line for line in git("show", "--numstat", "--format=", "HEAD").split("\n") if line.strip()]
itemstat = git("show", "--stat", "--format=", "HEAD~1")
SPOT = (E / "spotcheck-102.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 30 ok, 0 failed | []", SPOT
held = int(re.search(r"age=([0-9]+) minutes", (W / "logs" / f"{LABEL}-release.log").read_text(encoding="utf-8")).group(1))
scan = (E / "token-scan-102.txt").read_text(encoding="utf-8")
scanned = int(re.search(r"files scanned (\d+)", scan).group(1))
agent_start = datetime.datetime.fromisoformat(meta["createdAt"].replace("Z", "+00:00")).astimezone()
agent_back = datetime.datetime.fromisoformat(meta["completedAt"].replace("Z", "+00:00")).astimezone()
NS = {line.split("\t")[2].split("/")[-1]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in numstat}
LESSON = int(re.findall(r"(?m)^(\d+)\. ", (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8"))[-1])
assert LESSON == 150 and NS == {"AMC-AUTO-DEV-LEDGER.md": (18, 18), "AMC-AUTO-DEV-ARCHIVE.md": (5, 0), "AMC-AUTO-DEV-LESSONS.md": (1, 0)}, (LESSON, NS)
floor = next(r for r in (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n") if r.startswith("| Sàn test |"))
LOST = "Trước đó, lượt giao diện phần một của AD-60: `app/static/influence-desk.js`"
BACK = f"Trước đó, lượt 22:52 ngày 14/12/2026 trên cây sạch `{P1}` (giao diện phần một của AD-60: `app/static/influence-desk.js`"
assert floor.count(LOST) == 0 and floor.count(BACK) == 1
solo_secs = ", ".join(SOLO[n][4].replace(".", ",") for n in ("1", "2", "3"))
out = [
    f"RUN {RUN} ({LABEL}, item {F['item']} IN_PROGRESS): page part three of AD-60 on `#/influence` (the agreement-line block of the execution panel of a handed-over brief) with its Chromium journey; item commit {item} (three files: page script, page style, journey file); records `{head}`.",
    f"took the lock {F['lock']} on {F['lock_day']} and released {LABELS['RELEASE']} ({held} minutes measured by the release tool; the turn STALLED with the lock held from {F['stall']['stall_from']} to {F['stall']['resumed']}: no write was in progress, the tree stayed clean, and the run was closed short when it resumed); no Python change, no fingerprint appended, {F['calls']['calls']['after']} model calls (the model container is not running).",
    "what the block lets its users do: staff (from the editor role) add an agreement line on a prospect (consent form, the digest of the copy the client saw, a fee in digits, its currency and unit), make a new revision from the revision number and digest the page shows, record the contract sent outside and then signed; the client's contact approves by the revision and digest shown next to the line after ticking a box that names them.",
    "the page tells the server's order: the button «Ghi đã ký» appears only after the client approved the current revision; a signed line has no form and no button; the approval form appears only while no approval counts for the current revision; an approval of a revision that moved on is refused («changed»), the line is read again and focus returns to «Ghi duyệt».",
    f"journey: red on the committed page (the panel held two blocks); on the new page {T['journey_runs']} runs: run 1 the third journey alone passed ({J['first'][4]} s); runs 2 and 2b red ({T['page_defects']} defects of the page, {T['test_faults']} fault of the test each: new constants FEE, FEE2, FEE3 took the names the journey of part one uses; run 2b repeated run 2 because the patch of the test file had refused to write); run 4 all three journeys passed ({J['all'][1]} passed, {J['all'][4]} s): "
    f"{F['shots']} pictures at 1440, 820 and 390 px, light and dark, keyboard; {F['readings']} contrast readings; time from click to the changed card (ms, synthetic data): add line {S['add_line_to_card_ms']}, stale approval to the re-read card {S['stale_approval_to_card_ms']}, approve {S['approve_to_card_ms']}. The machine was loaded by another project's video render, so these times are slower than those of parts one and two.",
    f"the existing journey `tests/browser_influence.py` ran again on the new tree: {J['old'][1]} passed ({J['old'][4]} s).",
    f"DEFAULT SUITE BELOW THE FLOOR BY ONE (SQLite, AMC_TEST_PG unset, clean tree `{CODE}`, ended {F['suite_at']}): {FL[0]} collected, {D['passed']} passed, {FAILED} failed, {D['skipped']} skipped, {D['subtests']} subtests, exit {D['exit']} ({SECS} s). The floor keeps {FL[1]} passed. The failing test is `tests/test_review_lifecycle.py::test_exact_version_and_independent_rights[sqlite]` in a file this run did not touch (got ['approved', 'comment'], expected ['comment', 'approved']): the known coarse-clock risk of ledger section 11 (two review events with one timestamp, history sorted by a random id for the rest), met for the second time (first at run 01:19 on 12/12/2026). Run alone three times afterwards: 3 passed ({solo_secs} s). The root cause was NOT fixed in this run: it is the first work of run 103 under AD-54 (deterministic regression test, root fix, fingerprint, lab, the whole default suite again, both runs recorded).",
    "the «Trước đó» link of the floor row that the script of run 101 broke is repaired (an asserted swap; whole-row comparison in the spot check: new head + «Trước đó, lượt » + the old row with its head demoted and the link repaired).",
    "read before the write: a tool of this run ($W/tmp/r102_changes.py) printed every change of every changed row of the dry-run preview against the committed documents (common prefix and suffix cut, the middle printed whole); all 18 changed ledger rows and the 5 archive lines and the lesson were read in the last complete dry run; the preview of the real write differed from that dry run in "
    + str(len(differ)) + " of 37 lines: " + str(len(hour_only)) + " only by the hour of the write, the archive journal row also by the minutes the lock was held (177 -> " + str(F["lock_minutes"]) + ").",
    f"decision (archive part B): the agreement card shows the revision read, the digest in full, the contract step and the approval that counts; signing only after the client's approval; one approval form, shown only while it can be used; fees as digits, not formatted per market.",
    "Carried design questions (still open for the owner or the next ra 32): no path to correct a declared figure before reconciliation (decide before the page of part five); dates, addresses and phone numbers of a letter count as figures of the scope check (run 94).",
    f"counters {CA} (before {CB}): review 8 no. {N['review_no'] + 1} opens at the head of run {N['next_review_run']}, ra 32 no. 4 at the head of run {N['next_r32']} (each failed or lockless run moves them by one run).",
    f"records: ledger {NS['AMC-AUTO-DEV-LEDGER.md'][0]} rows changed (18: current work, next work, the journal row, schedule, floor row, four counters, checkpoint, the AD-60 row, four sheet fields, the risk row of section 11, the test row, the tail of next steps), archive {NS['AMC-AUTO-DEV-ARCHIVE.md'][0]} lines (1 journal row, 1 decision row, 3 measure rows), lesson {LESSON}; sheet fields 10 and 11 grew by {G['10']} and {G['11']} characters (caps 700 and 500).",
    "records commit: " + head + " | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat),
    "item commit: " + item + " | " + " | ".join(line.strip() for line in itemstat.split("\n") if "|" in line or "changed" in line),
    f"checks: spot check {SPOT} (its own first run had two wrong checks of mine: a trailing newline in a Git hash comparison and a row-end phrase that ignored the two cells after the status; both checks were corrected, no record was changed); guard clean; shape ok; token scan clean ({scanned} files); dry runs: {len(dry)} before the real write ({sum('stopped' in k for k in kinds.values())} stopped before a preview, {sum('provisional' in k for k in kinds.values())} complete against a placeholder, {sum('real' in k for k in kinds.values())} complete against the real log).",
    f"the evidence copy of the default-suite log withholds {WITHHELD[0]} password values (key renamed to credential, value replaced) that pytest printed in the header of the failed test (random values of the fixture accounts in the throwaway SQLite database, not real credentials); the log in $W/logs keeps them; a later run of the suite should print tracebacks short.",
    "NOT run in this run: the PostgreSQL lab suite and mutations (no Python change); the root fix of the red test (owed); page parts four and five, the module document and the L3 closing of AD-60.",
    "limits: the lock was held 179 minutes because the turn stalled (the rule of sixty minutes was broken by the stall, not by work: the short close took 12 minutes after the resume); the label of the model-count file «before» of this run said «after … end of the run» (written from the template of the after file) and was corrected to «before … start of the run» before the evidence copy, the number 0 unchanged; the same wrong label stays in the evidence of runs 100 and 101 (model-before-100.txt, model-before-101.txt), not edited; ruff over the whole repository reports findings in `engineering/ops-cloud` and `research/sales_advice` that this run does not touch; the decision row of run 101 keeps its ISO date (the archive only gains lines); local `main` only, nothing pushed; the before-file time of the stall (00:10) is the mtime of the last tool output before it.",
    f"ledger read: the whole ledger ({N['lines']} wrapped lines) was read by one read-only agent (report copied as ledger-read-report-102.txt; started {agent_start.strftime('%H:%M:%S')}, back {agent_back.strftime('%H:%M:%S')}, {round(meta['totalDurationMs'] / 1000)} s, {meta['totalTokens']} tokens, {meta['totalToolUseCount']} tool uses); the main session did not read the whole ledger itself: it proved identity by delta and read every row it changed.",
    f"left for the next runs: run 103 under AD-54 fixes the root of the coarse-clock ordering; then page part four (tasks) and part five (outcomes) of `#/influence` (model `$W/tmp/r102.py`; journey helpers in one function `tools`), `docs/INFLUENCE-OPERATIONS.md`, close AD-60 at L3 in the lab (all browser journeys and the full PostgreSQL suite).",
]
assert not any(secret in line for line in out)
(E / "summary-lines-102.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines;", copied, "files copied;", len(TOOLS), "tools; agent:", agent.name, round(meta["totalDurationMs"] / 1000), "s; dry kinds:", sorted(kinds.values()))
