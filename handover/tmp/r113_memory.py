"""Run 113: replace the head of the state bullet of the memory note (the part before the tail's anchor) with the state after run 113; the
tail from that anchor on is kept byte for byte. The new head must not hold the anchor at all. Numbers come from the closing facts, the
labels, the spot checks, Git and the files. Backups go to $W/logs/memory-before-r113/. MEMORY.md is not changed.
Usage: r113_memory.py <memory dir> <W> <repo>"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
ANCHOR = "Review findings to carry:"
F = json.loads((E / "closing-facts-113.json").read_text(encoding="utf-8"))
assert F["run"] == 113 and F["counters_after"] == [113, 111, 2, 27, 6, 14] and F["head"]["backup"] == "ec7f755" and F["provisional"] is False, (F["run"], F["counters_after"], F["head"])
spot = re.search(r"run 113 spot check on Git HEAD \w+: (\d+) ok, (\d+) red", (E / "spotcheck-113.txt").read_text(encoding="utf-8"))
seeded = re.search(r"RESULT: seeded copies: (\d+) ok, (\d+) red", (E / "spotcheck-113-seeded.txt").read_text(encoding="utf-8"))
assert spot and spot.group(2) == "1" and "RED   journal row of this run" in (E / "spotcheck-113.txt").read_text(encoding="utf-8") and seeded, (spot, seeded)
labels = dict(line.split("=", 1) for line in (E / "labels-113.txt").read_text(encoding="utf-8").strip().split("\n"))
assert labels["DAY"] == "2026-12-15" and labels["AT"] == F["at"] and labels["STARTED"] == "13:58", labels
day = f"{labels['DAY'][8:10]}/{labels['DAY'][5:7]}/{labels['DAY'][:4]}"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout


head = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 113 records:")
dries = sorted(p.name for p in (W / "tmp").glob("r113-dry-*.out"))
ran = [n for n in dries if "dry run complete" in (W / "tmp" / n).read_text(encoding="utf-8")]
stopped = sorted(set(dries) - set(ran))
sec = lambda s: int(s[0:2]) * 3600 + int(s[3:5]) * 60 + int(s[6:8])
LOCK_SECS = sec(labels["RELEASE"]) - sec(F["lock"][len("started="):][11:])
P, L, J, S, N, AG, HG, C, A = F["pg"], F["lab_journeys"], F["journeys"], F["shards"], F["facts"], F["agent"], F["helper"], F["counters_after"], F["agent_after"]
assert (P["collected"], J["browser_files"], J["server_files"], J["runnable_files"], J["journey_collected"], S["shard_failed"]) == (1238, 45, 8, 37, 56, 2), (P, J, S)
assert P["pg_passed"] + P["pg_failed"] + P["pg_skipped"] == P["collected"] and L["jl_passed"] + L["jl_failed"] + L["jl_skipped"] == J["journey_collected"], (P, L)
since = f"{C[0]} with the lock, {C[1]} with progress, {C[2]} failed (runs 71 and 98), {C[3]} without the lock, {C[4]} since review 13, {C[5]} since ra 32 #3"
FAILED_NAMES = "; ".join(f"`{t}`" for t in L["failed"])
text = (
    f"- Current state after run 113 ({day} {labels['AT']}, HEAD `{head}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 113 (`AD-60t`, item `AD-60`) WAS THE MEASUREMENT RUN OF THE CLOSING OF AD-60: no code, no document and no test changed, no commit of the item, no model call; AD-60 STAYS IN_PROGRESS; run 114 closes. "
    f"REPAIR FIRST (run 114, inside its records commit): THE JOURNAL ROW OF RUN 113 IN `docs/AMC-AUTO-DEV-ARCHIVE.md` HAS FIVE CELLS FOR SIX COLUMNS (caught by the spot check after the release; the guard and the shape check do not count cells): the cell «Commit» reads «không có commit của hạng mục; `$W/logs/AD-60t-pg-full-1.log`, …» and so holds the test evidence, the cell «Test» holds «Lượt 114: …», «Việc kế» is empty; fix = insert ` | commit ghi sổ của lượt 113` right before the backticked log list, so that Commit = «không có commit của hạng mục; commit ghi sổ của lượt 113», Test = the log list, Việc kế = «Lượt 114: …»; count the cells of every new journal row in the spot check of each run (six cells, five « | »). "
    f"(1) FULL DEFAULT SUITE ON THE POSTGRESQL LAB BRANCH (`AMC_TEST_PG=1`, lab env sourced in a subshell), clean tree `{F['code']}` (= the code tree of the floor `4161326`): {P['collected']} collected, {P['pg_passed']} passed, {P['pg_failed']} failed ({len(P['new'])} new; the known AD-44 three: `test_business_authority_paths.py::test_compatible_business_writers_share_authority_and_revision[postgres]`, `test_production_studios.py::test_restricted_production[False]`, `test_production_studios.py::test_predecessor_can_still_serve_approved_v1`), {P['pg_skipped']} skipped, {P['pg_subtests']} subtests ({P['pg_seconds']} s by pytest, {P['pg_wall']} s wall), exit {P['pg_exit']}; the run before it was run 73 (tree `3f627c5`: 1123 passed, 3 failed, 4 skipped). Log `$W/logs/AD-60t-pg-full-1.log` (run with `-q` only: no skip places named; long tracebacks). Map progress characters to test ids while it runs: `$W/tmp/r113_progress.py <log> $W/tmp/r113-full-collected.txt`. "
    f"(2) BROWSER JOURNEYS `tests/browser_*.py` ARE OUTSIDE THE DEFAULT SUITE (AD-38; the default suite collects 1238 tests from 179 files, none of them `browser_*`): {J['browser_files']} files; {J['server_files']} read `AMC_BROWSER_TEST_URL` at import and run only against a live server in CI (browser_c3, browser_c3_task, browser_catalog, browser_claim_desk, browser_knowledge, browser_knowledge_center, browser_objectives, browser_premium_ui; `$W/tmp/r113-journey-excluded.txt`); the other {J['runnable_files']} files collect {J['journey_collected']} tests. ON THE LAB BRANCH (lab env, `AMC_TEST_PG=1`, ONE sequential process started right after the PostgreSQL suite by `$W/tmp/r113_labjourneys.sh`): {L['jl_passed']} passed, {L['jl_skipped']} skipped, {L['jl_failed']} failed ({L['jl_seconds']} s){'' if not L['failed'] else ': ' + FAILED_NAMES}. Log `$W/logs/AD-60t-journeys-lab-1.log`. "
    f"A PRELIMINARY RUN WITHOUT THE LAB ENV IN FOUR PARALLEL SHARDS (`$W/tmp/r113_shard.sh`, logs `AD-60t-journeys-shard-1..4-1.log`) gave {S['shard_passed']} passed, {S['shard_skipped']} skipped, {S['shard_failed']} red: `browser_research_instruction.py` (its `postgres_api()` asserts the dialect: RED, not skipped, without the lab env) and `browser_billing.py` step 4 (the stale page's plan change was ACCEPTED with «Đã ghi gói chờ» instead of 409: once, under 4-way load; passed alone in {F['billing']['billing_alone_seconds']} s; risk row in section 11 for AD-08; the server compares `body.version` at `app/billing.py:238`, the page sends `x.version` of its last `load()` at `app/static/billing-desk.js:160`; root cause not determined). Journeys write `knowledge-browser-evidence/` into the repo root (not ignored): run `git status` after journeys (moved to `$W/logs/AD-60t-knowledge-browser-evidence/`). "
    f"LESSON OF THE RUN: a closing that needs two long suites (the full PostgreSQL suite takes about {P['wall_minutes']} minutes under load) is split into a measurement run and a writing run; take the lock only when no suite is running, and chain the second arm to the exit file of the first so no time is lost. The lock was held {LOCK_SECS} seconds. "
    f"READERS (Explore): the ledger reader read {N['lines']} wrapped lines ({AG['agent_tokens']} tokens, {AG['agent_tool_uses']} tool uses, {AG['agent_seconds']} s; it answered {A} minutes AFTER the lock was taken, while the PostgreSQL suite ran and before any write; identity proven by wrapping `git show <previous records>:ledger` again); a second Explore agent found the commands and tools of earlier closings ({HG['helper_tokens']} tokens, {HG['helper_tool_uses']} tool uses). {F['remarks']['memory']} "
    f"Spot check of the committed records: {spot.group(1)} ok, {spot.group(2)} red (seeded copies: {seeded.group(2)} red). Counters now {since}. NEXT review 8 (#14) OPENS run {N['next_review_run']} (counter {C[4]} after run 113), next ra 32 (#4) at the head of run {N['next_r32']}. Items 62, DONE 24, OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER 3. Lock {labels['STARTED']}:{F['lock'][-2:]} -> {labels['RELEASE']} (run-end with the token of this run); the scheduled prompt of run 113 came before {F['prompt_before'][:5]} and the lock was taken {F['gap']} minutes after run 112 released. "
    f"Tools of run 113 in `$W/tmp`: `r113.py <repo> <W> [--dry] [--provisional] --agent-meta <metadata.json> --helper-meta <metadata.json>` (measurement run of a closing; a provisional dry run reads placeholder numbers to test the anchors before the suites end), `r113_b.sh` (prewrite, real write, shape, guard, records commit, backup, release), `r113_prewrite.py`, `r113_messages.py`, `r113_spotcheck.py`, `r113_progress.py`, `r113_labjourneys.sh`, `r113_shard.sh`, `r113_shards.py`, `r113_spans.py` (UTF-8 safe spans around anchors), `r113_rowsay.py`, `r113_cutread.py`. Dry runs: {len(ran)} through, {len(stopped)} stopped on faults of the script. "
    f"TOOL HAZARDS OF THIS TURN: `for line in <str>` iterates CHARACTERS (split first: a list of file names became a list of characters); `cut -c` splits UTF-8 bytes; a heredoc holding double quotes broke the bash line (use the Write tool for files); the helper `c.fact(...)` returns its dict: keep it in a name, do not re-read keys from another dict; the reader may answer after the lock when it is started right before `run-begin`. "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page parts at `152d649`, `1843293`, `68762f4`, `e7c2ee0`, `0a26104`, withdrawal code at `aa8953a`, page button at `4161326`, module document at `2932153`, status line at `e781faa`. "
    f"NEXT (run {N['next_run']}, lock `AD-60`): first repair the journal row of run 113 (six cells, see above) inside the records commit; then CLOSE AD-60 AT L3 IN LAB on the two measurements of run 113 (row «Bộ đầy đủ có PostgreSQL» and the journal; models `$W/tmp/r79.py`, `r86.py`, sheet move to archive part E with CLOSING, RESULT and «Thách thức dành cho người phản biện»): do NOT rerun the two suites when the code tree is unchanged; compare field 10 with the test files by command before writing the level reached; change in that closing run the sentence «`AD-60` chưa đóng» of `docs/INFLUENCE-OPERATIONS.md` (D7 and D49) and the MKT-14 line of the two status documents; item row DONE; then AD-59. "
    "Still open for the owner: no path to correct a RECONCILED outcome; the short blocker row of section 11; the wording «ghi ở lượt» with a time (three time labels of «Sàn test» are inside runs 110, 109 and 102); the cadence (CronList shows */30 where the prompt says 15 minutes); the billing journey anomaly (section 11). Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check. "
)
note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1 and lines[hits[0]].startswith("- Current state after run 112 ("), hits
old = lines[hits[0]]
assert old.count(ANCHOR) == 1 and old.count("Owner decisions still open:") == 1 and "r113" not in old
tail = old[old.index(ANCHOR):]
assert text.rstrip().endswith("scope check.") and not text.endswith(ANCHOR) and text.count(ANCHOR) == 0
backup = W / "logs" / "memory-before-r113"
if backup.exists():  # a second attempt after a failed assert: the note was put back from this backup first
    assert (backup / "amc-project-location-and-env-caveats.md").read_bytes() == note.read_bytes(), "the note differs from its backup"
else:
    backup.mkdir()
    (backup / "memory-index").mkdir()
    shutil.copy2(note, backup / "amc-project-location-and-env-caveats.md")
    shutil.copy2(MEM / "MEMORY.md", backup / "memory-index" / "MEMORY.md")
index_before = (MEM / "MEMORY.md").read_bytes()
lines[hits[0]] = text + tail
note.write_bytes(eol.join(lines).encode("utf-8"))
after = note.read_bytes().decode("utf-8").split(eol)
check = [line for line in after if line.startswith("- Current state after run ")]
assert len(check) == 1 and check[0].count(ANCHOR) == 1 and check[0].endswith(tail) and check[0][len(text):] == tail and "\n" not in check[0] and "\r" not in check[0], (len(check), check[0].count(ANCHOR))
assert len(after) == len(lines) and (MEM / "MEMORY.md").read_bytes() == index_before
(W / "tmp" / "r113-memory-head.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
print(f"state bullet: {len(old)} -> {len(check[0])} chars (head {len(text)}, tail {len(tail)} kept) | eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'} | lines {len(lines)} | index {len(index_before)} bytes unchanged | anchor count {check[0].count(ANCHOR)} | dry runs {len(ran)} ({len(stopped)} stopped) | lock seconds {LOCK_SECS}")
