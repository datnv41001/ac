"""Run 92, the memory note: update the compact state bullet, history/order lines, the stale «OPEN RUN 84» bullet, and the
MEMORY.md index pointer. Dry by default (writes r92-memory-dry.txt); --write applies.
Usage: r92_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> [--write]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[4]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, PREV = sys.argv[5:7]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 91 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-2", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, PREV] and HEAD == backup, (last, HEAD, PREV, backup)
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", HEAD).split("\n") if line.strip()]
FILES, ADDED, REMOVED = len(NUMSTAT), sum(int(row[0]) for row in NUMSTAT), sum(int(row[1]) for row in NUMSTAT)
assert FILES == 2 and sorted(git("show", "--name-only", "--format=", HEAD).split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"]

COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (FACTS["run"], 17, 2, 26) and FAILED == 1 and FACTS["tally_delta"] == 0 and FACTS["run"] == 92
assert FACTS["counters_before"] == [91, 90, 1, 17, 1, 25]
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0), FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
assert ITEMS == (62, 23, 35, 1, 3), ITEMS
FW, CAPS, FL = FACTS["field_widths"], FACTS["caps"], FACTS["floor"]
assert FW == [697, 445] and CAPS == [700, 500] and FL == [1189, 737, 452, 43] and FACTS["decisions"] == 6 and FACTS["sources"] == 3
FP = re.search(r"Fingerprint `([0-9a-f]+)` \((\d+) keys\) unchanged", OLD_STATE)
assert FP and FACTS["floor_code"] == "9f537d1"
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-60a-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r92").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-92.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 41 ok, 0 failed", SPOT
CHK = (W / "evidence" / "AD-60" / "check-92.txt").read_text(encoding="utf-8")
SEED = (W / "evidence" / "AD-60" / "seed-92.txt").read_text(encoding="utf-8")
OKS = sum(1 for line in CHK.split("\n") if line.startswith("ok "))
assert OKS == 60 and "BAD checks: 0" in CHK and "SEED PROOF: 23/23 caught" in SEED, OKS
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
KNOWN = "review 9 was held at run 74 after six productive runs, not eight (the review states it)."
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.count(KNOWN) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
CARRIED = CARRIED.replace(KNOWN, KNOWN + " The «Chờ chủ dự án» row still describes G-10 as «trước AD-58, AD-57, AD-60, AD-59» although AD-58 and AD-57 are DONE (only AD-60 and AD-59 remain; reported at run 92, not edited); "
                          "the AD-60 then AD-59 order is attributed to review 9 in «Việc kế» and to review 11 in the checkpoint and the intro line of the AD-60 sheet (review 9 set it, 10 and 11 kept it; wording inherited from the run-91 checkpoint).")
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-60a`, item `AD-60`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes), {FACTS['gap']} minutes after run 91; app reported `enabled: 1 | status: active` at pre-lock; no BUSY activation arrived. "
    f"AD-60 OPENED (MKT-14 outside its acceptance signal; IN_PROGRESS) by a 15-field sheet in ledger section 8 BEFORE code: five sandbox parts following WF-15 (1 research + shortlist `influence_prospects` + `influence_prospect_decisions`, client contact approves/rejects by `expected_version` + digest; 2 drafts with the deterministic scope check `influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`; 3 agreements `influence_agreements`; 4 event tasks `influence_event_tasks`; 5 outcomes `influence_outcomes`), records only on `handed_over` briefs (409 otherwise), forward migration `migrations/influence/002_execution.sql` (`amc_acl.influence_versions` -> `[1, 2]`); "
    f"{FACTS['decisions']} design decisions in archive part B (the sixth holds the full closing journey of each part, to be copied into field 10 in the run that builds that part) and {FACTS['sources']} sources in part C; owner-gated: model-written drafts (XD-02), real outreach, e-sign, payouts, price policy, consent forms per market, linking a brief to orders/deliveries/campaign commands; the item adds no AI capability. "
    f"Sheet fields 10 and 11 are {FW[0]} and {FW[1]} chars (caps {CAPS[0]}/{CAPS[1]} per run; the `Closing` lint does NOT enforce them, `$W/tmp/r92_fields.py` does: the first draft was 1981/789 and was cut before the write). Records `{HEAD}` (ledger + archive only, {FILES} files, +{ADDED}/-{REMOVED}; model `$W/tmp/r92.py`). "
    f"NO code, NO test, NO model call; default suite NOT re-run: `git diff --quiet {FACTS['floor_code']} HEAD -- app tests migrations catalog scripts …` is empty (floor {FL[0]}/{FL[1]}/{FL[2]}/{FL[3]}). "
    f"Fingerprint `{FP.group(1)}` ({FP.group(2)} keys) unchanged. Checks: phrase check {OKS} ok, seed proof 23/23, spot check 41 ok, guard clean, token scan clean. "
    f"NEXT (run {NEXT}, lock `AD-60`): write the code of AD-60 part one per the sheet (fields 6, 8, 9) and the checkpoint: open the two feedback notes first (new tables; clock/rollback), tests first `tests/test_influence_execution.py`, migration `002_execution.sql`, `app/influence_execution_models.py`, `app/influence_execution.py`, register in `app/main.py`, pin POST routes with `_id` fields, varchar widths by script, identifier inventory alone, fingerprint BEFORE `auto_lab.py migrate`, lab + mutations per `except` branch, ruff, item commit, default suite on a clean tree (models `$W/tmp/r88.py`, `r89.py`). "
    f"After AD-60: AD-59, then AD-61; REVIEW 8 #12 at run 98; 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED-OWNER {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert old_history.count("removed after run 91 (") == 1 and old_history.count("memory-before-r91/") == 1
HISTORY = old_history.replace("removed after run 91 (", f"removed after run {FACTS['run']} (").replace("memory-before-r91/", "memory-before-r92/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: AD-60 OPENED by its 15-field sheet before code (records `{HEAD}`; 6 decisions in archive part B, 3 sources in part C); "
         f"run {NEXT} takes the lock with `AD-60` and writes the code of part one (research + shortlist; model `$W/tmp/r88.py`/`r89.py`), then parts two to five, the page `#/influence`, "
         f"`docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; after AD-60: AD-59, AD-61; REVIEW 8 #12 at run 98, 32-run review at run 97; schedule active (`enabled: 1`), never create a schedule")
DROP = ("- Next run order written in the ledger after ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
stale = [n for n, line in enumerate(kept) if line.startswith("- OPEN RUN 84 (")]
assert len(stale) == 1 and "this bullet is stale" in kept[stale[0]]
kept[stale[0]] = ("- Lesson kept from run 84 (its «OPEN RUN 84» state bullet said of itself that it is stale once the lock is gone and HEAD is above `b6b84ef`; removed after run 92): "
                  "tightening a row policy of an already-installed module line is a forward migration (new file + version row + `apply.py` + contract), never an edit of the installed `001` file; "
                  "name the cause only after reading the policy (in run 83 I had written «RLS filters only `state <> 'draft'`» from the API alone; reading `001_catalog.sql` in run 84 corrected it).")
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 91 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)

itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1 and "state after run 91 (" in old_pointer
kept_pointer = old_pointer[old_pointer.index(STAND):]
POINTER = (
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-60 OPENED (MKT-14 beyond its acceptance signal, IN_PROGRESS) by a 15-field sheet in ledger section 8 with 6 design decisions in archive part B (the sixth holds each part's closing journey) and 3 sources; "
    f"five sandbox parts (research + shortlist, drafts + deterministic scope check, agreements, event tasks, declared outcomes), owner-gated: model drafts, real outreach, e-sign, payouts, price policy, consent forms; records `{HEAD}`; no code, no test, no model call; "
    f"default-suite floor unchanged: {FL[0]} collected / {FL[1]} passed / {FL[2]} skipped / {FL[3]} subtests on `{FACTS['floor_code']}`; fingerprint `{FP.group(1)}` unchanged; "
    f"**REVIEW 8 #12 AT RUN 98**, 32-run review at run 97; review-10 caps active (<=700 field 10, <=500 field 11 — the `Closing` lint does NOT enforce them: measure with `r92_fields.py` before the real write; the first draft of the AD-60 sheet was 1981/789); G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-60`): write the code of AD-60 part one (tests first, `migrations/influence/002_execution.sql` -> `[1, 2]`, `app/influence_execution*.py`; models `r88.py`/`r89.py`; open the new-table and clock/rollback feedback notes first); then parts two to five, the page, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 91 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r92-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")
