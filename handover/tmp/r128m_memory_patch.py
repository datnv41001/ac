"""Run 128 (main session), after the release: the memory of the session. Every number comes from evidence/AD-59/closing-facts-128.json,
labels-128.txt, agents-usage-128.txt, the release log or Git of the real repository (never typed here). Steps (each idempotent):
(1) writes amc-run-128-closed.md; (2) MEMORY.md: the index line of run 128 closed is added before the run-127 line, the index line of
the project-location memory is rewritten short; (3) the topic file of the project location gets the «Current state after run 128»
bullet in place of the OPEN-RUN bullet, the bullet of run 127 demoted; (4) feedback topic files gain the clauses of run 128.
Usage: r128m_memory_patch.py <memory dir> <W> <repo>     (rehearse on a COPY of the memory dir first, then run it on the real one)"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

M, W, R = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
IDX = M / "MEMORY.md"
E = W / "evidence" / "AD-59"
F = json.loads((E / "closing-facts-128.json").read_text(encoding="utf-8"))
assert F["run"] == 128 and F["label"] == "AD-59n" and F["item"] == "AD-59", (F["run"], F["label"], F["item"])
assert F["fingerprint"]["no_append"] is True and F["fingerprint"]["approved"] is True and F["calls"]["before"] == F["calls"]["after"] == 0, (F["fingerprint"], F["calls"])
assert F["default_suite_run"] is False and F["counters_after"] == [128, 126, 2, 45 + F["tally_delta"], 5, 29], (F["default_suite_run"], F["counters_after"])


def git(*args):
    return subprocess.run(["git", "-C", str(R), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


RECORDS = git("rev-parse", "--short", "HEAD")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 128 records:"), "HEAD must be the records commit of run 128"
assert git("status", "--porcelain") == ""
assert git("rev-parse", "--short", "HEAD~1") == F["prev"] == F["head"], (git("rev-parse", "--short", "HEAD~1"), F["prev"])
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", RECORDS).split("\n") if line.strip()]
assert sorted(n for a, d, n in NUMSTAT) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"], NUMSTAT
ARC = next((int(a), int(d)) for a, d, n in NUMSTAT if n.endswith("ARCHIVE.md"))
LED = next((int(a), int(d)) for a, d, n in NUMSTAT if n.endswith("LEDGER.md"))
assert ARC[1] == 0 and ARC[0] == 2 and LED[1] > 0, (ARC, LED)
release_log = (W / "logs" / "AD-59n-release.log").read_text(encoding="utf-8")
RELEASED = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release_log).group(1)
assert "run lock released" in release_log and "run lock: none" in release_log
labels = dict(line.split("=", 1) for line in (E / "labels-128.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
assert labels["RUN"] == "128" and labels["LABEL"] == "AD-59n" and labels["RECORDS_COMMIT"] == RECORDS and labels["RELEASE"] == RELEASED, labels
STARTED = F["lock"].split("started=")[1]
assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", STARTED), STARTED
assert labels["LOCK_STARTED"] == STARTED, (labels["LOCK_STARTED"], STARTED)
LOCAL = timezone(timedelta(hours=7))
t0 = datetime.fromisoformat(STARTED).replace(tzinfo=LOCAL)
t1 = datetime.fromisoformat(F["lock_day"] + "T" + RELEASED).replace(tzinfo=LOCAL)
HOLD = int((t1 - t0).total_seconds())
assert 0 < HOLD < 7200 and int(labels["HOLD_SECONDS"]) == HOLD, (HOLD, labels["HOLD_SECONDS"])
HOLD_MIN, HOLD_SEC = HOLD // 60, HOLD % 60
DAY = f"{F['lock_day'][8:]}/{F['lock_day'][5:7]}/{F['lock_day'][:4]}"
# the preparation of the run without the lock: from the arrival that started it (first line of the state note) to the lock
NOTE0 = (W / "tmp" / "r128m-state.txt").read_text(encoding="utf-8").split("\n")[0]
ARRIVAL = re.search(r"IN PREPARATION since (\d\d:\d\d) on " + re.escape(F["lock_day"][8:10] + "/" + F["lock_day"][5:7] + "/" + F["lock_day"][:4]), NOTE0)
assert ARRIVAL, NOTE0[:120]
PREP = int((t0 - datetime.fromisoformat(F["lock_day"] + "T" + ARRIVAL.group(1) + ":00").replace(tzinfo=LOCAL)).total_seconds() // 60)
C = F["counters_after"]
I, PG, J, FP, RD = F["items"], F["pg"], F["journeys"], F["fingerprint"], F["reader"]
FL = F["floor"]
COUNTERS = "/".join(str(n) for n in C)
FLOOR = "/".join(str(n) for n in FL)
KNOWN, NEW, GONE = PG["known_failed"], PG["new_failed"], PG["gone_failed"]
SK_STILL, SK_NEW = PG["known_skipped_still"], PG["new_skipped"]
assert PG["collected"] == PG["passed"] + PG["failed"] + PG["skipped"], PG
assert J["collected"] == J["passed"] + J["failed"] + J["skipped"], J
assert labels["PG"] == f"{PG['passed']}/{PG['failed']}/{PG['skipped']}/{PG['subtests']}" and labels["JOURNEYS"] == f"{J['passed']}/{J['failed']}/{J['skipped']}", labels
assert labels["FLOOR"] == FLOOR and labels["FLOOR_DELTA"] == "0", labels
PG_VERDICT = (f"{PG['passed']} passed, {PG['failed']} failed (all {len(KNOWN)} the known AD-44 tests: " + "; ".join(f"`{t.split('::')[0].replace('tests/', '')}::{t.split('::')[1]}`" for t in KNOWN) + f"), {PG['skipped']} skipped"
              if not NEW and not GONE else f"{PG['passed']} passed, {PG['failed']} failed ({len(KNOWN)} known of AD-44, {len(NEW)} new: {'; '.join(NEW)}; {len(GONE)} of the known ones now pass), {PG['skipped']} skipped")
SKIP_TXT = f"{len(SK_STILL)} of the 6 known skips again, {len(SK_NEW)} new" if len(SK_NEW) or len(SK_STILL) != 6 else "the 6 known skips again"
# the previous measurement, parsed from the committed row (never typed)
_row = next(r for r in git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n") if r.startswith("| Bộ đầy đủ có PostgreSQL |"))
_pm = re.search(r"Trước đó, chạy ở lượt (\d\d:\d\d) đến (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) đạt, (\d+) lỗi, (\d+) bỏ qua, (\d+) xfail, (\d+) subtest đạt \(([\d,]+) s theo pytest, (\d+) s theo đồng hồ", _row)
assert _pm and _pm.group(4) == "ec7f755", _pm and _pm.groups()
PREVTXT = (f"run 113 on {_pm.group(3)} (tree `{_pm.group(4)}`) — {_pm.group(5)} passed, {_pm.group(6)} failed, {_pm.group(7)} skipped, "
           f"{_pm.group(9)} subtests ({_pm.group(10)} s by pytest)")


def n(value):  # thousands separated by spaces, the ledger's way
    return f"{int(value):,}".replace(",", " ")

# the journeys that were red already in run 113: the three names of the row «Sàn test» at the records of run 127 (read by command)
_san = next(r for r in git("show", f"{F['prev']}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n") if r.startswith("| Sàn test |"))
KNOWN3 = {n for n in re.findall(r"`([\w/.]+\.py::\w+)`", _san) if n.startswith("browser_")}  # the row also names two non-journey tests
assert len(KNOWN3) == 3, KNOWN3


def short(t):
    return t.split("::")[0].replace("tests/", "") + "::" + t.split("::")[1].split("[")[0]


J_OLD_RED = [t for t in J["failed_ids"] if short(t) in KNOWN3]
J_NEW = [t for t in J["failed_ids"] if short(t) not in KNOWN3]
NAMES = lambda ids: "; ".join(f"`{short(t)}`" for t in ids)  # noqa: E731
J_LIMIT = (f"{len(J_OLD_RED)} red already in run 113 "
           f"({NAMES(J_OLD_RED)}; the other {3 - len(J_OLD_RED)} of those three passed this time)"
           + (f" and {len(J_NEW)} NEW since run 113 ({NAMES(J_NEW)})" if J_NEW else "")) if J["failed"] and J["audit_red"] == J["failed"] else \
          f"{J['audit_red']} contrast audits; " + NAMES(J["failed_ids"])
if J["failed"] == 0:
    J_VERDICT = f"{J['passed']} passed, {J['skipped']} skipped, 0 failed"
elif J["audit_red"] == J["failed"]:
    J_VERDICT = f"{J['passed']} passed, {J['skipped']} skipped, {J['failed']} failed — contrast audits of the shared accessibility helper in journeys of other modules: {J_LIMIT}"
else:
    J_VERDICT = f"{J['passed']} passed, {J['skipped']} skipped, {J['failed']} failed ({J['audit_red']} contrast audits; " + NAMES(J["failed_ids"]) + ")"
BILLING = "green" if F["billing_lab_red"] == 0 else f"RED ({F['billing_lab_red']} of the billing journeys)"
# the usage of every agent of the run: summed per request from the application's records (tmp/r128m_usage_evidence.py)
U = dict(line.split("=", 1) for line in (E / "agents-usage-128.txt").read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
assert int(U["READER_TOKENS"]) == RD["tokens"] and int(U["READER_TOOL_USES"]) == RD["tools"] and int(U["READER_REQUESTS"]) == RD["requests"], "usage file vs facts (reader)"
assert int(U["SUBAGENT_TOKENS"]) == int(U["READER_TOKENS"]) + int(U["FACTS_TOKENS"]) + int(U["RECORDS_TOKENS"]), "usage file: the roles do not add up"
assert int(U["MAIN_TOKENS"]) == sum(int(v) for k, v in U.items() if re.fullmatch(r"MAIN_TURN_\d+_TOKENS", k)), "usage file: the turns do not add up"
REC_TOOLS = sum(int(v) for k, v in U.items() if re.fullmatch(r"RECORDS(_S\d+)?_TOOL_USES", k))
REC_REQ = sum(int(v) for k, v in U.items() if re.fullmatch(r"RECORDS(_S\d+)?_REQUESTS", k))
assert REC_REQ > 0 and REC_TOOLS == int(U["SUBAGENT_TOOL_USES"]) - int(U["READER_TOOL_USES"]) - int(U["FACTS_TOOL_USES"]), (REC_REQ, REC_TOOLS)
REC_SESSIONS = len([k for k in U if re.fullmatch(r"RECORDS_S\d+_TOOL_USES", k)]) or 1
MODEL = subprocess.run(["docker", "ps", "--filter", "name=amc-auto-model", "--format", "{{.Names}} {{.Status}}"], capture_output=True, text=True).stdout.strip()
MODELTXT = "up" if MODEL.startswith("amc-auto-model Up") else "absent"


def local(utc):
    return datetime.fromisoformat(utc.replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")


MAIN_AS_OF = local(U["MAIN_AS_OF_UTC"])
TURN_STARTED = local(U["TURN_STARTED_UTC"])
TURNS = int(U["MAIN_TURNS"])
# measured, never typed: the rehearsal attempts of the records chain, the dry runs under the lock, the rows of section 11 the run touched
REH = len(list((W / "tmp").glob("r128rec-reh-*-real.log")))
DRY = sorted((W / "logs").glob("AD-59n-dry-*.out"))
DRY_RAN = [p for p in DRY if "dry run complete" in p.read_text(encoding="utf-8", errors="replace")]
DRYTXT = (f"{len(DRY)} dry run(s) of the closing under the lock, {len(DRY_RAN)} of them ran through" if len(DRY) != 1 else "one dry run of the closing under the lock, and it ran through")
S11 = 6 if (J["failed"] > 0 and J["audit_red"] == J["failed"]) else 5
NAME = "amc-run-128-closed"
BODY = f"""---
name: {NAME}
description: AMC run 128 (AD-59n) CLOSED {DAY} {RELEASED} — the MEASUREMENT run of the closing of AD-59: under one lock of
  {HOLD_MIN} min the full PostgreSQL suite on the rebuilt lab ({PG_VERDICT.split(' (')[0]}) and {J['files']} browser journey files on
  the lab branch; records commit only; five faults caught before the lock; what run 129 does
metadata:
  type: project
---

Run 128 (label `AD-59n`, item `AD-59`, still IN_PROGRESS) closed on {DAY}: lock {STARTED[11:]} → released {RELEASED} ({HOLD} s = {HOLD_MIN} min {HOLD_SEC} s), after {PREP} minutes of preparation WITHOUT the lock (three agents: the ledger reader, a closing-facts reader, the records agent in two passes); {REH} rehearsal attempts of the records chain in all on fresh clones (the agent's, then the main session's after it had read every tool line by line, found five faults and run three variants). The hold of {HOLD_MIN} minutes is above the sixty-minute guideline: the two test arms alone need it (the precedent is run 113: 78 min 41 s), an abort rule was written down before the lock (arm 1 stopped at 95 minutes, release before 110) and was not needed. One commit on local `main`: records `{RECORDS}` (ledger {LED[0]} lines rewritten, archive +{ARC[0]}: one journal row of six cells and one measurement row; no decision row, no fingerprint row, no lesson), directly on the records of run 127 `{F['prev']}`. HEAD `{RECORDS}`, tree clean, backup = HEAD. No code change, no document change outside the ledger and the archive, no item commit, no default-suite run (the code tree equals the floor tree `{F['floor_tree']}`: only the two record documents differ), no fingerprint append (the head check APPROVED at `{FP['fp']}` no. {FP['count']}), no migrate, no model call ({F['calls']['before']}/{F['calls']['after']}); container `amc-auto-model` {MODELTXT}.

What it measured under the lock, on the clean tree `{F['head']}` ({PG['started']} → {PG['ended']} and {J['started']} → {J['ended']}):
- arm 1 = the full PostgreSQL suite on the lab (`AMC_TEST_PG=1`, lab env sourced in a subshell, `--tb=short -rfs --no-fold-skipped`): {PG['collected']} collected, {PG_VERDICT}, {PG['subtests']} subtests passed, {PG['seconds']} s by pytest, {PG['wall']} s by the clock (`.times`), exit {PG['exit']}; skips: {SKIP_TXT}, each named with its reason in the ledger row. The measurement before: {PREVTXT}.
- arm 2 = {J['files']} pytest-able browser journey files on the lab branch in ONE sequential process after arm 1 ({J['server_files']} files need a live server and are not measured): {J['collected']} collected, {J_VERDICT}, {J['seconds']} s, exit {J['exit']}; the billing journeys `{BILLING}`; the journeys' `knowledge-browser-evidence/` was moved out of the repo root to `logs/AD-59n-knowledge-browser-evidence-lab/`.
The ledger rows «Bộ đầy đủ có PostgreSQL» (new head, the run-113 head demoted behind «Trước đó, …»), «Sàn test», «Kiểm thử», «Lab», {S11} rows of section 11, the AD-59 sheet (fields 10, 11, 14, 15: field 10 now ends «Chưa làm: đóng L3 (lượt 129).»), the section-7 row (still IN_PROGRESS), «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp» and the checkpoint carry the two measurements. Counters `{COUNTERS} / {I['total']} / {I['done']}`; the SQLite floor keeps `{FLOOR}` on `{F['floor_tree']}` (not re-run). Evidence `evidence/AD-59/` with the number 128; the red arm logs are NOT copied (a redacted summary each: the FAILED and SKIPPED lines).

Faults caught BEFORE the lock (none reached the repo; each one would have stopped the closing under the lock): (1) the agent's first draft read the bracket of pytest's skip summary as an index — it is a COUNT; (2) its second draft paired the folded skip lines to the test function containing that line — pytest 9.2.0 folds by (file, line, reason) where file:line is the place the skip is RAISED, and two of the six known skips come from the fixture `sqlite_gate_only` (tests/test_evidence_statement_scope.py:21, imported by tests/test_reviewer_qualification_scope.py); (3) `-rs` REPLACES pytest's default report chars `fE`, so the short summary names no FAILED test at all (the run-113 journeys log holds none) — the rehearsal placeholders had invented FAILED lines; (4) the placeholders were fitted to the parser (no FAILURES section, a single progress line); (5) three text faults in the preview (row «Kiểm thử» lost the older chain and its final period; the journal row glued the reader's sentence in bare; the «Đo lại ở lượt 128» sentences named no counts). Fixes: both arms run `--tb=short -rfs --no-fold-skipped` (one «SKIPPED <test id> - Skipped: <reason>» line per skipped test), the parser reads that form, the two regexes of the closing were applied to three REAL logs of earlier runs, the red paths of the journeys were rehearsed (red as in run 113; one billing journey red), the whole preview was read. UNDER the lock one fault of the main session's own arm script: an `exit 0` inside the `{{ … }} > log` group of `r128_labjourneys.sh` ended the script right after «journeys end», before the move of `knowledge-browser-evidence/` out of the repo root (a brace group is not a subshell; the records rehearsal never runs the arms and `bash -n` cannot see it) — the folder was moved by hand with the script's own command at 06:00:14 and the script was fixed after the release. {DRYTXT[0].upper() + DRYTXT[1:]}.

Limits: AD-59 is NOT closed — run 129 is the WRITING run of the closing (sheet to archive part E with «Kết quả» and «Thách thức dành cho người phản biện», the L level reached, section 7 → DONE, sections 9 and 12, the three documents); the three AD-44 tests stay red (historical-revision code that does not start at the schema gate 27); the contrast audits of other modules' journeys: {J_LIMIT}; the new one {NAMES(J_NEW)} is red 3 of 3 ALONE on the current tree (after the release, `tmp/r128m_alone.sh`), so it is deterministic on this tree and not a timing fluke, its introducing change is NOT identified (since 15/12 only `billing-desk.css`, `billing-desk.js` and `index.html` changed under `app/static`; a bisect against the lab is impossible: the live server of the old trees does not start on the rebuilt lab — `logs/AD-59n-product-guide-bisect-NOTE.txt`); the section-11 row «Ba hành trình đỏ ở nhánh lab vì kiểm độ tương phản…» now names FOUR journeys while its label still says «Ba»; {J['server_files']} journey files need a live server (CI only); the lab database carried journey data (not empty as in CI); the lock was held {HOLD_MIN} minutes for the two arms; «từ chối phải có ghi chú» (a rejection needs a note) stays the owner's open question; one model, several sessions wrote the tools and the records; no real user was asked; the carried «Chỉ báo, chưa sửa» list is unchanged (this run's full read found no new counted fault).

Agents (usage from the application's records by `tmp/r128m_usage_evidence.py` → `evidence/AD-59/agents-usage-128.txt`; «tokens» counts the cached input tokens too): the ledger reader {n(U['READER_TOKENS'])} tokens / {U['READER_REQUESTS']} model requests / {U['READER_TOOL_USES']} tool uses; the facts agent {n(U['FACTS_TOKENS'])} tokens / {U['FACTS_REQUESTS']} model requests / {U['FACTS_TOOL_USES']} tool uses; the records agent {n(U['RECORDS_TOKENS'])} tokens / {REC_REQ} model requests / {REC_TOOLS} tool uses in {REC_SESSIONS} session{'s' if REC_SESSIONS > 1 else ''} (the application's folder keeps only the last session: the usage tool sums the completion events of the app log); subagents together {n(U['SUBAGENT_TOKENS'])} tokens / {U['SUBAGENT_REQUESTS']} model requests / {U['SUBAGENT_TOOL_USES']} tool uses; the main session {n(U['MAIN_TOKENS'])} tokens over {TURNS} turns (the counter restarts at every turn; the turns are counted from the first turn.started after the release of run 127 at {TURN_STARTED}) / {U['MAIN_REQUESTS']} model requests / {U['MAIN_TOOL_CALLS']} tool calls as of {MAIN_AS_OF}; model calls of the product before/after {F['calls']['before']}/{F['calls']['after']}.

**Why:** the next arrival must not redo run 128 and must start from its real state.

**How to apply:** run 129 = the WRITING run of the closing of AD-59 — lock with the code `AD-59`; the code tree is unchanged since `{F['floor_tree']}`, so the two arms are NOT re-run (their numbers are those of run 128: row «Bộ đầy đủ có PostgreSQL», row «Kiểm thử», part D); check field 10 by command; item commit of the three documents under the lock (`docs/BILLING-OPERATIONS.md` «đang làm, chưa đóng», the SAA-05 lines of the two status documents), document check before and after; sheet to archive part E with «Kết quả» and «Thách thức dành cho người phản biện»; the DONE row swap of «; còn đóng L3 | IN_PROGRESS |»; sections 9, 11, 12; decision + measurement + journal rows; a lesson only if real (models `$W/tmp/r114.py`, `r91.py`, `r104.py`; the documents-only closing `r126.py` and the page-run closing `r127.py` show the current row shapes). The writing run takes up the NEW red journey {NAMES(J_NEW)} in the carried list «Chỉ báo, chưa sửa» and in the row whose label says «Ba hành trình đỏ» but names four (it is of another module: not a reason to re-open AD-59's billing work, a reason to state the limit exactly). Review 8 no. 16 and rà 32 no. 4 both at the head of run 131. Tools of run 128 in `$W/tmp`: arms `r128_pg.sh`, `r128_labjourneys.sh`; closing `r128.py` (the model of «a measurement run of a closing»: both arms, floor kept, field 10 ending «Chưa làm: đóng L3 (lượt …)»); `r128_a.sh` → `r128_c.sh`; collect lists `r128m_collect.sh`; progress `r128m_progress.py`; lock `r128m_lock.sh` (marker of the tools read); the regex check on real logs `r128m_realshape.py`; the throwaway pytest files `r128m-skipfmt/` (the two summary forms). Related: [[amc-run-127-closed]], [[amc-project-location-and-env-caveats]], [[feedback/amc-closing-with-two-long-suites]], [[feedback/amc-run-preparation-pitfalls]], [[feedback/amc-rehearse-before-lock]].
"""
target = M / f"{NAME}.md"
target.write_text(BODY, encoding="utf-8", newline="\n")
print("written", target.name, len(BODY), "chars")

raw = IDX.read_bytes().decode("utf-8")
eol = "\r\n" if "\r\n" in raw else "\n"
lines = raw.replace("\r\n", "\n").split("\n")
NEW128 = (f"- [AMC run 128 closed]({NAME}.md) — run 128 (AD-59n) CLOSED {DAY} {RELEASED} (lock {HOLD} s = {HOLD_MIN} min): the MEASUREMENT run of the closing of "
          f"AD-59 — full PostgreSQL suite on the rebuilt lab {PG['collected']} collected, {PG['passed']} passed, {PG['failed']} failed ({len(KNOWN)} known of AD-44, {len(NEW)} new), "
          f"{PG['skipped']} skipped, {PG['subtests']} subtests; {J['files']} journey files on the lab branch {J['passed']} passed, {J['failed']} failed, {J['skipped']} skipped; "
          f"records `{RECORDS}` only, no code change, no fingerprint append, no model call; floor {FLOOR} kept; counters {COUNTERS}; next run 129 = the WRITING run of the "
          f"closing; detail in the file")
LOC = ("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — work only on local `main` in "
       "`Documents\\Codex\\2026-11-23\\o\\outputs\\AMC-STRATEGY-PROVENANCE-01\\main` (`AMC-MAIN-INTEGRATION` is read-only; no push until "
       "the user asks); a 15-minute automation sends each run as the next prompt; READ the note's «Current state after run» bullet "
       "FIRST, then `docs/AMC-AUTO-DEV-LEDGER.md`; user writes Vietnamese; state after run 128 is in the file")
if not any(l.startswith("- [AMC run 128 closed](") for l in lines):
    at = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 127 closed](")]
    assert len(at) == 1, at
    lines.insert(at[0], NEW128)
iloc = [i for i, l in enumerate(lines) if l.startswith("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) —")]
assert len(iloc) == 1, iloc
lines[iloc[0]] = LOC
IDX.write_bytes(eol.join(lines).encode("utf-8"))
print("MEMORY.md:", len(lines), "lines,", IDX.stat().st_size, "bytes")

# (2) the topic file of the project location: the OPEN-RUN bullet of run 128 becomes the state bullet; the bullet of run 127 is demoted
loc = M / "amc-project-location-and-env-caveats.md"
t = loc.read_bytes().decode("utf-8")
leol = "\r\n" if "\r\n" in t else "\n"
tl = t.replace("\r\n", "\n").split("\n")
STATE = (f"- Current state after run 128 ({DAY} {RELEASED}): HEAD `{RECORDS}`, tree clean; run 128 (AD-59n, the MEASUREMENT run of the closing of AD-59) is closed — one commit, "
         f"records `{RECORDS}` (ledger {LED[0]} lines rewritten, archive +{ARC[0]}), directly on the records of run 127 `{F['prev']}`; no code change, no document change outside the "
         f"ledger and the archive, no item commit, no fingerprint append (APPROVED at `{FP['fp']}` no. {FP['count']}), no model call; the full PostgreSQL suite on the rebuilt lab: "
         f"{PG['collected']} collected, {PG['passed']} passed, {PG['failed']} failed ({len(KNOWN)} known of AD-44, {len(NEW)} new), {PG['skipped']} skipped, {PG['subtests']} subtests, {PG['wall']} s by the clock; "
         f"{J['files']} journey files on the lab branch: {J['passed']} passed, {J['failed']} failed, {J['skipped']} skipped ({J['seconds']} s); the journeys' reds: {J_LIMIT}, the new one red 3 of 3 alone on the current tree (its introducing change is not identified); lock held {HOLD} s; counters "
         f"{COUNTERS}/{I['total']}/{I['done']}; review 8 #16 and rà 32 #4 both at the head of run 131; floor {FLOOR} on `{F['floor_tree']}` (the default suite NOT re-run: the code tree "
         f"equals the floor tree); lab billing line at level {F['lab']['billing_versions']}, `amc-auto-model` {MODELTXT}; AD-59 IN_PROGRESS: run 129 = the WRITING run of the closing "
         f"(lock with `AD-59`; the two arms are NOT re-run on the unchanged code tree; check field 10 by command; item commit of the three documents; sheet to archive part E with "
         f"«Thách thức dành cho người phản biện» and the L level reached; section 7 → DONE; sections 9, 11, 12); «từ chối phải có ghi chú» stays the owner's question; the state, hazards, "
         f"closing models and per-run history are in the note (the run-127 to run-122 bullets are kept below as superseded); details of run 128 in [[{NAME}]].")
open_i = [i for i, l in enumerate(tl) if l.startswith("- OPEN RUN 128 (label AD-59n,")]
cur_i = [i for i, l in enumerate(tl) if l.startswith("- Current state after run 128")]
if cur_i:
    print("project location: the state bullet of run 128 already stands")
else:
    assert len(open_i) == 1, ("the OPEN-RUN bullet of run 128 is not there once", open_i)
    old127 = [i for i, l in enumerate(tl) if l.startswith("- Current state after run 127")]
    assert len(old127) == 1, old127
    tl[old127[0]] = tl[old127[0]].replace("- Current state after run 127", "- Superseded state bullet after run 127", 1)
    tl[open_i[0]] = STATE
    loc.write_bytes(leol.join(tl).encode("utf-8"))
    print("project location: OPEN-RUN bullet replaced by the state bullet of run 128 at line", open_i[0] + 1)

# (3) the clauses of run 128 in the feedback topic files
CLAUSES = {
    "feedback/amc-closing-with-two-long-suites.md": [
        f"Run 128 (18/12/2026), the measurement of the closing of AD-59: everything was ready BEFORE the lock — the two arm scripts (arm 2 chained to the exit file of arm 1), the "
        f"collect lists that name a skip or a failure by its position, the closing chain rehearsed in three variants — and the lock was held {HOLD} s ({HOLD_MIN} min {HOLD_SEC} s) by the two "
        f"arms alone (arm 1 {PG['wall']} s, arm 2 about {J['seconds']} s): above the sixty-minute guideline, carried by the precedent of run 113, with an abort rule written down before "
        f"the lock (arm 1 stopped at 95 minutes: touch the abort file FIRST so arm 2 never starts, then kill the PID file; release before 110). The arm scripts write a PID file, an exit "
        f"file and a `.times` file; a read-only progress tool (`tmp/r128m_progress.py`) prints the lock age and the progress of both arms between two waits. My reading (main session): a "
        f"two-arm measurement is the only case where holding the lock past sixty minutes is justified by test time alone — the rule is still to stop at sixty minutes in a consistent "
        f"state when WORK remains, and here nothing but waiting remained."],
    "feedback/amc-run-preparation-pitfalls.md": [
        f"Run 128: (d) pytest's `-rs` REPLACES the default report chars `fE`, so the short summary names no FAILED test — run 113's journeys log holds none; use `-rfs`. "
        f"`--no-fold-skipped` (pytest 9.2.0) prints one «SKIPPED <test id> - Skipped: <reason>» line per skipped test; the folded form «SKIPPED [n] file:line: reason» has n = a COUNT "
        f"and file:line = the place the skip was RAISED (a fixture line for two of the six known skips), so it cannot be paired to a test by position; (e) before the lock apply the "
        f"parser's regexes to REAL logs of earlier runs (`tmp/r128m_realshape.py`) — a placeholder built from the parser's own assumption proves nothing: the records agent's "
        f"placeholders invented FAILED lines and index-like skip brackets, and its GREEN journeys placeholder left every red path unexercised; (f) Git Bash's sha256sum marks binary "
        f"hashes «*name» — a marker reader must strip the star (the first lock attempt of run 128 stopped on it, before run-begin); (g) an `exit` inside a "
        f"brace group `{{ … }} > log` ends the WHOLE script (a brace group is not a subshell): under the lock of run 128 the arm-2 script stopped right after "
        f"«journeys end», before moving the journeys' evidence folder out of the repo root — moved by hand, the script fixed afterwards. Write such a block as a "
        f"subshell `( … )` or without `exit`, and rehearse the ARM scripts' control flow with a stubbed command (the records rehearsal never runs the arms; "
        f"`bash -n` cannot see it);"],
    "derive-counters-and-silent-checks.md": [
        "Run 128: (j) clock times are numbers too — progress lines of the state note were first written with ESTIMATED times («03:55 / 03:56») while `date` and the files' mtimes said "
        "03:53; read `date` (or `ls --time-style`) before writing any time, and say «file time» when the time comes from a file."],
    "feedback/amc-rehearse-before-lock.md": [
        f"Run 128 (18/12/2026), a measurement run with a lock of {HOLD_MIN} minutes: the records agent's tools were read IN FULL by the main session WHILE the agent was still rehearsing, "
        f"and each finding was messaged into its loop (three messages: the skip bracket, the folded skip form, the red journeys paths) — the agent answered each with more rehearsals, and "
        f"the main session then fixed what the agent's rehearsals could not see (the missing FAILED lines, texts of the preview) and ran the whole chain itself in three variants. "
        f"A rehearsal proves that a script RUNS on the logs it was given; only reading each line against the real log shape proves that it will run under the lock."],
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
