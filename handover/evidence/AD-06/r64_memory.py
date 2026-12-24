"""Run 64, the memory note: insert one new, compact state bullet above the bullet of run 63 (which is kept, demoted), add the
order bullet of the ledger after run 64 and move the index pointer to run 64. Numbers come from the closing facts of the run,
from the ledger rows and from the arguments.
Usage: r64_memory.py <memory dir> <W> <evidence json> <ledger> <write HH:MM> <records commit> <release HH:MM:SS> [--write]"""
import json
import re
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
AT, HEAD, RELEASE = sys.argv[5], sys.argv[6], sys.argv[7]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
OLD = "- Current state after run 63 ("
note = NOTE.read_bytes()
index = INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
at = [n for n, line in enumerate(lines) if line.startswith(OLD)]
assert len(at) == 1, at
ORDER_OLD = "- Next run order written in the ledger after run 63:"
order_at = [n for n, line in enumerate(lines) if line.startswith(ORDER_OLD)]
assert len(order_at) == 1, order_at


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (64, 12, 6, 31), COUNTS
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups()) if items else None
assert ITEMS == (58, 15, 39, 1, 3), ITEMS
D, L, B, UI, STEP, FP = FACTS["default"], FACTS["lab"], FACTS["journey"], FACTS["ui"], FACTS["steps"], FACTS["fingerprint"]
assert len(HEAD) == 7 and all(char in "0123456789abcdef" for char in HEAD), HEAD
assert (D["failed"], L["failed"], B["failed"]) == (0, 0, 0), (D, L, B)
assert HEAD != "08f04f6"

STATE = (
    f"- Current state after run 64 (2026-12-13 {AT}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`; the superseded bullets right below keep the older detail): "
    f"lock of run 64 (`AD-06b`, item `AD-06`) taken 2026-12-13 02:51:47 and released {RELEASE}; commits `08f04f6` (support desk page in the workspace, Chromium journey "
    f"`tests/browser_support_desk.py`, startup fence `migrations/support_contract.py` with its PostgreSQL test, two SAA-09 status lines, runtime lock file) and `{HEAD}` (records); "
    "local `main` only, nothing pushed. AD-06 (SAA-09 Support/Admin in the sandbox) stays IN_PROGRESS: after run 64 it has the data and API (run 63), the page, the startup fence test and the status lines; "
    "REMAINING: the reviewer's check against the six stage criteria of ledger section 9 (first criterion 3: is there a test asserting one audit event for every staff write of the support desk? add it if missing), "
    "then move the AD-06 sheet to archive part E, mark DONE and open AD-07; template for closing an item `$W/tmp/r61.py`. "
    f"Default suite on `08f04f6`: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests; `tests/test_support_desk.py` on the PostgreSQL lab: {L['passed']} passed; "
    f"journey {B['passed']} passed ({UI['readings']} contrast readings, minimum {UI['min_ratio']}; milliseconds from action to list: report {STEP['report_to_list_ms']}, owner {STEP['owner_to_list_ms']}, acknowledge {STEP['acknowledge_to_list_ms']}, confirm {STEP['confirm_to_list_ms']}, resolve {STEP['resolve_to_list_ms']}); "
    f"runtime fingerprint `{FP}` APPROVED. The journey is not collected by the default suite (AD-38): run it by name with `PYTHONPATH=tests:.` and `AMC_SUPPORT_SCREENSHOTS` for the pictures. "
    "Lessons of run 64: in a browser journey `from browser_c3_content_gate import client  # noqa: F401` is what makes fixture `api` use the file database (one connection per request); without it the `client` "
    "fixture of `tests/conftest.py` shares one in-memory connection (StaticPool) across threads and the local server answers 500 at random in the session and membership lookups — find who shares the connection "
    "before touching a shared fixture; under `reduced_motion=\"reduce\"` every transition lasts 0.01 ms, so read computed styles only after `document.getAnimations()` has nothing running or pending "
    "(finished transitions may stay listed when the page draws no frame); the SPA session is in memory, so a reload needs a new sign-in (the journey closes each page and signs in again per step). "
    "Owner decisions unchanged from run 63 (the sandbox SLA levels are a technical assumption; who confirms recovery conditions in a one-staff tenant). "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    f"Tools of run 64: `$W/tmp/r64.py` (close), `$W/tmp/r64_lines.py` (evidence excerpt), `$W/tmp/r64_ui_manifest.py` (hash list of the screenshots), `$W/tmp/r64_contrast_debug.py` and `$W/tmp/r64_member_debug.py` "
    "(how the two measurement faults were found). "
    "Housekeeping owed: this note still carries the superseded state bullets of runs 59 to 63; compact them in a run with spare minutes; the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token, no `python3`, derive counters by script, no model calls unless a budget is written first"
)
new_lines = lines[:at[0]] + [STATE, lines[at[0]].replace(OLD, "- Superseded detail kept from the state after run 63 (", 1)] + lines[at[0] + 1:]
order_at = [n for n, line in enumerate(new_lines) if line.startswith(ORDER_OLD)][0]
ORDER = ("- Next run order written in the ledger after run 64: run 65 (lock item `AD-06`) opens with the 32-run review, then closes SAA-09 Support/Admin in the sandbox: the reviewer's check against the six stage "
         "criteria of ledger section 9 (first criterion 3: a test asserting audit events for every staff write of the support desk), move the AD-06 sheet to archive part E, mark DONE, then open AD-07; "
         "templates: `$W/tmp/r61.py` to close an item, `$W/tmp/r64.py` for a run with a page and a browser journey; then AD-08, AD-09, then AD-56; the full PostgreSQL suite runs again only at the end of the stage; "
         "the eighth eight-run review opens at run 66")
new_lines = new_lines[:order_at] + [ORDER] + new_lines[order_at:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Current state after run 64 (") == 1
old_pointer = "state after run 63 (2026-12-13 02:47, HEAD `a0e589b`)"
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1 and itext.count(old_pointer) == 1, (amc, itext.count(old_pointer))
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert old_pointer in line[start:end], line[start:end][:120]
POINTER = (
    f" state after run 64 (2026-12-13 {AT}, HEAD `{HEAD}`): AD-06 (SAA-09 Support/Admin in the sandbox) IN_PROGRESS with the data and API (run 63), the workspace page and Chromium journey, the startup fence test and the two status lines (`08f04f6`); "
    "remaining: the reviewer's check against the six stage criteria (first criterion 3, audit events per staff write), then move the sheet to archive part E, mark DONE and open AD-07; "
    "run 65 opens with the 32-run review and closes AD-06 (lock item `AD-06`), then AD-07 to AD-09, then AD-56; the eighth eight-run review opens at run 66; "
    f"counters {COUNTS[0]} productive, {COUNTS[1]} without lock, {COUNTS[2]} since review 7, {COUNTS[3]} since review 32; items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 64 (2026-12-13 {AT}, HEAD `{HEAD}`)" in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | state bullet {len(STATE)} chars at line {at[0] + 1} | old bullet demoted | order bullet added | pointer {len(POINTER)} chars | note lines {text.count(chr(10))}")
