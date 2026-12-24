"""Run 125 (main session), after the release: the memory of the session. Every number comes from evidence/AD-59/closing-facts-125.json,
from the evidence files or from Git of the real repository (never typed here). Steps (each idempotent):
(1) writes amc-run-125-closed.md; (2) MEMORY.md: the index line of run 125 closed is added after the run-124 line, and the index line of
the project-location memory is rewritten short; (3) the topic file of the project location gets the «Current state after run 125» bullet
(the bullet of run 124 demoted); (4) feedback topic files gain the clauses of run 125 when not there yet.
Usage: r125m_memory_patch.py <memory dir> <W> <repo>"""
import json
import subprocess
import sys
from pathlib import Path

M, W, R = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
IDX = M / "MEMORY.md"
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-125.json").read_text(encoding="utf-8"))
assert F["run"] == 125 and F["label"] == "AD-59k" and F["mode"] == "finished", (F["run"], F["label"], F["mode"])


def git(*args):
    return subprocess.run(["git", "-C", str(R), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


RECORDS = git("rev-parse", "--short", "HEAD")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 125 records:"), "HEAD must be the records commit of run 125"
assert git("status", "--porcelain") == ""
assert git("rev-parse", "--short", "HEAD~1") == F["head"] and git("rev-parse", "--short", "HEAD~2") == F["sheet_commit"]
import re
release_log = (W / "logs" / "AD-59k-release.log").read_text(encoding="utf-8")
lock_copy = (W / "logs" / "AD-59k-lock.txt").read_text(encoding="utf-8")
RELEASED = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d) bằng run-end với token của chính lượt này", release_log).group(1)
assert "run lock released" in release_log and "token=<masked" in lock_copy
_started = re.search(r"^started=(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)$", lock_copy, re.M).group(1)
labels = {"LOCK_STARTED": _started, "RELEASE": RELEASED}
C = F["counters_after"]
D = F["default"]
FP, MU, T = F["fingerprint"], F["mutations"], F["tests"]
from datetime import datetime as _dt
from datetime import timedelta as _td
from datetime import timezone as _tz
_b = _dt.fromisoformat(labels["LOCK_STARTED"])
HOLD = int((_dt.combine(_b.date(), _dt.strptime(RELEASED, "%H:%M:%S").time()) - _b).total_seconds())
assert 0 < HOLD < 7200, HOLD
assert labels["LOCK_STARTED"].startswith(F["lock_day"] + "T")
DAY = F["lock_day"][8:] + "/" + F["lock_day"][5:7] + "/" + F["lock_day"][:4]
COUNTERS = "/".join(str(n) for n in C)
FLOOR = f"{D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}"
DEAD = F["dead_agents_of_124"]
AGENT = json.loads((W / "tmp" / "r125-records-agent-meta.json").read_text(encoding="utf-8"))
assert AGENT["status"] == "completed", AGENT["status"]
# the usage of every agent of the run: summed per request from the application's records (tmp/r125m_usage_evidence.py)
U = dict(line.split("=", 1) for line in (W / "evidence" / "AD-59" / "agents-usage-125.txt").read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
assert int(U["READER_TOKENS"]) == F["reader"]["tokens"] and int(U["READER_TOOL_USES"]) == F["reader"]["tools"], "usage file vs facts (reader)"
assert int(U["RECORDS_RESUMED_TOKENS"]) == AGENT["totalTokens"] and int(U["RECORDS_RESUMED_TOOL_USES"]) == AGENT["totalToolUseCount"], "usage file vs metadata"
assert int(U["SUBAGENT_TOKENS"]) == int(U["READER_TOKENS"]) + int(U["RECORDS_FIRST_TOKENS"]) + int(U["RECORDS_RESUMED_TOKENS"])
LOCAL = _tz(_td(hours=7))
MAIN_AS_OF = _dt.fromisoformat(U["MAIN_AS_OF_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
TURN_STARTED = _dt.fromisoformat(U["TURN_STARTED_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
FIRST_STOPPED_DT = _dt.fromisoformat(U["RECORDS_FIRST_LAST_UTC"].replace("Z", "+00:00")).astimezone(LOCAL)
FIRST_STOPPED = FIRST_STOPPED_DT.strftime("%H:%M")
STOP_TIME = FIRST_STOPPED_DT.replace(hour=23, minute=10, second=0, microsecond=0)
BEFORE_STOP = int((STOP_TIME - FIRST_STOPPED_DT).total_seconds() // 60)
assert 30 <= BEFORE_STOP <= 40, BEFORE_STOP

NAME = "amc-run-125-closed"
BODY = f"""---
name: {NAME}
description: AMC run 125 (AD-59k) CLOSED {DAY} {RELEASED} — the tests and the `except` mutations of part three of AD-59 measured on
  the lab ({MU['killed']} of {MU['total']} killed, {MU['controls_green']} of {MU['controls_total']} controls green) after the guard of
  write_run that stood three times was de-duplicated first (fingerprint no. {FP['count']}, no migrate); the fixed acceptance journey of part
  three; commits, numbers, the counted repairs of the ledger read, what run 126 does
metadata:
  type: project
---

Run 125 (label `AD-59k`, item `AD-59`, still IN_PROGRESS) closed on {DAY}: lock {labels['LOCK_STARTED'][11:16]} → released {RELEASED} ({HOLD} s). Commits on local `main`: sheet `{F['sheet_commit']}` (fields 8 and 11 before the code), item `{F['head']}` (app/billing_payments.py −{F['code']['app_removed']} lines, tests/test_billing_payments.py +{F['code']['tests_added']}/−1, the lock record; fingerprint `{FP['fp']}` no. {FP['count']}, no migrate), records `{RECORDS}`. HEAD `{RECORDS}`, tree clean, backup = HEAD.

What it did: (1) found by command that `write_run` in `app/billing_payments.py` carried the same guard `if attempt.state != "scheduled": … continue` THREE times in a row since c054c7b (run 122); on a clone of the unfixed tree the mutation of the first copy SURVIVED (masked by the copies) and the plain spec was BROKEN («occurs 3 times») → the two copies removed first (decision row in archive part B), a new fingerprint recorded, no migrate; (2) four new tests + two assertions + one word made precise in `tests/test_billing_payments.py` (the refusal of a refund on a failed payment looked for «thành công», a word the other refusal carries too — mutation 25 survived the first clone rehearsal); (3) `q125_mutate.py`: {MU['total']} mutations of the six writing routes, `conflict_of` and the SQLite arm measured on the lab in memory: {MU['killed']} killed, {MU['controls_green']} controls stayed green, tree unchanged; (4) the fixed acceptance journey of part three: one decision row in archive part B + one sentence in field 10.

Numbers (from logs): targeted SQLite {T['sqlite'][0]} passed / {T['sqlite'][1]} skipped ({T['sqlite_seconds']} s), lab {T['lab'][0]} passed ({T['lab_seconds']} s); ruff clean; default suite on `{F['head']}`: {D['collected']} collected, {D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests ({D['seconds']} s) → floor {FLOOR} (+{D['delta_collected']} / +{D['delta_passed']} / +{D['delta_skipped']} / 0: six new collected ids); counters `{COUNTERS} / {F['items']['total']} / {F['items']['done']}`; fingerprint `{FP['fp']}` no. {FP['count']}.

Counted repairs of the full ledger read (reader: {F['reader']['lines']} lines, {F['reader']['chars']} chars): the two failed agents of run 124 stopped at {DEAD['correct']} local (application record {DEAD['utc']}), not 19:11 as the ledger and the journal row of run 124 said — erratum row in archive part A, the new «Lượt trước» carries {DEAD['correct']}; the checkpoint said the run-113 journal row is in archive part F — it is in part A; the demoted floor head of `2fb45c4` names eight files now (the lock record was missing); the «Chưa làm» lists of runs 123 and 124 named part two's journey as not done — it was fixed in run 121; evidence/AD-59 had no labels-124.txt (added post-release by `tmp/r125m_labels124.py`).

Agents (usage summed per request from the application's records by `tmp/r125m_usage_evidence.py` → `evidence/AD-59/agents-usage-125.txt`; «tokens» counts the cached input tokens too): the reader {U['READER_TOKENS']} tokens / {U['READER_REQUESTS']} model requests / {U['READER_TOOL_USES']} tool uses; the records agent {U['RECORDS_FIRST_TOKENS']} tokens / {U['RECORDS_FIRST_REQUESTS']} requests / {U['RECORDS_FIRST_TOOL_USES']} tool uses in its FIRST session (it stopped on a wrong clock reading; the application's agent folder keeps the RESUMED session only — the first session stands in the completion event of the application log) and {U['RECORDS_RESUMED_TOKENS']} tokens / {U['RECORDS_RESUMED_REQUESTS']} requests / {U['RECORDS_RESUMED_TOOL_USES']} tool uses in the resumed session (a separate sum, not cumulative); subagents together {U['SUBAGENT_TOKENS']} tokens / {U['SUBAGENT_TOOL_USES']} tool uses; the main session itself {U['MAIN_TOKENS']} tokens / {U['MAIN_REQUESTS']} model requests / {U['MAIN_TOOL_CALLS']} tool calls / {U['MAIN_COMPACTIONS']} automatic context compactions as of {MAIN_AS_OF} (the prompt's turn started {TURN_STARTED} per the application log); model calls of the product before/after {F['calls']['before']}/{F['calls']['after']}.

**Why:** the next arrival must not redo run 125 and must start from its real state.

**How to apply:** run 126 = `docs/BILLING-OPERATIONS.md` (read fields 6 and 13 of the AD-59 sheet for the wording; a documentation run: rehearse patch, checks and the closing dry run before the lock), then a page run that shows the note of a decision (`app/static/billing-desk.js`, `tests/browser_billing.py`, model `tmp/r120.py`); «a rejection needs a note» stays the owner's question. Review 8 no. 16 and rà 32 no. 4 both at the head of run 131. The full PostgreSQL suite is still not re-run on the rebuilt lab (a measurement run after part three). Tools of run 125 in `$W/tmp`: closing `r125.py` (patched after the main session's review; the patched file is the model of «tests and mutations with a sheet commit and a new fingerprint»), `r125_a.sh` → `tmp/r125_sheet.sh` → `r125_fp.sh` → `r125_commit.sh` → `r125_mutate.sh` → `tmp/r125_default.sh` → `r125_c.sh`; mutation driver `q125_mutate.py` (`--check`, `--only`, `--control`, `--label`, `--masked`); post driver `tmp/r125m_post.py` (seeds read from the spot check; `after-scan`); rehearsal `r125_rehearse_setup.py` + `r125rec_rehrun.sh`. Related: [[amc-run-124-closed]], [[amc-project-location-and-env-caveats]], [[mutation-specs-compile-and-keep-logs]], [[feedback/amc-read-the-preview-not-only-the-lint]].
"""
target = M / f"{NAME}.md"
target.write_text(BODY, encoding="utf-8", newline="\n")
print("written", target.name, len(BODY), "chars")

raw = IDX.read_bytes().decode("utf-8")
eol = "\r\n" if "\r\n" in raw else "\n"
lines = raw.replace("\r\n", "\n").split("\n")
NEW125 = (f"- [AMC run 125 closed]({NAME}.md) — run 125 (AD-59k) CLOSED {DAY} {RELEASED} (lock {HOLD} s): tests + `except` mutations of part "
          f"three ({MU['killed']}/{MU['total']} killed, {MU['controls_green']}/{MU['controls_total']} controls) after de-duplicating the guard of "
          f"write_run that stood three times (fingerprint `{FP['fp']}` no. {FP['count']}, no migrate); commits `{F['sheet_commit']}` / "
          f"`{F['head']}` / `{RECORDS}`; counters {COUNTERS}; floor {FLOOR}; next run 126 = `docs/BILLING-OPERATIONS.md`; detail in the file")
LOC = ("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — work only on local `main` in "
       "`Documents\\Codex\\2026-11-23\\o\\outputs\\AMC-STRATEGY-PROVENANCE-01\\main` (`AMC-MAIN-INTEGRATION` is read-only; no push until "
       "the user asks); a 15-minute automation sends each run as the next prompt; READ the note's «Current state after run» bullet "
       "FIRST, then `docs/AMC-AUTO-DEV-LEDGER.md`; user writes Vietnamese; state after run 125 is in the file")
i124 = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 125 closed](")]
if not i124:
    at = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 124 closed](")]
    assert len(at) == 1, at
    lines.insert(at[0], NEW125)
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
STATE = (f"- Current state after run 125 ({DAY} {RELEASED}): HEAD `{RECORDS}`, tree clean; run 125 (AD-59k) is closed — commits "
         f"`{F['sheet_commit']}` (sheet: fields 8 and 11 before the tests), `{F['head']}` (the two copies of the guard of `write_run` removed, "
         f"four tests and two assertions of part three, fingerprint `{FP['fp']}` no. {FP['count']}, no migrate), `{RECORDS}` (records); counters "
         f"{COUNTERS}/{F['items']['total']}/{F['items']['done']}; review 8 #16 and rà 32 #4 both at the head of run 131; floor {FLOOR} on "
         f"`{F['head']}`; fingerprint `{FP['fp']}` no. {FP['count']}; lab at billing [1, 2, 3, 4, 5], `amc-auto-model` absent, full PostgreSQL "
         f"suite NOT re-run on the rebuilt lab; AD-59 IN_PROGRESS: run 126 = `docs/BILLING-OPERATIONS.md` (a documentation run; read fields 6 and "
         f"13 of the sheet), then a page run that shows the note of a decision; the state, hazards, closing models and per-run history are in the "
         f"note (the run-124, run-123 and run-122 bullets are kept below as superseded); details of run 125 in [[{NAME}]].")
if any(l.startswith("- Current state after run 125") for l in tl):
    print("project location: the state bullet of run 125 already stands")
else:
    old = [i for i, l in enumerate(tl) if l.startswith("- Current state after run 124")]
    assert len(old) == 1, old
    tl[old[0]] = tl[old[0]].replace("- Current state after run 124", "- Superseded state bullet after run 124", 1)
    tl.insert(old[0], STATE)
    loc.write_bytes(leol.join(tl).encode("utf-8"))
    print("project location: state bullet of run 125 inserted at line", old[0] + 1)

# (3) the feedback topic files gain the clauses of run 125
CLAUSES = {
    "mutation-specs-compile-and-keep-logs.md": [
        f"Run {F['run']} (2026-12-17): before measuring the `except` mutations of a function, COUNT its repeated blocks by command — `write_run` of app/billing_payments.py carried the same guard three times in a row since run 122 (behaviour unchanged, no test and no lint saw it), and on the unfixed tree the removal of the first copy SURVIVED because the two other copies hid it (the plain spec was BROKEN: «occurs 3 times»). Remove the copies first (a decision row), then measure. And two refusals that share a word («thành công» in «Chỉ hoàn tiền cho lần thanh toán thành công» and «Số hoàn tiền không vượt số đã ghi là thành công …») make a test that looks for that word blind: the first clone rehearsal of run {F['run']} left mutation 25 alive; a test must look for the words of ONE refusal alone. Model of a mutation driver with a masked demonstration: `$W/tmp/q125_mutate.py` (`--check` for every anchor, `--masked`), rehearsal `tmp/r125m_mut.sh <clone> <label> …` (about 4 minutes for 39 runs on the lab)."],
    "feedback/amc-read-the-preview-not-only-the-lint.md": [
        f"Run {F['run']} (2026-12-17): read a records agent's closing script IN FULL before its first rehearsal, not only its preview — three faults were found by reading r125.py line by line: the fingerprint table row was inserted at the index of the JOURNAL table (a five-cell row at the top of a six-cell table), an anchor for the demoted floor entry did not occur in the real row (typed from the brief instead of printed from the file), and clone numbers plus a wrong label («trên cây chưa sửa» for logs of the fixed tree) stood typed in a journal row. An agent can stop on a wrong clock reading (its report said «23:10» while the application log shows the last request of that session at {FIRST_STOPPED} local, {BEFORE_STOP} minutes before its stop time): resume it with the time read from `date`, and take every time in a report from a command."],
    "derive-counters-and-silent-checks.md": [
        f"Run {F['run']}: (a) an EXPECTED number in a brief must come from the rehearsal, not from a head count — the brief said five new collected ids and the floor 1318/520; the clone rehearsal measured six (three pass on SQLite, three skip there) and 1319/521, and the agent had built the wrong numbers into its placeholder. (b) a time typed from a summary was off by one hour: run 124's records said its two agents stopped at 19:11; the application record (completedAt 11:11Z on a machine at +07:00) says 18:11 — read agent times from metadata.json and convert by code; the repair needed an erratum row in the archive. (c) inline `python -c \"…\"` in Git Bash runs backticks as command substitution (the texts lost `except` and `write_run`): measure texts with a script file (`tmp/r125m_measure.py`).",
        f"Run {F['run']}: (d) the usage of a subagent is read from the application's records, never from a notification or a summary — `tmp/r125m_usage_evidence.py` (wrapper `tmp/r125m_usage.sh <W>`) sums the per-request usage of the model-io rollout files of the agents and asserts the sums against the `subagent.background.completed` events of the application log and the agent folder's metadata; after a resume the agent folder holds the RESUMED session only (run {F['run']}: the first session's {U['RECORDS_FIRST_TOKENS']} tokens / {U['RECORDS_FIRST_TOOL_USES']} tool uses stood nowhere but in the application log), and the main session's own turn is the cumulative `totalTokens` of its `model.request.completed` events since `turn.started` (the arrival time of a prompt is that event — run {F['run']} arrived {TURN_STARTED}, not at the time of its first command).",
        f"Run {F['run']}: (e) a here-document of about 8 KB handed to the Bash tool was cut in the middle without an error (bash only warned «here-document delimited by end-of-file»; the file held half a script and the commands after the heredoc never ran): write a long script with the Write tool, compile-check it, then run it."],
    "feedback/amc-run-preparation-pitfalls.md": [
        f"Run {F['run']}: a tool's docstring is not proof of its output — r124_evidence.py promised labels-124.txt and nothing wrote it (the full ledger reader of run {F['run']} found the file missing in evidence/AD-59; added by `tmp/r125m_labels124.py`); after each run list the evidence folder by name against the files the run promises. The application's raw metadata.json of a subagent carries ids and the prompt: keep only reduced copies (`tmp/r125m_agentmeta.py`: status, createdAt, completedAt, totalDurationMs, totalTokens, totalToolUseCount)."],
    "feedback/amc-schedule-arrivals-stall-a-running-turn.md": [
        f"Run {F['run']} (17/12/2026), the approach that held: both subagents finished BEFORE `run-begin` (the ledger reader and the records agent, including one resume of the records agent after it stopped on a wrong clock reading), and the lock phase ran only in the main session's own shell scripts — lock {labels['LOCK_STARTED'][11:16]} → released {RELEASED} ({HOLD} s), the default suite in the background behind an until-loop of short sleeps; no stall. Keep that order: agents pre-lock, the main session alone under the lock."],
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
