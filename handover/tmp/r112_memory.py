"""Run 112: replace the head of the state bullet of the memory note (the part before the tail's anchor) with the state after run 112; the
tail from that anchor on is kept byte for byte. The new head must not hold the anchor at all (runs 110 and 111 doubled it). Numbers come
from the closing facts, the labels, the spot checks, Git and the files. Backups go to $W/logs/memory-before-r112/. MEMORY.md is not changed.
Usage: r112_memory.py <memory dir> <W> <repo>"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E, T = W / "evidence" / "AD-60", W / "tmp"
ANCHOR = "Review findings to carry:"
F = json.loads((E / "closing-facts-112.json").read_text(encoding="utf-8"))
assert F["run"] == 112 and F["counters_after"] == [112, 110, 2, 27, 5, 13] and F["head"]["backup"] == "9e87ea2" and F["prompt_at"] == "12:58", (F["run"], F["counters_after"], F["head"])
spot = re.search(r"RESULT: spotcheck-112: (\d+) ok, (\d+) failed", (E / "spotcheck-112.txt").read_text(encoding="utf-8"))
seeded = re.search(r"RESULT: seeded clone: (\d+) failed = (\d+) caused by the four seeds \+ (\d+) commit identity; True", (E / "spotcheck-112-seeded.txt").read_text(encoding="utf-8"))
assert spot and seeded and spot.group(2) == "0", (spot, seeded)
labels = dict(line.split("=", 1) for line in (E / "labels-112.txt").read_text(encoding="utf-8").strip().split("\n"))
assert labels["DAY"] == "2026-12-15" and labels["AT"] == F["at"], labels
day = f"{labels['DAY'][8:10]}/{labels['DAY'][5:7]}/{labels['DAY'][:4]}"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout


head = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 112 records:")
L = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
size = {n: len([line for line in L if line.startswith(f"| {n}. ")][-1]) for n in (8, 10, 11, 14, 15)}
grow = F["grown"]
CODE, AT, N, AG, C, REM = F["code"], F["at"], F["facts"], F["agent"], F["counters_after"], F["remarks"]
K, LAB, PT, CC = F["counts"], F["lab"], F["patch"], F["counts"]["code_counts"]
assert (F["doc"]["names_ok"], F["doc"]["names_total"], F["doc"]["statements_ok"], PT["patch_edits"], PT["diff_hunks"], PT["diff_spans"], LAB, CC) == (28, 28, 17, 6, 3, 29, [18, 26, 34, 42, 50, 54], [7, 30, 14, 35, 23, 24, 5]), (F["doc"], PT, LAB, CC)
dries = sorted(p.name for p in (T / "r112-w2" / "logs").glob("AD-60s-dry-*.out"))
ran = [n for n in dries if "dry run complete" in (T / "r112-w2" / "logs" / n).read_text(encoding="utf-8")]
stopped = sorted(set(dries) - set(ran))
real_dries = sorted(p.name for p in (W / "logs").glob("AD-60s-dry-*.out"))
assert all("dry run complete" in (W / "logs" / n).read_text(encoding="utf-8") for n in real_dries), real_dries
sec = lambda s: int(s[0:2]) * 3600 + int(s[3:5]) * 60 + int(s[6:8])
LOCK_SECS = sec(labels["RELEASE"]) - sec(F["lock"][len("started="):][11:])  # the lock string is started=<date>T<hh:mm:ss>
journey = (REPO / "tests" / "browser_influence_execution.py").read_text(encoding="utf-8")
AUDIT = len(re.findall(r"(?m)^ +audit\(\w+, ", journey))
since = f"{C[0]} with the lock, {C[1]} with progress, {C[2]} failed (runs 71 and 98), {C[3]} without the lock, {C[4]} since review 13, {C[5]} since ra 32 #3"
text = (
    f"- Current state after run 112 ({day} {AT}, HEAD `{head}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 112 (`AD-60s`, item `AD-60`) UPDATED THE MKT-14 LINE OF THE TWO STATUS DOCUMENTS AT ITS TRUE LEVEL (commit `{CODE}`): `docs/IMPLEMENTATION_STATUS.md` (opening paragraph, link list, `| MKT-14 |` row) and `docs/PR9-TRACEABILITY.md` (link cell and text cell of the `| MKT-14 | PR & Influence |` row): the brief stays closed at L3 (`AD-09`); the execution phase has the code of five parts and the withdrawal path and is NOT closed at L3 (the closing run has not rerun all journeys and the full PostgreSQL suite). Check before and after the commit, identical (`$W/tmp/r112_doccheck.py`: {F['doc']['names_ok']}/{F['doc']['names_total']} backticked names and links of the changed lines exist, {F['doc']['statements_ok']} statements by command); shape 77 and 124 table rows. "
    f"METHOD THAT WORKED — THE LOCK WAS HELD {LOCK_SECS} SECONDS: rehearse the whole lock phase BEFORE the lock on a temporary `git clone --shared` (`$W/tmp/r112-clone`) with a temporary W folder (`$W/tmp/r112-w2`: masked lock copy with a fictitious start, copies of the logs the closing script reads, `backup/HEAD.txt`): patch, doccheck, word spans, shape and the closing script's dry run ({len(dries)} rehearsal dry runs, {', '.join(n.split('-')[-1].split('.')[0] for n in stopped)} stopped on faults of the script), then the real phase is two shell scripts `$W/tmp/r112_a.sh` (run-begin, lock copy, model count, automation check, runtime lock check, patch, doccheck, spans, shape, own commit, doccheck again, model count, dry run) and `$W/tmp/r112_b.sh` (prewrite, real write, shape, guard, records commit, backup, release) with the preview read between them ({len(real_dries)} real dry run, all through). The reader of the ledger is started BEFORE the lock (it answered {F['agent_before']} minutes before the lock was taken; the identity of what it read is proven by wrapping `git show <previous records>:ledger` again and comparing). "
    f"FACTS BY COMMAND: a mutation log can hold mutants of two parts (run 95 ran six: four of part three, two of part two again) -> read results by mutated function (`$W/tmp/r112_muttably.py`); own mutants per part 5, 6, 4, 5, 4 and 8 for the withdrawal; lab per part {', '.join(str(n) for n in LAB)}; {CC[0]} + {CC[1]} routes, {CC[2]} RLS tables, {CC[3]} policies, {CC[4]} triggers, {CC[5]} API tests and {CC[6]} journeys of the execution phase; the journeys' shared `tools().audit` checks each card at 1440/820/390 px light and dark from the keyboard ({AUDIT} calls over {CC[6]} journeys). `scripts/work_order_context.py` only NAMES `docs/IMPLEMENTATION_STATUS.md` as a source: no test reads the content of the two status documents. Review 12 was written at the head of run 99 (`Record run 99: review 8 no. 12`), run 98 is the stalled review run (a failed run). "
    f"Reader (Explore): {N['lines']} wrapped lines, {AG['agent_tokens']} tokens, {AG['agent_tool_uses']} tool uses, {AG['agent_seconds']} s. Ten remarks checked by command: {REM['memory']} "
    f"Spot check of the committed records: {spot.group(1)} ok, {spot.group(2)} failed (seeded clone: {seeded.group(1)} failed = {seeded.group(2)} from the four seeds + {seeded.group(3)} commit identity). Counters now {since}. NEXT review 8 (#14) OPENS run {N['next_review_run']} (counter {C[4]} after run 112), next ra 32 (#4) at the head of run {N['next_r32']}. Items 62, DONE 24, OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER 3. Lock {labels['STARTED']}:55 -> {labels['RELEASE']} (run-end with the token of this run); the scheduled prompt of run 112 came at {F['prompt_at']} and the lock was taken {F['gap']} minutes after run 111 released: the post-release work of 111 and the rehearsal came first, with no lock held. "
    f"Tools of run 112 in `$W/tmp`: `r112.py <repo> <W> [--dry] --agent-meta <metadata.json>` (closing model of a status-line run: no suite, no code), `r112_patch_status.py`, `r112_doccheck.py`, `r112_prewrite.py`, `r112_messages.py` (commit subject and release title built from Git), `r112_anchors.py` (print the rows to edit), `r112_spotcheck.py`, `r112_seed.py` + `r112_seeded.py`, `r112_cutread.py` (reading copy of the preview: long sheet rows keep their last 520 characters). "
    f"TOOL HAZARDS OF THIS TURN: backticks inside a double-quoted `python -c \"…\"` in bash are eaten (use a script file); a Read issued in the same block as the Bash that writes its file runs in parallel (read in the next block); the lint wants the numbers of a reader's remark read back from the ledger before `trust_text`; a journal row has SIX cells (five « | »); `cut -c` splits UTF-8 bytes (cut characters with Python); a `cmp` of two spans files proves that the real difference is the one read on the rehearsal copy. "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page parts at `152d649`, `1843293`, `68762f4`, `e7c2ee0`, `0a26104`, withdrawal code at `aa8953a`, page button at `4161326`, module document at `2932153`, status line at `" + f"`{CODE}`. "
    f"NEXT (run {N['next_run']}, lock `AD-60`): CLOSE AD-60 AT L3 IN LAB (models `$W/tmp/r79.py`, `r86.py`): `auto_lab.py up` then `migrate` if the lab is not running, rerun ALL browser journeys and the FULL PostgreSQL suite (last full run at run 73), compare field 10 with the test files by command before writing the level reached, change in the same closing run the sentence «`AD-60` chưa đóng» of the module document and the MKT-14 line of the two status documents, write «Thách thức dành cho người phản biện» and move the sheet to archive part E; then AD-59. "
    "Still open for the owner: no path to correct a RECONCILED outcome; the short blocker row of section 11; the wording «ghi ở lượt» with a time; the cadence (CronList shows */30 where the prompt says 15 minutes). Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check. "
)
note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1 and lines[hits[0]].startswith("- Current state after run 111 ("), hits
old = lines[hits[0]]
assert old.count(ANCHOR) == 1 and old.count("Owner decisions still open:") == 1 and "r112" not in old
tail = old[old.index(ANCHOR):]
assert text.rstrip().endswith("scope check.") and not text.endswith(ANCHOR) and text.count(ANCHOR) == 0
backup = W / "logs" / "memory-before-r112"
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
(T / "r112-memory-head.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
print(f"state bullet: {len(old)} -> {len(check[0])} chars (head {len(text)}, tail {len(tail)} kept) | eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'} | lines {len(lines)} | index {len(index_before)} bytes unchanged | anchor count {check[0].count(ANCHOR)} | rehearsal dry runs {len(dries)} ({len(stopped)} stopped) | real dry runs {len(real_dries)} | lock seconds {LOCK_SECS} | audit calls {AUDIT}")
