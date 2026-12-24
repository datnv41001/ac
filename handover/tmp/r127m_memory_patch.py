"""Run 127 (main session), after the release: the memory of the session. Every number comes from evidence/AD-59/closing-facts-127.json,
from the evidence files or from Git of the real repository (never typed here). Steps (each idempotent):
(1) writes amc-run-127-closed.md; (2) MEMORY.md: the index line of run 127 closed is added before the run-126 line, a new feedback
memory gets its index line, and the index line of the project-location memory is rewritten short; (3) the topic file of the project
location gets the «Current state after run 127» bullet (the bullet of run 126 demoted); (4) feedback topic files gain the clauses of
run 127 when not there yet, and one new feedback file is written.
Usage: r127m_memory_patch.py <memory dir> <W> <repo>     (rehearse on a COPY of the memory dir first, then run it on the real one)"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

M, W, R = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
IDX = M / "MEMORY.md"
E = W / "evidence" / "AD-59"
F = json.loads((E / "closing-facts-127.json").read_text(encoding="utf-8"))
assert F["run"] == 127 and F["label"] == "AD-59m" and F["item"] == "AD-59", (F["run"], F["label"], F["item"])
assert F["doccheck"]["names_ok"] == F["doccheck"]["names_total"] and F["doccheck"]["statements_failed"] == 0, F["doccheck"]
assert F["fingerprint"]["no_append"] is True and F["calls"]["before"] == F["calls"]["after"] == 0, (F["fingerprint"], F["calls"])
assert F["default"]["floor_unchanged"] is True and F["counters_after"] == [127, 125, 2, 45 + F["tally_delta"], 4, 28], (F["default"], F["counters_after"])


def git(*args):
    return subprocess.run(["git", "-C", str(R), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


RECORDS = git("rev-parse", "--short", "HEAD")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 127 records:"), "HEAD must be the records commit of run 127"
assert git("status", "--porcelain") == ""
assert git("rev-parse", "--short", "HEAD~1") == F["head"] and git("rev-parse", "--short", "HEAD~2") == F["sheet_commit"] and git("rev-parse", "--short", "HEAD~3") == F["prev"]
ITEM, SHEET = F["head"], F["sheet_commit"]
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", RECORDS).split("\n") if line.strip()]
ARC = [(int(a), int(d)) for a, d, n in NUMSTAT if n.endswith("ARCHIVE.md")]
LED = [(int(a), int(d)) for a, d, n in NUMSTAT if n.endswith("LEDGER.md")]
assert ARC == [(1, 0)] and len(LED) == 1 and len(NUMSTAT) == 2, (ARC, LED, NUMSTAT)
INUM = [line.split("\t") for line in git("show", "--numstat", "--format=", ITEM).split("\n") if line.strip()]
assert sorted(n for a, d, n in INUM) == sorted(F["files"]) and len(INUM) == 5, INUM
IADD, IDEL = sum(int(a) for a, d, n in INUM), sum(int(d) for a, d, n in INUM)
BYFILE = {n: (int(a), int(d)) for a, d, n in INUM}
JSADD, JSDEL = BYFILE["app/static/billing-desk.js"]
TEADD, TEDEL = BYFILE["tests/browser_billing.py"]
release_log = (W / "logs" / "AD-59m-release.log").read_text(encoding="utf-8")
RELEASED = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d) bằng run-end với token của chính lượt này", release_log).group(1)
assert "run lock released" in release_log and "run lock: none" in release_log
labels = dict(line.split("=", 1) for line in (E / "labels-127.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
assert labels["RUN"] == "127" and labels["LABEL"] == "AD-59m" and labels["ITEM_COMMIT"] == ITEM and labels["RELEASE"] == RELEASED, labels
STARTED = F["lock"].split("started=")[1]
assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", STARTED), STARTED
assert labels["LOCK_STARTED"] == STARTED, (labels["LOCK_STARTED"], STARTED)
LOCAL = timezone(timedelta(hours=7))
t0 = datetime.fromisoformat(STARTED).replace(tzinfo=LOCAL)
t1 = datetime.fromisoformat(F["lock_day"] + "T" + RELEASED).replace(tzinfo=LOCAL)
HOLD = int((t1 - t0).total_seconds())
assert 0 < HOLD < 7200 and int(labels["HOLD_SECONDS"]) == HOLD, (HOLD, labels["HOLD_SECONDS"])
DAY = f"{F['lock_day'][8:]}/{F['lock_day'][5:7]}/{F['lock_day'][:4]}"
C = F["counters_after"]
D = F["default"]
FL = (D["collected"], D["passed"], D["skipped"], D["subtests"])
FP, DC, J = F["fingerprint"], F["doccheck"], F["journeys"]
COUNTERS = "/".join(str(n) for n in C)
FLOOR = "/".join(str(n) for n in FL)
RED, GREEN = J["red"], J["green"]
assert RED[0] == "1" and GREEN[0] == 5 and F["journeys"]["screens"] >= 1, J
DRY = sorted((W / "logs").glob("AD-59m-dry-*.out"))
DRY_RAN = [p for p in DRY if "dry run complete" in p.read_text(encoding="utf-8", errors="replace")]
# the usage of every agent of the run: summed per request from the application's records (tmp/r127m_usage_evidence.py)
U = dict(line.split("=", 1) for line in (E / "agents-usage-127.txt").read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
RD = F["reader"]
assert int(U["READER_TOKENS"]) == RD["tokens"] and int(U["READER_TOOL_USES"]) == RD["tools"] and int(U["READER_REQUESTS"]) == RD["requests"], "usage file vs facts (reader)"
assert int(U["SUBAGENT_TOKENS"]) == int(U["READER_TOKENS"]) + int(U["FACTS_TOKENS"]) + int(U["RECORDS_TOKENS"]), "usage file: the roles do not add up"
assert int(U["MAIN_TOKENS"]) == sum(int(v) for k, v in U.items() if re.fullmatch(r"MAIN_TURN_\d+_TOKENS", k)), "usage file: the turns do not add up"
MODEL = subprocess.run(["docker", "ps", "--filter", "name=amc-auto-model", "--format", "{{.Names}} {{.Status}}"], capture_output=True, text=True).stdout.strip()
MODELTXT = "up" if MODEL.startswith("amc-auto-model Up") else "absent"


def local(utc):
    return datetime.fromisoformat(utc.replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")


MAIN_AS_OF = local(U["MAIN_AS_OF_UTC"])
TURN_STARTED = local(U["TURN_STARTED_UTC"])
TURNS = int(U["MAIN_TURNS"])
TOTAL = F["total_growth"]
# the preparation of the run without the lock: from the arrival that started it (first line of the state note) to the lock
NOTE0 = (W / "tmp" / "r127m-state.txt").read_text(encoding="utf-8").split("\n")[0]
ARRIVAL = re.search(r"IN PREPARATION since (\d\d:\d\d) on " + re.escape(F["lock_day"][8:10] + "/" + F["lock_day"][5:7] + "/" + F["lock_day"][:4]), NOTE0)
assert ARRIVAL, NOTE0[:120]
PREP = int((t0 - datetime.fromisoformat(F["lock_day"] + "T" + ARRIVAL.group(1) + ":00").replace(tzinfo=LOCAL)).total_seconds() // 60)
# the note of field 11 as the records agent first met it: the shortened note plus the clause the main session removed (its length measured here)
NOTE_SHORT = int(F["grown"]["11"])
CLAUSE = "; không đổi tệp Python nên không chạy lại nhóm phép thử phần ba"
SHEET11 = int(TOTAL["11"]) - NOTE_SHORT
assert NOTE_SHORT <= 220 and NOTE_SHORT + len(CLAUSE) > 220, (NOTE_SHORT, len(CLAUSE))  # the brief claimed at most 220: the first note was longer
assert SHEET11 + NOTE_SHORT <= 500 < SHEET11 + NOTE_SHORT + len(CLAUSE), (SHEET11, NOTE_SHORT, len(CLAUSE))  # the whole run: within the cap now, over it with the first note
LIM = json.loads((W / "tmp" / "r127-texts.json").read_text(encoding="utf-8"))["luottruoc_limits"]
L125 = re.search(r"số của lượt 125: SQLite (\d+) đạt (\d+) bỏ qua, lab (\d+) đạt", LIM)
assert L125, LIM

NAME = "amc-run-127-closed"
BODY = f"""---
name: {NAME}
description: AMC run 127 (AD-59m) CLOSED {DAY} {RELEASED} — a PAGE run: the billing desk page shows the note of a refund decision
  (decisionNote, two uses, textContent), the fifth Chromium journey red on the old page then five green, three documents repaired;
  sheet commit then item commit then records; no fingerprint append; floor kept; what run 128 does
metadata:
  type: project
---

Run 127 (label `AD-59m`, item `AD-59`, still IN_PROGRESS) closed on {DAY}: lock {STARTED[11:]} → released {RELEASED} ({HOLD} s), after {PREP} minutes of preparation WITHOUT the lock (three agents before the lock: the ledger reader, a page-facts reader, the records agent on its own clone; rehearsals 5, 6 and 7 of the whole chain green on fresh clones). Commits on local `main`: sheet `{SHEET}` (fields 8 and 11 of the AD-59 sheet BEFORE the code), item `{ITEM}` (exactly five files, +{IADD}/−{IDEL}: `app/static/billing-desk.js` +{JSADD}/−{JSDEL} — one helper `decisionNote`, used twice: the request row of «Các yêu cầu hoàn tiền» after the reference of a recording and the request's line under its payment in «Các lần thanh toán»; `tests/browser_billing.py` +{TEADD}/−{TEDEL} — the fifth journey `test_owner_reads_the_note_of_a_refund_decision_through_the_page` and its docstring paragraph, the four older journeys byte for byte; `docs/BILLING-OPERATIONS.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/PR9-TRACEABILITY.md` repaired in the same commit), records `{RECORDS}` (ledger {LED[0][0]} lines rewritten, archive +{ARC[0][0]} journal row; no decision row, no lesson). HEAD `{RECORDS}`, tree clean, backup = HEAD.

What it did and measured: the fifth journey RED on the old page on a clone before the lock ({RED[0]} failed in {RED[4]} s, at the first note assertion) and five journeys GREEN under the lock on `{ITEM}` ({GREEN[0]} passed in {GREEN[1]} s; {J['screens']} note screenshots in `evidence/AD-59/screens-127/`); the document check by command (`tmp/r127m_doccheck.py`) {DC['names_ok']} of {DC['names_total']} names, {DC['statements_ok']} statements, identical on the working tree and on the committed tree; ruff clean; the runtime check APPROVED at `{FP['fp']}` no. {FP['count']} at the head, on the copied tree and on the committed tree — NO append (app/static and tests/ are outside the fingerprint scope), no migrate, no model call ({F['calls']['before']}/{F['calls']['after']}); the default suite on the clean tree of `{ITEM}` at {D['suite_at']}: {D['collected']} collected, {D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests in {D['seconds']} s — the floor KEEPS {FLOOR} (pytest never collects tests/browser_*.py). The head of «Sàn test» carries this measurement, the run-125 head demoted behind it. Counters `{COUNTERS} / {F['items']['total']} / {F['items']['done']}`; field growth of the whole run: field 10 +{TOTAL['10']}, field 11 +{TOTAL['11']} (the review-12 caps 700/500).

Faults caught before the lock (none reached the repo): (1) the note placed between the state and the reference of a recorded refund broke the FIXED fourth journey («đã ghi · mã tham chiếu …» is asserted contiguous) → the note moved after the reference, all five journeys re-run; (2) the records agent's closing refused the note of field 11: filled it measured {NOTE_SHORT + len(CLAUSE)} characters against the 220 the brief claimed, and with the sheet amendment (+{SHEET11}) the whole run would have reached {SHEET11 + NOTE_SHORT + len(CLAUSE)} of the cap of 500 → the clause about the Python tests ({len(CLAUSE)} characters) was dropped from the note (now {NOTE_SHORT}; the limit stays in the «Lượt trước» row); (3) reading `r127.py` in full: a fact indexed by a loop variable left behind (worked by accident), the last segment of «Kế tiếp» located by the number of the run before the previous one (correct result, misleading), typed figures inside the evidence summary → fixed, rehearsed again. Under the lock one stopped dry run (`logs/AD-59m-dry-1.out`, empty: the dry run was started while the default suite was still running, so its log had no end line; nothing written; {len(DRY)} dry logs, {len(DRY_RAN)} ran through) — the order is: wait for the suite's `.done`, then the dry run.

Limits: the full PostgreSQL suite is not re-run on the rebuilt lab; the Python tests of part three are not re-run (no Python file changed; their numbers are those of run 125, carried from the ledger's field 11: SQLite {L125.group(1)} passed {L125.group(2)} skipped, lab {L125.group(3)} passed); «từ chối phải có ghi chú» (a rejection needs a note) stays the owner's open question; one model, several sessions wrote code, tests, documents and records; no real user was asked; carried «Chỉ báo, chưa sửa» list unchanged (no new counted fault found by this run's full read).

Agents (usage from the application's records by `tmp/r127m_usage_evidence.py` → `evidence/AD-59/agents-usage-127.txt`; «tokens» counts the cached input tokens too): the ledger reader {U['READER_TOKENS']} tokens / {U['READER_REQUESTS']} model requests / {U['READER_TOOL_USES']} tool uses; the facts agent {U['FACTS_TOKENS']} tokens / {U['FACTS_TOOL_USES']} tool uses (its per-request file was rotated away: the application keeps only three model-io files); the records agent {U['RECORDS_TOKENS']} tokens / {U['RECORDS_REQUESTS']} model requests / {U['RECORDS_TOOL_USES']} tool uses; subagents together {U['SUBAGENT_TOKENS']} tokens / {U['SUBAGENT_TOOL_USES']} tool uses; the main session {U['MAIN_TOKENS']} tokens over {TURNS} turns (the counter restarts at every turn; the turns are counted from the first turn.started after the release of run 126 at {TURN_STARTED} — that first turn closed the state note of run 126, so its tokens are counted here by the rule) / {U['MAIN_REQUESTS']} model requests / {U['MAIN_TOOL_CALLS']} tool calls as of {MAIN_AS_OF}; model calls of the product before/after {F['calls']['before']}/{F['calls']['after']}; container `amc-auto-model` {MODELTXT}.

**Why:** the next arrival must not redo run 127 and must start from its real state.

**How to apply:** run 128 = the CLOSING run of AD-59 — rerun every Chromium journey and the full PostgreSQL suite on the lab, check field 10 by command, move the sheet to archive part E, write «Thách thức dành cho người phản biện» and the L level reached (the model: the closing of an earlier closed item — find it in the journal of archive part A and reuse its tools); «a rejection needs a note» stays the owner's question. Review 8 no. 16 and rà 32 no. 4 both at the head of run 131. Tools of run 127 in `$W/tmp`: closing `r127.py` (the model of «a page run with a sheet commit and no fingerprint»: floor kept, stated not moved), `r127_a.sh` → `r127_sheet.sh`/`r127_sheet.py` → `r127_copy.sh` + `r127_item_message.py` (item commit) → `r127_journey.sh` → `r127_default.sh` → `r127_c.sh`; document check `r127m_doccheck.py`; lock `r127m_lock.sh`; post `r127m_post.py`, `r127m_scan.sh` (token scan in the background), `r127m_usage_agents.py` + `r127m_usage_evidence.py` + `r127m_usage.sh`; rehearsal `r127rec_rehrun.sh <n>` + `r127_rehearse_setup.py` (under a minute per attempt). Related: [[amc-run-126-closed]], [[amc-project-location-and-env-caveats]], [[feedback/amc-rehearse-before-lock]], [[feedback/amc-page-run-older-journeys]].
"""
target = M / f"{NAME}.md"
target.write_text(BODY, encoding="utf-8", newline="\n")
print("written", target.name, len(BODY), "chars")

raw = IDX.read_bytes().decode("utf-8")
eol = "\r\n" if "\r\n" in raw else "\n"
lines = raw.replace("\r\n", "\n").split("\n")
NEW127 = (f"- [AMC run 127 closed]({NAME}.md) — run 127 (AD-59m) CLOSED {DAY} {RELEASED} (lock {HOLD} s): a PAGE run — "
          f"`app/static/billing-desk.js` shows the note of a refund decision (`decisionNote`, two uses, textContent); the fifth Chromium journey red on "
          f"the old page ({RED[0]} failed, {RED[4]} s) then five green ({GREEN[0]} passed, {GREEN[1]} s); three documents repaired (document check "
          f"{DC['names_ok']}/{DC['names_total']} names, {DC['statements_ok']} statements); sheet `{SHEET}`, item `{ITEM}`, records `{RECORDS}`; no "
          f"fingerprint append, no model call; default suite {FLOOR} on `{ITEM}` (floor kept); counters {COUNTERS}; next run 128 = the closing run "
          f"of AD-59; detail in the file")
NEWFB = ("- [AMC page runs: older journeys assert contiguous spans](feedback/amc-page-run-older-journeys.md) — put new page text outside every "
         "span a FIXED journey asserts as contiguous, and run ALL older journeys on the new page before freezing (run 127: the note between state "
         "and reference broke the fourth journey)")
LOC = ("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — work only on local `main` in "
       "`Documents\\Codex\\2026-11-23\\o\\outputs\\AMC-STRATEGY-PROVENANCE-01\\main` (`AMC-MAIN-INTEGRATION` is read-only; no push until "
       "the user asks); a 15-minute automation sends each run as the next prompt; READ the note's «Current state after run» bullet "
       "FIRST, then `docs/AMC-AUTO-DEV-LEDGER.md`; user writes Vietnamese; state after run 127 is in the file")
if not any(l.startswith("- [AMC run 127 closed](") for l in lines):
    at = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 126 closed](")]
    assert len(at) == 1, at
    lines.insert(at[0], NEW127)
if not any(l.startswith("- [AMC page runs: older journeys assert contiguous spans](") for l in lines):
    after = [i for i, l in enumerate(lines) if l.startswith("- [AMC browser journeys: measure after transitions](")]
    assert len(after) == 1, after
    lines.insert(after[0] + 1, NEWFB)
iloc = [i for i, l in enumerate(lines) if l.startswith("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) —")]
assert len(iloc) == 1, iloc
lines[iloc[0]] = LOC
IDX.write_bytes(eol.join(lines).encode("utf-8"))
print("MEMORY.md:", len(lines), "lines,", IDX.stat().st_size, "bytes")

# (2) the topic file of the project location
loc = M / "amc-project-location-and-env-caveats.md"
t = loc.read_bytes().decode("utf-8")
leol = "\r\n" if "\r\n" in t else "\n"
tl = t.replace("\r\n", "\n").split("\n")
STATE = (f"- Current state after run 127 ({DAY} {RELEASED}): HEAD `{RECORDS}`, tree clean; run 127 (AD-59m, a PAGE run) is closed — commits "
         f"`{SHEET}` (sheet: fields 8 and 11 before the page), `{ITEM}` (the page `app/static/billing-desk.js` shows the note of a refund decision; the "
         f"fifth Chromium journey in `tests/browser_billing.py`; three documents repaired; document check {DC['names_ok']}/{DC['names_total']} names, "
         f"{DC['statements_ok']} statements), `{RECORDS}` (records); counters {COUNTERS}/{F['items']['total']}/{F['items']['done']}; review 8 #16 and "
         f"rà 32 #4 both at the head of run 131; floor {FLOOR} on `{ITEM}` (default suite re-run; the page and the journey add no test to it); "
         f"fingerprint `{FP['fp']}` no. {FP['count']} (no append: `app/static` and `tests/` are outside its scope); lab billing line at level 5, "
         f"`amc-auto-model` {MODELTXT}, full PostgreSQL suite NOT re-run on the rebuilt lab; AD-59 IN_PROGRESS: run 128 = the CLOSING run of the item "
         f"(rerun every Chromium journey and the full PostgreSQL suite on the lab, check field 10 by command, sheet to archive part E, «Thách thức dành "
         f"cho người phản biện» and the L level reached); «từ chối phải có ghi chú» stays the owner's question; the state, hazards, closing models and "
         f"per-run history are in the note (the run-126 to run-122 bullets are kept below as superseded); details of run 127 in [[{NAME}]].")
if any(l.startswith("- Current state after run 127") for l in tl):
    print("project location: the state bullet of run 127 already stands")
else:
    old = [i for i, l in enumerate(tl) if l.startswith("- Current state after run 126")]
    assert len(old) == 1, old
    tl[old[0]] = tl[old[0]].replace("- Current state after run 126", "- Superseded state bullet after run 126", 1)
    tl.insert(old[0], STATE)
    loc.write_bytes(leol.join(tl).encode("utf-8"))
    print("project location: state bullet of run 127 inserted at line", old[0] + 1)

# (3) one new feedback file and the clauses of run 127 in the feedback topic files
NEWFILE = M / "feedback" / "amc-page-run-older-journeys.md"
NEWFILE.parent.mkdir(parents=True, exist_ok=True)
NEWFILE.write_text(f"""---
name: amc-page-run-older-journeys
description: AMC page runs — a FIXED journey asserts some spans of a row as contiguous; new page text goes outside every asserted span, and ALL older journeys run on the new page before the files are frozen
metadata:
  type: feedback
---

In an AMC page run (a change of a page under `app/static/` with a new Chromium journey in `tests/browser_*.py`) the older journeys of the same file stay byte for byte and assert spans of the rendered rows as CONTIGUOUS text (run 127: the fixed fourth journey of `tests/browser_billing.py` asserts «đã ghi · mã tham chiếu …» of a recorded refund).

**Why:** in run 127 (18/12/2026) the note of a refund decision was first placed between the state and the reference of a recorded refund: the NEW journey was green and the FIXED fourth journey went red on the new page. The note moved after the reference (before «xét lúc»); all five journeys were green again. Nothing reached the repo, but the fault would have been found under the lock.

**How to apply:** before freezing the item files of a page run, (1) grep the older journeys of the file for the text of the row being changed (`to_contain_text` with « · » chains) and put the new text outside every asserted span; (2) run the WHOLE file on the new page, not only the new journey (run 127: 5 passed in {GREEN[1]} s under the lock, {GREEN[0]} journeys); (3) keep the older journeys byte for byte and assert it in the commit tool (`tmp/r127_item_message.py`: the file without the new journey equals HEAD). My interpretation (main session): the rule generalises to any list row where a fixed journey pins the order of parts. Related: [[feedback/amc-browser-journey-reduced-motion-measurement]], [[amc-run-127-closed]], [[amc-run-123-closed]].
""", encoding="utf-8", newline="\n")
print("written", NEWFILE.name)
CLAUSES = {
    "feedback/amc-rehearse-before-lock.md": [
        f"Run 127 (18/12/2026), a PAGE run with a sheet commit — three agents before the lock (the ledger reader, a page-facts reader, the records agent "
        "on its own clone), the five item files frozen behind a sha256 marker, the item-commit step rehearsed by the main session, the records chain "
        f"rehearsed on fresh clones (attempts 5, 6 and 7 after the agent's report: about a minute each), then the lock phase in the main "
        f"session's own shell scripts: lock {STARTED[11:]} → released {RELEASED} ({HOLD} s). The records agent reported one BLOCKING fault of the main "
        "session's input (a note of field 11 too long for the review-12 cap): its rehearsal caught what the brief's own claim hid. Under the lock: the "
        "journeys, the default suite in the background, the dry run ONLY after the suite's `.done` (run 127: a dry run started during the suite stopped "
        "with an AttributeError in run_close.pytest_log — nothing written, one empty dry log kept as «stopped»)."],
    "feedback/amc-run-preparation-pitfalls.md": [
        f"Run 127: (a) the default suite never collects tests/browser_*.py (pytest's default file patterns) — a page/journey-only run keeps the floor "
        f"(measured: {FLOOR} before and after; collect-only on the clone shows the count) — still run it, the number is measured under the lock; "
        "(b) a cap claimed in a brief is not a measurement: the note of field 11 «at most 220 characters» filled to "
        f"{NOTE_SHORT + len(CLAUSE)}, and with the sheet amendment the whole run would have reached {SHEET11 + NOTE_SHORT + len(CLAUSE)} of the cap of 500 — "
        "fill every text with real-shaped values and MEASURE before freezing; "
        "(c) the application keeps only its THREE newest model-io files: with three agents per run the first one's file is gone before the run ends — "
        "run the usage tool right after every agent completes (the sums were kept; the evidence tool cross-checks them against the app log)."],
    "derive-counters-and-silent-checks.md": [
        f"Run 127: (h) a leaked loop variable as a dict key — `c.fact(**{{name: …}})[name]` in the records agent's closing worked only because a loop "
        "above ended on the string «committed»; found by reading `r127.py` line by line after the agent's GREEN report (the rehearsal proves that a "
        "script runs, not that each line means what it says); replaced by an explicit key and rehearsed again. "
        "(i) typed figures inside an EVIDENCE tool count too: the summary of run 127 carried «517 of 517», «306 266» and the carried counts typed by "
        "hand — now read from closing-facts-127.json and the reader report."],
    "verify-pre-compaction-anchors-before-closing.md": [
        f"Run 127: the reader agent of a run writes its reconciliation sentence in its OWN wording — r126.py's regex for «content chars excluding …» did "
        "not match the sentence of run 127 («wc -l -c -m … → 426 380180 307118 … = 306266»). The records brief printed the real sentence (by command) "
        "and demanded a new regex plus a cross-check by command of the ledger at the base commit (306 266 characters without CR and LF, 426 lines)."],
}
for name, clauses in CLAUSES.items():
    p = M / name
    t = p.read_bytes().decode("utf-8")
    ceol = "\r\n" if "\r\n" in t else "\n"
    body = t.rstrip("\r\n")
    added = 0
    for clause in clauses:
        if clause[:40] in t:
            continue
        body += ceol + ceol + clause
        added += 1
    p.write_bytes((body + ceol).encode("utf-8"))
    print("clauses appended:", name, added)
