"""Run 130 (main session): the memory patch of run 130, applied FIRST in the post-release (a scheduled arrival can stall the turn,
so the state bullet must exist before the slow steps). Every figure is READ from files (closing-facts-130.json, Git, the release
log, the masked lock copy, agents-usage-130.txt of the first pass), never typed. Edits by exact match only (each anchor must be
found EXACTLY ONCE; an edit already applied is skipped):
  1. new file amc-run-130-closed.md
  2. MEMORY.md: the index line of run 130 above the line of run 129; the location line says «state after run 130»; five feedback
     hooks grow by one clause each
  3. amc-project-location-and-env-caveats.md: a new «Current state after run 130» bullet above the run-129 bullet, which becomes
     «Superseded state bullet after run 129»; the stale «Run 126 IN PREPARATION» bullet is removed
  4. five feedback files get the clauses of run 130 appended
Rehearse on a COPY of the memory directory first, read the diff, then run it on the real one.
Usage: r130m_memory_patch.py <memory dir> <W>"""
import json
import sys
from pathlib import Path

M, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-61"
F = json.loads((E / "closing-facts-130.json").read_text(encoding="utf-8"))
import re  # noqa: E402
import subprocess  # noqa: E402
# The memory is written FIRST in the post-release (a scheduled arrival can stall the turn): HEAD from Git, the release time from the
# release log, the lock start from the masked lock copy — nothing waits for the labels of the post driver or for the token scan.
LAB = {"RUN": "130", "LABEL": "AD-61a", "PARENT": F["head"], "HEAD": subprocess.run(["git", "-C", str(W / "main"), "rev-parse", "--short", "HEAD"], capture_output=True, check=True, encoding="utf-8").stdout.strip()}
REL = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", (W / "logs" / "AD-61a-release.log").read_text(encoding="utf-8", errors="replace")).group(1)
LOCK_AT = re.search(r"^started=\d{4}-\d\d-\d\dT(\d\d:\d\d:\d\d)$", (W / "logs" / "AD-61a-lock.txt").read_text(encoding="utf-8"), re.M).group(1)
assert not re.search(r"token=[0-9a-f]{8}", (W / "logs" / "AD-61a-lock.txt").read_text(encoding="utf-8")), "the lock copy is not masked"


def _sec(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


HOLD = _sec(REL) - _sec(LOCK_AT)
USAGE = dict(line.split("=", 1) for line in (E / "agents-usage-130.txt").read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
assert F["run"] == 130 and F["item"] == "AD-61" and LAB["RUN"] == "130" and LAB["LABEL"] == "AD-61a", (F["run"], LAB.get("RUN"))
assert LAB["PARENT"] == F["head"] == "7dbd3be" and len(LAB["HEAD"]) == 7 and LAB["HEAD"] != LAB["PARENT"], LAB
assert 0 < HOLD < 600, (LOCK_AT, REL, HOLD)
C = F["counters_after"]
T = F["items"]["tally"]
assert C == [130, 128, 2, 45, 7, 31] and F["items"]["total"] == 62 and T["IN_PROGRESS"] == 1, (C, F["items"])
FP, FL, S = F["fingerprint"], F["floor"], F["sheet"]
assert F["calls"]["used"] == 0 and FP["no_append"] is True and FP["count"] == 223 and FL == [1319, 798, 521, 43] and F["floor_tree"] == "b850d68", (F["calls"], FP, FL)
assert F["decisions"] == 1 and F["sources"] == 3 and F["gap"] == 171 and F["next_review_no"] == 16 and F["next_scan_no"] == 4, (F["decisions"], F["sources"], F["gap"])
GAP = F["gap"]
NUMSTAT = (37, 13, 5, 0)  # guarded below against Git before anything is written
from datetime import datetime, timedelta, timezone  # noqa: E402

LOCAL = timezone(timedelta(hours=7))
TURN2 = datetime.fromisoformat(USAGE["MAIN_TURN_2_STARTED_UTC"].replace("Z", "+00:00")).astimezone(LOCAL)
LOCKDT = datetime.combine(TURN2.date(), datetime.strptime(LOCK_AT, "%H:%M:%S").time(), tzinfo=LOCAL)
PREP = int((LOCKDT - TURN2).total_seconds() // 60)
ARRIVAL = (TURN2 + timedelta(seconds=30)).strftime("%H:%M")  # rounded to the minute: 09:35:56 reads 09:36
assert 60 <= PREP <= 300 and USAGE["MAIN_TURNS"] == "2" and TURN2.strftime("%d/%m/%Y") == F["day"], (PREP, USAGE["MAIN_TURNS"], TURN2)
ns = subprocess.run(["git", "-C", str(W / "main"), "show", "--numstat", "--format=", LAB["HEAD"]], capture_output=True, check=True, encoding="utf-8").stdout.split("\n")
GOT = {l.split("\t")[2]: (int(l.split("\t")[0]), int(l.split("\t")[1])) for l in ns if l.strip()}
assert GOT == {"docs/AMC-AUTO-DEV-LEDGER.md": (NUMSTAT[0], NUMSTAT[1]), "docs/AMC-AUTO-DEV-ARCHIVE.md": (NUMSTAT[2], NUMSTAT[3])}, GOT
HEAD7 = LAB["HEAD"]
R = F["reader"]
u = USAGE
assert u["SUBAGENT_TOKENS"] and u["MAIN_TOKENS"], list(u)[:3]
CH = "/".join(str(x) for x in C) + "/" + str(F["items"]["total"]) + "/" + str(F["items"]["done"])
FLOOR = "/".join(str(x) for x in FL)


def sp(n):
    return f"{int(n):,}".replace(",", " ")


def load(path):
    raw = path.read_bytes().decode("utf-8")
    return raw.replace("\r\n", "\n"), ("\r\n" in raw)


def save(path, text, crlf):
    path.write_bytes(("\r\n" if crlf else "\n").join(text.split("\n")).encode("utf-8"))


def once(text, old, new, name):
    if new in text:
        return text, False
    assert text.count(old) == 1, (name, text.count(old), old[:70])
    return text.replace(old, new), True


def line_once(text, prefix, name):
    hits = [i for i, l in enumerate(text.split("\n")) if l.startswith(prefix)]
    assert len(hits) == 1, (name, len(hits), prefix[:60])
    return hits[0]


REPORT = []
NEW = "amc-run-130-closed.md"
target = M / NEW
if not target.exists():
    target.write_bytes((f"""---
name: amc-run-130-closed
description: AMC run 130 (AD-61a) CLOSED 18/12/2026 {REL} — the OPENING run of AD-61 (the negative tests still missing of the
  four stage-3 modules): records only, one commit; the 15-field sheet in ledger section 8 BEFORE any code, one design decision
  (five parts, one per run; the line-3 sweep last and waiting for the owner's G-9), three sources; 25 findings caught before
  the lock; what run 131 does
metadata:
  type: project
---

Run 130 (label `AD-61a`, item `AD-61`) closed on 18/12/2026: lock {LOCK_AT} → released {REL} ({HOLD} s), taken {GAP} minutes after run 129 released (08:28:52), after {PREP} minutes of preparation WITHOUT the lock, begun at the arrival of {ARRIVAL} (three agents: the ledger reader, a code-facts reader for the sheet, the records agent, resumed once for a late finding; no further arrival came before the lock, so the run added no lockless tally line). One commit on local `main`: the records `{HEAD7}` directly on the records of run 129 `7dbd3be` (ledger 31 new or changed rows, numstat +{NUMSTAT[0]} −{NUMSTAT[1]}; archive +{NUMSTAT[2]}: one journal row of six cells, one decision row, three source rows; no lesson), backup = HEAD, tree clean. No code change (no file under `app/`, `migrations/`, `tests/` or `catalog/` changed), NO test run (the ledger's rule «Toàn bộ bộ mặc định khi có thay đổi mã» does not apply), no fingerprint append (APPROVED at `{FP['fp']}` no. {FP['count']}), no migrate, no model call (0/0). One dry run under the lock; the real preview was SAME AFTER NORMALISATION as the rehearsal preview that had been read span by span.

What the opening wrote: the 15-field sheet of `AD-61` in ledger section 8 after the sheet of AD-35 (field 10 = {S['field10']} characters, field 11 = {S['field11']}, within the caps 700 and 500), the section-7 row OPEN → IN_PROGRESS, «Hạng mục đang làm», «Việc kế», «Kế tiếp», «Chờ chủ dự án», «Lượt trước», «Lịch» (the ninth consecutive active run), the checkpoint; one design decision in archive part B — five parts, each fitting one run, in this order: (1) raw SQL for the revision cursor and for the database-set clock (T-03, medium): the author clause of the two pointer triggers (`sow_pointer`, `migrations/commercial/001_sow.sql` lines 59-64; `influence_item_step`, `migrations/influence/001_briefs.sql` lines 114-129) and the incident trigger that overwrites caller-set `acknowledged_at` / `resolved_at` from `clock_timestamp()` (`migrations/support_desk/001_incidents.sql` lines 86 and 91); (2) audit events of one tenant not visible to another (T-06); (3) error response bodies of the four modules' routes (T-06: `tests/test_error_response_hygiene.py` covers clients, brands, campaigns only); (4) instruction-like text and HTML tags sent and returned verbatim, no authority gained, plus a pin of `textContent` in the four desk scripts (T-06); (5) the line-3 sweep for every route — LAST, its breadth is the owner's decision G-9 (the loop's standing reading B of archive part G is what a later run follows unless the owner chose A or C); G-10 is a condition of no part. The item adds tests and matrix rows only: no fingerprint (tests/ is outside its scope), the default suite only when new tests change its count, a real defect goes to section 11 and a separate change. Three sources in archive part C (the threat model, the matrix and its upkeep rule, the code and tests read by command). Owner question added to «Chờ chủ dự án»: do the caller-set times — `handed_over_at` of a brief (set by the application from the database clock), `closed_at` of a period (set once by the caller, never before `ends_at`, no clock read), `p_now` of `dunning_run` (`migrations/billing/004_payments.sql` line {F['dunning_run_line']}) — belong to the «giờ do cơ sở dữ liệu đặt» of T-03; deciding that means changing migrations, which the loop never decides.

Faults caught BEFORE the lock (none reached the repository): 19 findings in the records agent's tools (tmp/r130m-findings.txt, F1–F20 with F19 unused), all applied by the agent — among them a test scenario that the code does not refuse (the same actor inserting a revision and moving the pointer is NOT refused by the author clause), a `[^:]*` regex that could not cross the colons inside the parenthesis of the «Sàn test» row (tested by command on the real row), typed words and typed counts where the rows are lists, a vacuous assert replaced by a positive one, «hai giờ do người gọi đặt» for three times, a claim about `innerHTML` wider than its check, and an equality «preview lines == added + removed» that is false in both runs; then 2 more from the second full reading after the agent's last report (F21, F22: the raw-SQL helpers `raw_sqlstate` / `raw_update` live in the test files of influence and billing, not in `tests/agency_fixtures.py`; «dòng 3, dòng 8» of the matrix are its ROWS, file lines 13 and 19) and 4 more found by READING the preview of the main session's own rehearsal after the agent's green report (P1–P4: a lost full stop in the journal row, a claim wider than the four-pattern scan behind it, «sau khi hết kỳ» for a rule that compares a value with `ends_at`, a narrow case-sensitive clock regex); all six applied by exact match (`r130m_fix2.py`, `r130m_fix3.py`, each old string found exactly once, compile-checked, hunks listed). The main session's own generated lock script carried the OLD run's anchors (`HEAD0=253e07b`, the old floor regex) and was written fresh for a records-only run; its sandbox test ran 20 cases in a fake W and again with the real tools.

Limits: AD-61 is OPENED, nothing of its five parts is written; the sheet's test designs are requirements, not results (e.g. «the raw UPDATE of `acknowledged_at` is accepted and the stored time differs» is a prediction to prove red-then-green in run 131); the item is at no level yet (maximum L3 in the lab when its five parts are done); the breadth of part five waits for the owner's G-9; the caller-set times are the owner's question; the two existing raw-SQL pointer tests refuse a jump (42501) — the author clause, a pointer moved by raw SQL to an EXISTING revision written by another actor, has no test yet; one model, several sessions wrote the tools and the records; the rehearsal clones and folders under tmp (the records agent's clones and workspace, the own rehearsal's clones and workspace, the lock-test sandboxes, the red probe clone) wait for the owner's OK to be removed; the post-release token scan reads the whole workspace including those clones (an hour or more); the main-session usage below counts turn 1 (08:31–09:35), which closed the post-release work of run 129 — the usage tool's lower bound is the release of the run before (say so in the report; not corrected per run). Ruff on the repo's code was not run (no code changed); `r130.py` in tmp has long lines that ruff would flag — it is a tool of the run, not repo code.

Agents (usage from the application's records by `tmp/r130m_usage_evidence.py` → `evidence/AD-61/agents-usage-130.txt`; «tokens» counts the cached input tokens too): the ledger reader {sp(R['tokens'])} tokens / {R['requests']} model requests / {R['tools']} tool uses (402 of 402 lines, no stop request); the facts agent {sp(u['FACTS_TOKENS'])} tokens / {u['FACTS_REQUESTS']} requests / {u['FACTS_TOOL_USES']} tool uses; the records agent {sp(u['RECORDS_TOKENS'])} tokens / {int(u['RECORDS_S1_REQUESTS']) + int(u['RECORDS_S2_REQUESTS'])} requests / {int(u['RECORDS_S1_TOOL_USES']) + int(u['RECORDS_S2_TOOL_USES'])} tool uses in 2 sessions (the second one for the last finding); subagents together {sp(u['SUBAGENT_TOKENS'])} tokens / {u['SUBAGENT_REQUESTS']} requests / {u['SUBAGENT_TOOL_USES']} tool uses; the main session {sp(u['MAIN_TOKENS'])} tokens over {u['MAIN_TURNS']} turn(s) (the counter restarts at every turn; turn 1 ran 08:31–09:35 and closed the post-release work of run 129, turn 2 is this run's turn from 09:36) / {u['MAIN_REQUESTS']} model requests / {u['MAIN_TOOL_CALLS']} tool calls as of the usage record.

**Why:** the next arrival must not redo run 130 and must start from its real state: AD-61 is IN_PROGRESS with its sheet, no code written.

**How to apply:** run 131 takes the lock with `AD-61`, opens with review 8 no. 16 and rà 32 no. 4 (model `$W/tmp/r99.py`, counter model only with its numbers taken by script), then writes part one by fields 8, 10 and 11 of the sheet: tests first, red on a deliberately weakened copy (the author clause removed), green on SQLite (guard level) and the PostgreSQL lab, a positive control for each refusal, one matrix row with run and commit, ruff, the default suite when the test count changes; parts that depend on G-9 or G-10 are recorded as waiting for the owner. Tools of run 130 in `$W/tmp`: the closing `r130.py` + `r130_sheet.py` (an opening run: sheet by `c.add_brief` at the end of section 8, row → IN_PROGRESS, one decision, three sources), `r130_a.sh` → `r130_c.sh`, `r130_spotcheck.py` (53 checks, ten seeds), `r130_evidence.py`, `r130_messages.py`; main session: `r130m_lockall.sh` (marker → lock1 → `r130m_prepcmp.py` → lock2; {HOLD} s held), `r130m_own_reh.sh <n> green|red-dirty|red-guard`, `r130m_locktest.sh`, the anchor probes `r130m_anchorprobe.py` … `-4.py`, `r130m_readhash.py`, the post-release driver `r130m_post.py`, `r130m_usage.sh`, `r130m_evidence_agents.py`, `r130m_memory_patch.py`. Related: [[amc-run-129-closed]], [[amc-project-location-and-env-caveats]], [[feedback/amc-rehearse-before-lock]], [[feedback/amc-closing-library-gotchas]], [[derive-counters-and-silent-checks]], [[never-hand-transcribe-hashes]], [[verify-controls-positive-side]].
""").encode("utf-8"))
    REPORT.append(f"written {NEW}")
else:
    REPORT.append(f"kept {NEW} (exists)")

# ---- MEMORY.md --------------------------------------------------------------------------------------------------------------------------------
path = M / "MEMORY.md"
text, crlf = load(path)
lines = text.split("\n")
INDEX = (f"- [AMC run 130 closed]({NEW}) — run 130 (AD-61a) CLOSED 18/12/2026 {REL} (lock {HOLD} s): the OPENING run of AD-61 — records only: the 15-field sheet in "
         f"section 8 before any code (five parts, one per run; the line-3 sweep last and waiting for the owner's G-9), one design decision in part B, three sources in part C; "
         f"commit `{HEAD7}`; counters {CH}; floor {FLOOR} on `b850d68`; next run 131 opens with review 8 no. 16 and rà 32 no. 4, then part one (raw SQL for the revision "
         f"cursor and the database-set clock); detail in the file")
i129 = line_once(text, "- [AMC run 129 closed](amc-run-129-closed.md) — ", "MEMORY run-129 index line")
if i129 == 0 or not lines[i129 - 1].startswith(f"- [AMC run 130 closed]({NEW})"):
    lines.insert(i129, INDEX)
    REPORT.append("MEMORY.md: index line of run 130 inserted above run 129")
else:
    assert lines[i129 - 1] == INDEX, "the index line of run 130 differs"
    REPORT.append("MEMORY.md: index line of run 130 already there")
text = "\n".join(lines)
edits = [
    ("state after run 129 is in the file", "state after run 130 is in the file"),
    ("lock phase in two shell scripts (run 112: 98 seconds held) (per-run detail in the topic file)",
     "lock phase in two shell scripts (run 112: 98 seconds held); a generated lock script carries the OLD run's anchors, and a red-guard fault must be written by the closing tool itself to reach the guard (run 130: {HOLD} s held) (per-run detail in the topic file)"),
    ("hand-copied values caused 2 reviewer-caught discrepancies (73/72 table, f224f074 vs f274)",
     "hand-copied values caused 2 reviewer-caught discrepancies (73/72 table, f224f074 vs f274); tool copies are generated by name substitution, compared with the model and corrected only by exact match (run 130)"),
    ("numbers in backticks still need facts (per-run detail in the topic file)",
     "numbers in backticks still need facts, the preview's «ledger lines N» is not the numstat (per-run detail in the topic file)"),
    ("never hand-type them (AMC run 43 wrote 9 for 10 (per-run detail in the topic file)",
     "never hand-type them — in digits or in words (AMC run 43 wrote 9 for 10; run 130: «một»/«ba» typed while the rows held lists) (per-run detail in the topic file)"),
    ("a green mutation on PostgreSQL may be RLS — trace the lookup",
     "a green mutation on PostgreSQL may be RLS — trace the lookup; a proposed scenario is checked against the code it claims to test (run 130)"),
]
for old, new in edits:
    text, done = once(text, old, new.replace("{HOLD}", str(HOLD)), "MEMORY.md")
    REPORT.append(f"MEMORY.md: {'edited' if done else 'kept'} «{old[:48]}…»")
save(path, text, crlf)

# ---- the location note -------------------------------------------------------------------------------------------------------------------------
path = M / "amc-project-location-and-env-caveats.md"
text, crlf = load(path)
lines = text.split("\n")
OLDHEAD = "- Current state after run 129 (18/12/2026 08:28:52): HEAD `7dbd3be`, tree clean, backup = HEAD; run 129"
if any(l.startswith("- Current state after run 130 (") for l in lines):
    i = None
    REPORT.append("location: the run-130 state bullet is already there")
else:
    i = line_once(text, OLDHEAD, "location: the run-129 state bullet")
NEWHEAD = f"- Current state after run 130 (18/12/2026 {REL}): HEAD `{HEAD7}`, tree clean, backup = HEAD; run 130 (AD-61a, an OPENING run, records only) is closed — one commit, the records `{HEAD7}`, directly on the records of run 129 `7dbd3be` (ledger 31 new or changed rows, numstat +{NUMSTAT[0]} −{NUMSTAT[1]}; archive +{NUMSTAT[2]}: one journal row, one design decision, three sources; no lesson); AD-61 is IN_PROGRESS: opened by its 15-field sheet in ledger section 8 BEFORE any code (after the sheet of AD-35; field 10 = {S['field10']}, field 11 = {S['field11']} characters), one design decision in archive part B — five parts, one per run, in this order: (1) raw SQL for the revision cursor and the database-set clock (T-03: the author clause of the `sow_pointer` and `influence_item_step` triggers; the incident trigger overwriting `acknowledged_at`/`resolved_at`), (2) audit events of one tenant not leaking to another, (3) error response bodies, (4) instruction text and HTML tags (T-06), (5) the line-3 sweep LAST — its breadth is the owner's G-9 (the standing reading B of archive part G is what a later run follows unless the owner chose A or C); G-10 is a condition of no part; tests only, so no fingerprint is expected (tests/ is outside its scope); no code change, no test run, no fingerprint append (APPROVED at `{FP['fp']}` no. {FP['count']}), no migrate, no model call; lock {LOCK_AT} → released {REL} ({HOLD} s), {GAP} minutes after run 129 released; counters {CH} (DONE {F['items']['done']}, OPEN {T['OPEN']}, IN_PROGRESS 1 = AD-61, BLOCKED-OWNER {T['BLOCKED-OWNER']}); review 8 #16 and rà 32 #4 BOTH at the head of run 131; floor {FLOOR} on `b850d68` (the default suite NOT re-run: no file under app/, migrations/ or tests/ changed); next: run 131 takes the lock with `AD-61`, opens with review 8 no. 16 and rà 32 no. 4, then writes part one by fields 8, 10 and 11 of the sheet (tests first: red on a deliberately weakened copy, green on SQLite and the PostgreSQL lab, one matrix row with run and commit, ruff, the default suite when the test count changes; a real defect goes to section 11 and a separate change); NEW owner question in «Chờ chủ dự án»: do the caller-set times (`handed_over_at` of a brief, `closed_at` of a period, `p_now` of `dunning_run`) belong to the «giờ do cơ sở dữ liệu đặt» of T-03 — never decided in the loop; «từ chối phải có ghi chú», G-9, G-10 stay the owner's; rehearsal clones and folders under tmp wait for the owner's OK to be removed; the state, hazards, closing models and per-run history are in the note (the run-129 to run-122 bullets are kept below as superseded); details of run 130 in [[amc-run-130-closed]]."
if i is not None:
    lines[i] = lines[i].replace(OLDHEAD, "- Superseded state bullet after run 129 (18/12/2026 08:28:52): HEAD `7dbd3be`, tree clean; run 129", 1)
    assert lines[i].startswith("- Superseded state bullet after run 129 (18/12/2026 08:28:52): HEAD `7dbd3be`, tree clean; run 129"), lines[i][:90]
    lines.insert(i, NEWHEAD)
    REPORT.append("location: run-130 state bullet inserted; run-129 bullet demoted to «Superseded»")
stale = [k for k, l in enumerate(lines) if l.startswith("- Run 126 IN PREPARATION (label `AD-59l`")]
assert len(stale) <= 1, len(stale)
if stale:
    gone = lines.pop(stale[0])
    REPORT.append(f"location: stale bullet removed («{gone[:60]}…», {len(gone)} chars)")
else:
    REPORT.append("location: the stale «Run 126 IN PREPARATION» bullet is already gone")
save(path, "\n".join(lines), crlf)


def append(name, paragraph):
    path = M / name
    text, crlf = load(path)
    head = paragraph.strip().split("\n")[0][:60]
    if paragraph.strip() in text:
        REPORT.append(f"{name}: kept (clause already there)")
        return
    if not text.endswith("\n"):
        text += "\n"
    text += "\n" + paragraph.strip() + "\n"
    save(path, text, crlf)
    REPORT.append(f"{name}: appended «{head}…»")


append("feedback/amc-rehearse-before-lock.md", f"""
Run 130 (18/12/2026), an OPENING run with a lock of {HOLD} s (taken {GAP} minutes after the release of run 129): records only (the sheet, one decision, three sources), three agents before the lock (the ledger reader, a code-facts reader, the records agent, resumed once for a late finding). What held: (a) the records agent's tools were read IN FULL after every change, compared by sha256 with a snapshot of the readings (`tmp/r130m_readhash.py <snapshot> <tool>[@HH:MM]`, date-aware: a tool modified after the declared reading minute refuses); 20 findings went into its loop or were applied by exact match after its last report (`r130m_fix2.py`, `r130m_fix3.py`: each old string found exactly once, compile-check, the diff hunks listed against the agent's last workspace copy); (b) a regex that reads a ledger row is tested by command on the REAL row before any rehearsal (`r130m_regexprobe.py`): `[^:]*` cannot cross the colons inside the parenthesis of the «Sàn test» row; (c) the lock script of a records-only run is written FRESH: the copy generated from run 129's lock script carried `HEAD0=253e07b` and the old floor regex and would have refused the real HEAD under the lock; (d) the sandbox test of the marker + check-only lock path ran without a document clone (20 cases in a fake W, then again with the REAL tools: `R130_REAL=1 R130_TEST_TOOLS=…`); (e) the preview comparison (`r130m_prepcmp.py`) was self-tested BEFORE the lock on a SAME pair (two green attempts with other clock times) and on a DIFFERING pair (before and after a fix): SAME / DIFFERENT as required; (f) the red paths are two: a fault planted in the WORKING TREE is stopped by part C's clean-tree check («TREE DIRTY», 0 commits) — the guard itself is proven only when the fault is WRITTEN BY THE CLOSING TOOL: a probe planted in the workspace copy of `r130.py` (one trailing space in section 3) passed the lint («problems 0»), the dupe check and the shape check, and only the guard stopped it («GUARD FAILED», 0 commits) — `r130m_own_reh.sh <n> green|red-dirty|red-guard`; (g) reading the own rehearsal's preview found 4 more points after the agent's green report (a lost full stop in the journal row, a claim wider than the four-pattern scan behind it, «sau khi hết kỳ» for a rule that compares a value with `ends_at` and reads no clock, a narrow case-sensitive clock regex): the probes `r130m_anchorprobe.py` … `-4.py` check every citation of the sheet that `r130.py` does not assert itself; (h) a token diff of two green previews (before and after a fix) shows that only clock times and the fixed passages changed. A rehearsal proves that the chain runs; reading every citation against the code is what makes the sheet true.
""")

append("feedback/amc-closing-library-gotchas.md", f"""- run 130: the first line of the preview («r130: ledger lines 31, archive lines 5») counts each NEW OR CHANGED row once and skips rows equal to the old ones (blank lines), so it is NOT the numstat: added ≥ N and removed ≤ N (run 129: 17 against +17 −41; run 130: 31 against +{NUMSTAT[0]} −{NUMSTAT[1]}; the archive 5 against +{NUMSTAT[2]} −{NUMSTAT[3]}) — a commit message prints both and calls neither the other; `c._line("## 3. ")` finds headings too (a ledger heading is a row of `c.rows`), `c.add_brief` appends at the END of section 8 (assert that the row before is a field-15 row and the row after the blank line is «## 9.»); counts written as digits inside a sheet field (1 quyết định, 3 nguồn) pass the lint while the ledger rows spell them — pass counts into a sheet through `words()` too; the lint's «problems 0» does not see a changed protected section (a trailing space there passed everything but the guard)
""")

append("derive-counters-and-silent-checks.md", f"""
Run 130 (18/12/2026): (m) a number written in WORDS is a typed number too («một quyết định», «ba nguồn» in ledger texts while the rows were built from lists) — derive the words from the same lists another tool counts (`words(NDEC)`); (n) a negative assert can be vacuous — an `assert not any(…)` on a phrase the row never held proves nothing: state the positive side («việc hiện tại là AD-61» still stands exactly twice in the ledger); (o) a declared reading time is a number too: a hash snapshot declared «read in full 11:16» at 11:15:46 — take the minute from `date`, and correct the record in place when it slips; (p) the usage of a resumed agent: the agent folder's metadata holds the LAST session only while its per-request file is appended across sessions ({u['RECORDS_S1_REQUESTS']} + {u['RECORDS_S2_REQUESTS']} requests = 185 in all) — sum the per-request file and partition it by the completion events, never by the metadata alone; (q) a preview count («ledger lines 31») is a count of new or changed rows, not of added lines (+{NUMSTAT[0]}): compare the two with inequalities, never with an equality.
""")

append("never-hand-transcribe-hashes.md", f"""
Run 130 (AMC, 2026-12-18): a GENERATED copy can carry the previous run's ANCHORS although every name was substituted — the lock script generated from run 129's model still held `HEAD0=253e07b` and the old floor regex and would have refused the real HEAD under the lock. After generating, compare the copy with its model (`$W/tmp/r130m_gencmp.py <model> <copy>`: «names only» or «MORE THAN NAMES») and list every constant of the copy (HEAD, parent, tree, label, paths, regexes) against the run's values; correct only by exact match (`r130m_fix.py`, `r130m_fix2.py`, `r130m_fix3.py`: each old string found exactly once) and compile-check.
""")

append("verify-controls-positive-side.md", f"""
8. **A proposed negative-test scenario is checked against the code it claims to test before it goes into a sheet.** (AMC run 130, 2026-12-18.) The first draft of field 8 read «raw SQL moves the pointer to a revision written by someone else → refused 42501»; read against `sow_pointer`, the same actor who inserts a revision and then moves the pointer is NOT refused (the author clause is `r.author_id=current_setting('amc.user_id',true)`). State the PROPERTY (a pointer moved by raw SQL to an EXISTING revision written by ANOTHER actor is refused 42501; control: the actor's own revision is accepted) and leave the construction of «another actor» to the run that writes the test, proven red on a copy without the author clause. In the same run: a claim about existing tests («no test sends instruction text or HTML») was wider than the scan behind it (four patterns, 0 files) — a record names the scan and its patterns; «the database sets the time» was verified per module by a case-insensitive clock scan (one trigger sets times; the billing functions only read the clock inside), and the rule of `closed_at` by reading its trigger line (value compared with `ends_at`, no clock read) instead of repeating the comment of its test.
""")

print("\n".join(REPORT))
print(f"memory patch of run 130 applied to {M}")
