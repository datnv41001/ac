"""Run 63, the memory note: insert one new, compact state bullet above the bullet of run 62 (which is kept, demoted), add the
order bullet of the ledger after run 63 and move the index pointer to run 63. Numbers come from the closing facts of the run and
from the arguments.
Usage: r63_memory.py <memory dir> <W> <evidence json> <write HH:MM> <records commit> <release HH:MM:SS> [--write]"""
import json
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
AT, HEAD, RELEASE = sys.argv[4], sys.argv[5], sys.argv[6]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
OLD = "- Current state after run 62 ("
note = NOTE.read_bytes()
index = INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
at = [n for n, line in enumerate(lines) if line.startswith(OLD)]
assert len(at) == 1, at
ORDER_OLD = "- Next run order written in the ledger after run 62:"
order_at = [n for n, line in enumerate(lines) if line.startswith(ORDER_OLD)]
assert len(order_at) == 1, order_at
D, S, L, C = FACTS["default"], FACTS["sqlite"], FACTS["lab"], FACTS["code"]
assert len(HEAD) == 7 and all(char in "0123456789abcdef" for char in HEAD), HEAD
assert (D["failed"], D["xfail"], S["failed"], L["failed"]) == (0, 0, 0, 0), (D, S, L)

STATE = (
    f"- Current state after run 63 (2026-12-13 {AT}, HEAD `{HEAD}`; compact line written instead of extending the long one; read with "
    "`grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`; the superseded bullets right below keep the older detail): "
    f"lock of run 63 (`AD-06a`, item `AD-06`) taken 2026-12-13 02:17:06 and released {RELEASE}; commits `fd33159` (AD-06 sheet, criteria of the four-module stage in ledger section 9, item AD-57 added), "
    f"`3740781` (support desk code, tests, runtime lock file) and `{HEAD}` (records); local `main` only, nothing pushed. "
    "AD-06 (SAA-09 Support/Admin in the sandbox) is IN_PROGRESS. DONE in run 63, data and API: `migrations/support_desk/001_incidents.sql` (independent module line with its own version table `amc_acl.support_versions` = 1; the core schema number stays 27; three tables with row policies for tenant and client scope, a transition trigger, append-only history), "
    "`app/support_models.py` (the same guards as SQLite triggers), `app/support_desk.py` (8 operations under `/api/tenants/<tenant_id>/support/incidents`: report, list, read, owner, acknowledge, condition, confirmation, resolution; SLA limits stored at reporting time, SLA state computed when read), the startup fence in `app/database.py`, the installer in `migrations/apply.py`; "
    f"`tests/test_support_desk.py` (3 functions: the SLA state as a pure function with a set clock, the acceptance chain, tenant and client isolation through the API and through raw SQL); two routes pinned in `tests/test_body_identifier_inventory.py`. "
    f"Default suite on `3740781`: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests; targeted SQLite {S['passed']} passed and {S['skipped']} skipped, targeted PostgreSQL lab {L['passed']} passed and {L['skipped']} skipped; runtime fingerprint `{FACTS['fingerprint']}` APPROVED ({FACTS['fingerprints']} in the lock file). "
    "REMAINING for AD-06: the UI for two recipients (reporter: list and form; owner: acknowledge, conditions, resolve) checked at 1440, 820 and 390 px, light and dark, by keyboard; a startup-fence test; the module docs (`docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md`, line SAA-09); then close AD-06 (L at most 3) and go to AD-07, AD-08, AD-09, then AD-56. "
    "Lessons of run 63: after changing `app/` or `migrations/` run `auto_runtime_lock.py check` then `append --reason` BEFORE `auto_lab.py migrate` (its registry publish step refuses until the fingerprint is recorded); "
    "a client contact reads no `brands` row (staff-only policy), so a lookup that is green on SQLite returns nothing on the lab: read the read policy of a table before querying it for a client role; "
    "build the response view before `commit()` (the actor signature is bound to the transaction); SQLite does not enforce varchar width (`condition_confirmed` needed varchar(24)); a new POST route with identifier fields must be pinned in the inventory test with a scope test. "
    "Owner decisions added in run 63 (written in ledger section 0 «Chờ chủ dự án», section 11 and archive part B): the sandbox SLA levels (p1 30/240 minutes, p2 240/1440, p3 1440/4320) are a technical assumption, not a commitment; who confirms recovery conditions in a one-staff tenant. "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Tools of run 63: `$W/tmp/r63_brief.py` (open a sheet, write stage criteria, add an item; dry by default), `$W/tmp/r63.py` (close), `$W/tmp/r63_lines.py` (evidence excerpt), `$W/tmp/r63_reinstall.py` (remove a draft module line from the lab), `$W/tmp/r63_policies.py` (policies of tables in the lab database). "
    "Housekeeping owed: this note still carries the superseded long state bullets of runs 59 to 62; compact them in a run with spare minutes; the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/` "
    "no model calls unless a budget is written first"
)
new_lines = lines[:at[0]] + [STATE, lines[at[0]].replace(OLD, "- Superseded detail kept from the state after run 62 (", 1)] + lines[at[0] + 1:]
order_at = [n for n, line in enumerate(new_lines) if line.startswith(ORDER_OLD)][0]
ORDER = ("- Next run order written in the ledger after run 63: run 64 (lock item `AD-06`) continues SAA-09 Support/Admin in the sandbox: UI for the reporter and the owner (1440, 820 and 390 px, light and dark, by keyboard), a startup-fence test, the module docs, then close AD-06; "
         "then AD-07, AD-08, AD-09, then AD-56; the full PostgreSQL suite runs again only at the end of the stage; no review at the head of run 64; the eighth eight-run review opens at run 66, the next 32-run review at run 65")
new_lines = new_lines[:order_at] + [ORDER] + new_lines[order_at:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Current state after run 63 (") == 1
old_pointer = "state after run 62 (2026-12-13 01:59, HEAD `7cbfb24`)"
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1 and itext.count(old_pointer) == 1, (amc, itext.count(old_pointer))
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert old_pointer in line[start:end], line[start:end][:120]
POINTER = (
    f" state after run 63 (2026-12-13 {AT}, HEAD `{HEAD}`): AD-06 (SAA-09 Support/Admin in the sandbox) IN_PROGRESS, data and API done (`3740781`: independent module line migrations/support_desk, three tables with row policies, 8 operations, tests green on SQLite and the PostgreSQL lab; default suite {D['passed']} passed, {D['skipped']} skipped, 0 failed); "
    "remaining: UI, startup-fence test, docs, then close; run 64 continues AD-06 (lock item `AD-06`), then AD-07 to AD-09, then AD-56; no review at the head of run 64; the eighth review opens at run 66, the next 32-run review at run 65; counters 63 productive, 12 without lock, 5 since review 7, 30 since review 32; "
    "items 58, DONE 15 "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 63 (2026-12-13 {AT}, HEAD `{HEAD}`)" in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | state bullet {len(STATE)} chars at line {at[0] + 1} | old bullet demoted | order bullet added | pointer {len(POINTER)} chars | note lines {text.count(chr(10))}")
