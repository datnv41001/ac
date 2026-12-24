"""Run 111: replace the head of the state bullet of the memory note (the part before «Review findings to carry:») with the state after
run 111; the tail from that anchor on is kept byte for byte (the new head does NOT end with the anchor: run 110 doubled it that way).
Numbers come from the closing facts, the spot check, Git and the logs. Backups go to $W/logs/memory-before-r111/.
MEMORY.md is not changed. Usage: r111_memory.py <memory dir> <W> <repo>"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
ANCHOR = "Review findings to carry:"
F = json.loads((E / "closing-facts-111.json").read_text(encoding="utf-8"))
assert F["run"] == 111 and F["counters_after"] == [111, 109, 2, 27, 4, 12] and F["code"] == "2932153" and F["head"]["backup"] == "e3856c0"
spot = re.search(r"RESULT: spotcheck-111: (\d+) ok, (\d+) failed", (E / "spotcheck-111.txt").read_text(encoding="utf-8"))
seeded = re.search(r"RESULT: seeded clone: (\d+) failed = (\d+) caused by the four seeds \+ (\d+) commit identity; True", (E / "spotcheck-111-seeded.txt").read_text(encoding="utf-8"))
assert spot and seeded, (spot, seeded)
labels = dict(line.split("=", 1) for line in (E / "labels-111.txt").read_text(encoding="utf-8").strip().split("\n"))
assert labels["DAY"] == "2026-12-15" and labels["STARTED"] == "11:01" and labels["AT"] == F["at"], labels
day = f"{labels['DAY'][8:10]}/{labels['DAY'][5:7]}/{labels['DAY'][:4]}"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout


head = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 111 records:")
L = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
size = {n: len([line for line in L if line.startswith(f"| {n}. ")][-1]) for n in (8, 10, 11, 14, 15)}
grow = F["grown"]
DN, K, PT, FPN, N, AG, C, REM = F["doc"], F["counts"], F["patch"], F["fingerprint"], F["facts"], F["agent"], F["counters_after"], F["remarks"]
assert (DN["names_ok"], DN["names_total"], DN["statements_ok"], K["routes_execution"], PT["patch_edits"], PT["diff_hunks"], PT["diff_spans"], FPN["fingerprint_count"], FPN["fingerprints"][0]) == (247, 247, 26, 30, 25, 17, 39, 216, "eb3b1a83c3c1")
dries = sorted(p.name for p in (W / "logs").glob("AD-60r-dry-*.out"))
ran = [n for n in dries if "dry run complete" in (W / "logs" / n).read_text(encoding="utf-8")]
stopped = sorted(set(dries) - set(ran))
since = f"{C[0]} with the lock, {C[1]} with progress, {C[2]} failed (runs 71 and 98), {C[3]} without the lock, {C[4]} since review 13, {C[5]} since ra 32 #3"
text = (
    f"- Current state after run 111 ({day} {labels['AT']}, HEAD `{head}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 111 (`AD-60r`, item `AD-60`) UPDATED THE MODULE DOCUMENT `docs/INFLUENCE-OPERATIONS.md` FOR THE WITHDRAWAL PATH (commit `{F['code']}`, {DN['lines']} lines): the line at version 7 and migration `007_withdrawal.sql`, the contract `[1, 2, 3, 4, 5, 6, 7]`, the route `PUT …/outcomes/<id>/withdraw` with its 200/409/422/404 answers ({K['routes_execution']} execution routes), status `withdrawn` in the journey and the status table, the page button «Rút lại kết quả đo» and its audit event, the two withdrawal tests and the startup node id at version 7, lab 54/54 and 8/8 mutations of run 109, the fingerprint `{FPN['fingerprints'][0]}` ({FPN['fingerprint_count']} entries in the registry lock), the floor and journey numbers of run 110; the open boundary «a declared outcome cannot be withdrawn» is removed, the one about a reconciled outcome stays. "
    f"METHOD THAT WORKED: print every anchor from the real ledger and files (`$W/tmp/r111_anchors.py`), patch with exactly-once anchors (`r111_patch_doc.py`: {PT['patch_edits']} edits + 1 recomputed sentence), read every difference word by word before the commit (`r111_wordspans.py`: {PT['diff_hunks']} hunks, {PT['diff_spans']} spans; git's word-diff cuts between UTF-8 bytes, so a garbled junction in its output is a display artifact -> verify by counting the string in the file), then `r111_doccheck.py` ({DN['names_ok']}/{DN['names_total']} backticked names exist in the repository, {DN['statements_ok']} statement checks by command) run before the commit AND on the committed tree with identical output, plus `doc_shape_check.py` ({K['shape_rows']} table rows). Numbers of the last measured run in a document come from the evidence folder and the ledger floor row by script, never typed; say the condition of a measurement (run 110's step times were taken while another session rendered video). "
    f"`git checkout -- <file>` rewrites the working copy with CRLF under autocrlf: detect the EOL, patch, write it back. No test reads the document, so no suite ran (the code tree equals the floor tree `{F['floor_tree']}`). "
    f"Record repairs from the full read: {REM['memory']} "
    f"Spot check of the committed records: {spot.group(1)} ok, {spot.group(2)} failed (seeded clone: {seeded.group(1)} failed = {seeded.group(2)} from the four seeds + {seeded.group(3)} commit identity). Counters now {since}. NEXT review 8 (#14) OPENS run {N['next_review_run']} (counter {C[4]} after run 111; the review run has no progress), next ra 32 (#4) at the head of run {N['next_r32']}. Items 62, DONE 24, OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER 3. Lock {labels['STARTED']}:07 -> {labels['RELEASE']} (run-end with the token of this run). Reader agent (Explore): {N['lines']} wrapped lines, {AG['agent_tokens']} tokens, {AG['agent_tool_uses']} tool uses, {AG['agent_seconds']} s (lock {F['agent_age']} minutes old). "
    "The post-release work began at 11:45 (token scan clean, labels, receipt, spot check at 11:48); the arrival of the next scheduled prompt then stalled the turn until 12:58 with no lock held, and the rest was finished inside the turn of run 112. "
    f"Closing model for a run that updates a module document after a code part (no suite, no code): `$W/tmp/r111.py <repo> <W> [--dry] [--provisional] --agent-meta <metadata.json>` ({len(dries)} dry runs in `$W/logs/AD-60r-dry-*.out`: {', '.join(n.split('-')[-1].split('.')[0] for n in stopped) or 'none'} stopped on checks of the script, {', '.join(n.split('-')[-1].split('.')[0] for n in ran)} ran through; the remarks of the reader go in `$W/tmp/r111-remarks.json` with total = true + not_errors + known). "
    f"Caps of review 12 hold: field 10 grew {grow['10']} and field 11 grew {grow['11']} characters; sizes now: 8 = {size[8]}, 10 = {size[10]}, 11 = {size[11]}, 14 = {size[14]}, 15 = {size[15]}. "
    "Post-release tools of run 111: `r111_prewrite.py` (lock, one document commit since the previous records, doccheck identical before and after the commit, shape), `r111_labels.py`, `r111_receipt.py`, `r111_spotcheck.py <repo> <W> <records commit> <out>` (reads the three documents at a commit; a field row = the old row without its final `|` + the appended text + `|`; the AD-60 sheet is the LAST row of a field label), `r111_seed.py` + `r111_seeded.py`, `r111_evidence.py`, `r111_hash_flow.py`, `r111_hashrecord.py`. "
    "MEMORY-TOOL HAZARD of run 110 (repaired in the same run): the new head ended with the anchor that opens the kept tail and the kept tail starts with it, so the anchor was doubled; the assert only checked the first position -> build the head WITHOUT its last anchor and assert `count(anchor) == 1` after writing (run 111: the head also held the anchor a second time inside this very sentence -> the head must not hold it at all). "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page parts at `152d649`, `1843293`, `68762f4`, `e7c2ee0`, `0a26104`, withdrawal code at `aa8953a`, page button at `4161326`, module document at `2932153` (current for the withdrawal path). "
    f"LEFT: the MKT-14 line in `docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md` (compare with the code and the module document; commit on its own before the guard; check first whether these two files are editable: `auto_runtime_lock.py check`), then the closing at L3 in lab (models `r79.py`, `r86.py`) rerunning ALL browser journeys and the FULL PostgreSQL suite in that closing run (last full run at run 73; the lab arm of run 109 ran the two influence test files only); after AD-60: AD-59, AD-61. "
    f"NEXT (run {N['next_run']}, lock `AD-60`): the MKT-14 line in the two status documents, then the closing run. Still open for the owner: no path to correct a RECONCILED outcome; the short blocker row of section 11; the wording «ghi ở lượt» with a time; the cadence (CronList shows */30 where the prompt says 15 minutes). Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check. "
)
note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1 and lines[hits[0]].startswith("- Current state after run 110 ("), hits
old = lines[hits[0]]
assert old.count(ANCHOR) == 1 and old.count("Owner decisions still open:") == 1 and "r111" not in old
tail = old[old.index(ANCHOR):]
assert text.rstrip().endswith("scope check.") and not text.endswith(ANCHOR)
backup = W / "logs" / "memory-before-r111"
if backup.exists():  # a second attempt after a failed assert: the note was put back from this backup first (r111_memrestore.py)
    assert (backup / "amc-project-location-and-env-caveats.md").read_bytes() == note.read_bytes(), "the note differs from its backup"
else:
    backup.mkdir()
    (backup / "memory-index").mkdir()
    shutil.copy2(note, backup / "amc-project-location-and-env-caveats.md")
    shutil.copy2(MEM / "MEMORY.md", backup / "memory-index" / "MEMORY.md")
index_before = (MEM / "MEMORY.md").read_bytes()
lines[hits[0]] = text + tail
assert text.count(ANCHOR) == 0
note.write_bytes(eol.join(lines).encode("utf-8"))
after = note.read_bytes().decode("utf-8").split(eol)
check = [line for line in after if line.startswith("- Current state after run ")]
assert len(check) == 1 and check[0].count(ANCHOR) == 1 and check[0].endswith(tail) and check[0][len(text):] == tail and "\n" not in check[0] and "\r" not in check[0], (len(check), check[0].count(ANCHOR))
assert len(after) == len(lines) and (MEM / "MEMORY.md").read_bytes() == index_before
(W / "tmp" / "r111-memory-head.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
print(f"state bullet: {len(old)} -> {len(check[0])} chars (head {len(text)}, tail {len(tail)} kept) | eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'} | lines {len(lines)} | index {len(index_before)} bytes unchanged | anchor count {check[0].count(ANCHOR)} | backup {backup.name}")
