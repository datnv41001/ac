"""Run 126 (main session), after the release: the memory of the session. Every number comes from evidence/AD-59/closing-facts-126.json,
from the evidence files or from Git of the real repository (never typed here). Steps (each idempotent):
(1) writes amc-run-126-closed.md; (2) MEMORY.md: the index line of run 126 closed is added before the run-125 line, and the index line of
the project-location memory is rewritten short; (3) the topic file of the project location gets the «Current state after run 126» bullet
(the bullet of run 125 demoted); (4) feedback topic files gain the clauses of run 126 when not there yet.
Usage: r126m_memory_patch.py <memory dir> <W> <repo>     (rehearse on a COPY of the memory dir first, then run it on the real one)"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

M, W, R = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
IDX = M / "MEMORY.md"
E = W / "evidence" / "AD-59"
F = json.loads((E / "closing-facts-126.json").read_text(encoding="utf-8"))
assert F["run"] == 126 and F["label"] == "AD-59l" and F["item"] == "AD-59", (F["run"], F["label"], F["item"])
assert F["doccheck"]["names_ok"] == F["doccheck"]["names_total"] and F["doccheck"]["statements_failed"] == 0, F["doccheck"]
assert F["fingerprint"]["no_append"] is True and F["calls"]["before"] == F["calls"]["after"] == 0, (F["fingerprint"], F["calls"])


def git(*args):
    return subprocess.run(["git", "-C", str(R), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


RECORDS = git("rev-parse", "--short", "HEAD")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 126 records:"), "HEAD must be the records commit of run 126"
assert git("status", "--porcelain") == ""
assert git("rev-parse", "--short", "HEAD~1") == F["head"] and git("rev-parse", "--short", "HEAD~2") == F["prev"]
ITEM = F["head"]
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", RECORDS).split("\n") if line.strip()]
ARC_ADD = [int(a) for a, d, n in NUMSTAT if n.endswith("ARCHIVE.md")]
LED_CH = [(int(a), int(d)) for a, d, n in NUMSTAT if n.endswith("LEDGER.md")]
assert ARC_ADD == [1] and LED_CH == [(17, 17)] and len(NUMSTAT) == 2, (ARC_ADD, LED_CH)
HANDBOOK = git("show", f"{ITEM}:docs/BILLING-OPERATIONS.md")
HB_LINES = HANDBOOK.rstrip("\n").count("\n") + 1
HB_HEADINGS = [line[3:] for line in HANDBOOK.split("\n") if line.startswith("## ")]
assert len(HB_HEADINGS) == 5, HB_HEADINGS
release_log = (W / "logs" / "AD-59l-release.log").read_text(encoding="utf-8")
RELEASED = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d) bằng run-end với token của chính lượt này", release_log).group(1)
assert "run lock released" in release_log and "run lock: none" in release_log
labels = dict(line.split("=", 1) for line in (E / "labels-126.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
assert labels["RUN"] == "126" and labels["LABEL"] == "AD-59l" and labels["ITEM_COMMIT"] == ITEM and labels["RELEASE"] == RELEASED, labels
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
FL = F["floor"]
FP, D = F["fingerprint"], F["doccheck"]
COUNTERS = "/".join(str(n) for n in C)
FLOOR = "/".join(str(n) for n in FL)
# the usage of every agent of the run: summed per request from the application's records (tmp/r126m_usage_evidence.py)
U = dict(line.split("=", 1) for line in (E / "agents-usage-126.txt").read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
RD = F["reader"]
assert int(U["READER_TOKENS"]) == RD["tokens"] and int(U["READER_TOOL_USES"]) == RD["tools"] and int(U["READER_REQUESTS"]) == RD["requests"], "usage file vs facts (reader)"
assert int(U["SUBAGENT_TOKENS"]) == int(U["READER_TOKENS"]) + int(U["FACTS_TOKENS"]) + int(U["RECORDS_TOKENS"]), "usage file: the roles do not add up"
assert int(U["MAIN_TOKENS"]) == sum(int(v) for k, v in U.items() if re.fullmatch(r"MAIN_TURN_\d+_TOKENS", k)), "usage file: the turns do not add up"


def local(utc):
    return datetime.fromisoformat(utc.replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")


MAIN_AS_OF = local(U["MAIN_AS_OF_UTC"])
TURN_STARTED = local(U["TURN_STARTED_UTC"])
TURNS = int(U["MAIN_TURNS"])

NAME = "amc-run-126-closed"
BODY = f"""---
name: {NAME}
description: AMC run 126 (AD-59l) CLOSED {DAY} {RELEASED} — a documentation run: docs/BILLING-OPERATIONS.md (five sections of
  docs/PR16-ONBOARDING.md) and the SAA-05 lines of the two status documents at their true level; document check by command ({D['names_ok']} of
  {D['names_total']} names, {D['statements_ok']} statements); no code change, floor unchanged; commits, the counted repair of the ledger
  read, what run 127 does
metadata:
  type: project
---

Run 126 (label `AD-59l`, item `AD-59`, still IN_PROGRESS) closed on {DAY}: lock {STARTED[11:]} → released {RELEASED} ({HOLD} s), after about an hour of preparation WITHOUT the lock. Commits on local `main`: item `{ITEM}` (docs/BILLING-OPERATIONS.md new, {HB_LINES} lines; the SAA-05 lines of docs/IMPLEMENTATION_STATUS.md and docs/PR9-TRACEABILITY.md), records `{RECORDS}` (ledger {LED_CH[0][0]} lines rewritten, archive +{ARC_ADD[0]} journal row; no decision row, no lesson). HEAD `{RECORDS}`, tree clean, backup = HEAD. No sheet commit: a documentation run grows fields 5, 10, 13, 14 and 15 of the sheet inside the records commit.

What it did: (1) the operations handbook of billing from fields 6 and 13 of the AD-59 sheet, in the order of `docs/PR16-ONBOARDING.md` ({'; '.join(HB_HEADINGS)}); (2) the status documents' SAA-05 lines at their true level (AD-59 in progress, not closed at L3 in the lab); (3) a document check BY COMMAND (`tmp/r126m_doccheck.py`): every backticked name, link target, route and test id of the three files exists in the repository ({D['names_ok']} of {D['names_total']}) and {D['statements_ok']} statements re-measured, identical on the working tree and on the committed tree; (4) no code change, no fingerprint (`docs/` is outside its scope; `{FP['fp']}` no. {FP['count']} stays newest), no migrate, no model call, no test run: floor stays {FLOOR} on `{F['floor_tree']}`. Counters `{COUNTERS} / {F['items']['total']} / {F['items']['done']}`.

Counted repair of the full ledger read (reader: {RD['lines']} ledger lines, {f"{RD['chars']:,}".replace(",", " ")} chars): the head of «Sàn test» named two files of the three-file commit `{F['floor_tree']}` → now names `migrations/registry-runtime.lock.json` too (asserted with `git show --name-only` before the swap). Carried with counts re-read by command: the «Chỉ báo, chưa sửa» block (AD-59 decision rows by name {F['decisions']['before']} = {F['decisions']['prev']} + the two of run 125; the row keeps {F['decisions']['row_carried']}); one new wording item: the run-113 full PostgreSQL measurement carries three end labels (15:02 ledger, 15:10 part D, 15:15 journal row).

Limits the handbook states: the page does not show the note of a refund decision (`decision_note` is absent from `app/static/billing-desk.js`); the full PostgreSQL suite is not re-run on the rebuilt lab; no restore rehearsal for billing; `editor` reads via the API but has no page section and no write; no webhook link into billing; dunning is manual/display only; one model, one session wrote code, tests and documents.

Agents (usage from the application's records by `tmp/r126m_usage_evidence.py` → `evidence/AD-59/agents-usage-126.txt`; «tokens» counts the cached input tokens too): the ledger reader {U['READER_TOKENS']} tokens / {U['READER_REQUESTS']} model requests / {U['READER_TOOL_USES']} tool uses; the facts agent {U['FACTS_TOKENS']} tokens / {U['FACTS_TOOL_USES']} tool uses (its per-request file was rotated away: the application keeps only three model-io files); the records agent {U['RECORDS_TOKENS']} tokens / {U['RECORDS_REQUESTS']} model requests / {U['RECORDS_TOOL_USES']} tool uses; subagents together {U['SUBAGENT_TOKENS']} tokens / {U['SUBAGENT_TOOL_USES']} tool uses; the main session {U['MAIN_TOKENS']} tokens over {TURNS} turns (the counter restarts at every turn; the arrival turn started {TURN_STARTED}, the later turns were opened by a later scheduled arrival of the same run and by completion notifications) / {U['MAIN_REQUESTS']} model requests / {U['MAIN_TOOL_CALLS']} tool calls as of {MAIN_AS_OF}; model calls of the product before/after {F['calls']['before']}/{F['calls']['after']}.

**Why:** the next arrival must not redo run 126 and must start from its real state.

**How to apply:** run 127 = a page run that shows the note of a refund decision (`app/static/billing-desk.js`, `tests/browser_billing.py`, model `tmp/r120.py`: fields 8 and 11 of the sheet before the code, a new journey red on the old page then green) and repairs the handbook's sentence «trang chưa hiện ghi chú» in the same run; then the closing run of AD-59 (rerun every journey and the full PostgreSQL suite on the lab, check field 10 by command, sheet to archive part E); «a rejection needs a note» stays the owner's question. Review 8 no. 16 and rà 32 no. 4 both at the head of run 131. Tools of run 126 in `$W/tmp`: closing `r126.py` (the model of «a documentation run with an item commit»: floor stated, not moved; no fingerprint), `r126_a.sh` → `r126_doc.sh` (item commit) → `r126_c.sh`; document check `r126m_doccheck.py` (NAMES + STATEMENTS, identical on the working and the committed tree); `r126_item_message.py`; lock `r126m_lock.sh`; post `r126m_post.py` (token scan, spot check, seeds read from the spot check, evidence); usage `r126m_usage_agents.py` + `r126m_usage_evidence.py` + `r126m_usage.sh`; rehearsal `r126rec_rehrun.sh <n>` + `r126_rehearse_setup.py`. Related: [[amc-run-125-closed]], [[amc-project-location-and-env-caveats]], [[feedback/amc-rehearse-before-lock]], [[feedback/amc-read-the-preview-not-only-the-lint]].
"""
target = M / f"{NAME}.md"
target.write_text(BODY, encoding="utf-8", newline="\n")
print("written", target.name, len(BODY), "chars")

raw = IDX.read_bytes().decode("utf-8")
eol = "\r\n" if "\r\n" in raw else "\n"
lines = raw.replace("\r\n", "\n").split("\n")
NEW126 = (f"- [AMC run 126 closed]({NAME}.md) — run 126 (AD-59l) CLOSED {DAY} {RELEASED} (lock {HOLD} s): a documentation run — "
          f"`docs/BILLING-OPERATIONS.md` (five sections of PR16-ONBOARDING) and the SAA-05 lines of the two status documents at their true level; "
          f"document check by command ({D['names_ok']}/{D['names_total']} names, {D['statements_ok']} statements); no code change, no fingerprint, "
          f"no test run, floor {FLOOR} on `{F['floor_tree']}`; commits `{ITEM}` / `{RECORDS}`; counters {COUNTERS}; next run 127 = the page run "
          f"that shows the note of a refund decision; detail in the file")
LOC = ("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — work only on local `main` in "
       "`Documents\\Codex\\2026-11-23\\o\\outputs\\AMC-STRATEGY-PROVENANCE-01\\main` (`AMC-MAIN-INTEGRATION` is read-only; no push until "
       "the user asks); a 15-minute automation sends each run as the next prompt; READ the note's «Current state after run» bullet "
       "FIRST, then `docs/AMC-AUTO-DEV-LEDGER.md`; user writes Vietnamese; state after run 126 is in the file")
i125 = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 126 closed](")]
if not i125:
    at = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 125 closed](")]
    assert len(at) == 1, at
    lines.insert(at[0], NEW126)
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
STATE = (f"- Current state after run 126 ({DAY} {RELEASED}): HEAD `{RECORDS}`, tree clean; run 126 (AD-59l) is closed — commits "
         f"`{ITEM}` (the operations handbook `docs/BILLING-OPERATIONS.md` and the SAA-05 lines of the two status documents; document check "
         f"{D['names_ok']}/{D['names_total']} names, {D['statements_ok']} statements), `{RECORDS}` (records); counters "
         f"{COUNTERS}/{F['items']['total']}/{F['items']['done']}; review 8 #16 and rà 32 #4 both at the head of run 131; floor {FLOOR} on "
         f"`{F['floor_tree']}` (no suite ran in run 126); fingerprint `{FP['fp']}` no. {FP['count']}; lab at billing [1, 2, 3, 4, 5], "
         f"`amc-auto-model` absent, full PostgreSQL suite NOT re-run on the rebuilt lab; AD-59 IN_PROGRESS: run 127 = a page run that shows the "
         f"note of a refund decision (`app/static/billing-desk.js`, `tests/browser_billing.py`, model `tmp/r120.py`; repair the handbook's "
         f"sentence «trang chưa hiện ghi chú» in the same run), then the closing run of the item; the state, hazards, closing models and "
         f"per-run history are in the note (the run-125, run-124, run-123 and run-122 bullets are kept below as superseded); details of run 126 "
         f"in [[{NAME}]].")
if any(l.startswith("- Current state after run 126") for l in tl):
    print("project location: the state bullet of run 126 already stands")
else:
    old = [i for i, l in enumerate(tl) if l.startswith("- Current state after run 125")]
    assert len(old) == 1, old
    tl[old[0]] = tl[old[0]].replace("- Current state after run 125", "- Superseded state bullet after run 125", 1)
    tl.insert(old[0], STATE)
    loc.write_bytes(leol.join(tl).encode("utf-8"))
    print("project location: state bullet of run 126 inserted at line", old[0] + 1)

# (3) the feedback topic files gain the clauses of run 126
CLAUSES = {
    "feedback/amc-rehearse-before-lock.md": [
        f"Run 126 (18/12/2026), a documentation run WITH an item commit — the order that held: three subagents BEFORE the lock (the ledger reader, a "
        "code-facts reader, the records agent on its own clone), the documents frozen on a document clone behind a sha256 marker, the item-commit script "
        "and the closing rehearsed green on scratch clones (thirteen attempts on fresh clones: ten with fixes by the agent, green at 11 and 12, one "
        "precision fix by the main session after reading r126.py IN FULL, green again at 13), then the lock phase in the main session's own shell scripts "
        f"only: lock {STARTED[11:]} → released {RELEASED} ({HOLD} s) after about an hour of preparation without the lock. A later scheduled arrival during the "
        "preparation is the SAME run: read-only checks only, no lock until the rehearsal is green. A document edit AFTER the first freeze goes as a commit on the "
        "document clone + a refreshed marker + a re-run of the item-commit rehearsal + a message to the records agent (run 126: 00:29)."],
    "derive-counters-and-silent-checks.md": [
        f"Run 126: (f) model requests are not tool uses — the records agent's closing wrote the ledger reader's MODEL REQUESTS ({RD['requests']}) into the "
        f"ledger and the journal row as «lần dùng công cụ» (the application's metadata says {RD['tools']} tool uses); caught by reading r126.py line by line, "
        "fixed in three tools and re-rehearsed before the lock; `tmp/r126m_usage_agents.py` now stores `tool_uses` from metadata.json next to the per-request sums.",
        f"Run 126: (g) the application's token counter of the MAIN session is per turn — it restarts at every turn.started. A run that spans several turns (run 126: "
        f"{TURNS} — the arrival, a later scheduled arrival of the same run, the completion notifications of background tasks) is the SUM of the last counter value of "
        "each turn (a tool that takes the latest turn.started reports a fraction); `tmp/r126m_usage_evidence.py` splits the counter on drops and asserts one segment "
        "per turn.started since the release of the run before."],
    "feedback/amc-run-preparation-pitfalls.md": [
        "Run 126: the application keeps only its THREE newest model-io files — sum an agent's per-request usage right after it completes "
        "(`tmp/r126m_usage_agents.py <Z> <agents.json>`), otherwise only the completion event of the application log remains (run 126: the facts agent). "
        "And never run `find` over $W: it walks hundreds of thousands of files for many minutes (run 126: about seventeen minutes in the background at depth 4) — "
        "list the folder directly; an agent's progress shows in the files it writes under $W/tmp."],
    "verify-pre-compaction-anchors-before-closing.md": [
        "Run 126: a REGEX written from memory is an unverified anchor. Three faults in the first document check of run 126 (`(?:OR REPLACE )?` had lost its `?`, "
        "`public.` written for `public `, a route pattern that rejected decorators with extra arguments) made whole rule families fail as «not found» without any "
        "error; print the real lines a pattern must match (and lines it must not match) and count against them before trusting a count. And a statement whose text "
        "depended on the MODE (working tree vs committed tree) made the two document checks differ from line 2 — caught only by the rehearsal of the item commit."],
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
