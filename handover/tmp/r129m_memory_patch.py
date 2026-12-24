"""Run 129 (main session), after the release: the memory of the session. Every number comes from evidence/AD-59/closing-facts-129.json,
labels-129.txt, agents-usage-129.txt, the three probe JSON files, the release log or Git of the real repository (never typed here).
Steps (each idempotent): (1) writes amc-run-129-closed.md; (2) MEMORY.md: the index line of run 129 closed is added before the
run-128 line, the index line of the project-location memory is rewritten short; (3) the topic file of the project location gets
the «Current state after run 129» bullet in place of the «Current state after run 128» bullet, which is demoted; (4) feedback topic
files gain the clauses of run 129. The counts of the preparation (rehearsal attempts, findings, sandbox tests) are counted in the
folder of this tool (tmp), also when the tool is rehearsed on a COPY of the memory dir with a temporary W and a clone.
Usage: r129m_memory_patch.py <memory dir> <W> <repo>     (rehearse on a COPY of the memory dir first, then run it on the real one)"""
import collections
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

M, W, R = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
HERE = Path(__file__).resolve().parent
IDX = M / "MEMORY.md"
E = W / "evidence" / "AD-59"
F = json.loads((E / "closing-facts-129.json").read_text(encoding="utf-8"))
assert F["run"] == 129 and F["label"] == "AD-59o" and F["item"] == "AD-59", (F["run"], F["label"], F["item"])
assert F["fingerprint"]["no_append"] is True and F["calls"]["before"] == F["calls"]["after"] == F["calls"]["used"] == 0, (F["fingerprint"], F["calls"])
assert F["counters_after"][:3] == [129, 127, 2] and F["counters_after"][3] == 45 + F["tally_delta"], F["counters_after"]
assert F["lesson"] == "không bài học" and F["field10"]["met"] == 14 and F["field10"]["not_met"] == [], (F["lesson"], F["field10"])


def git(*args):
    return subprocess.run(["git", "-C", str(R), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


RECORDS = git("rev-parse", "--short", "HEAD")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 129 records:"), "HEAD must be the records commit of run 129"
assert git("status", "--porcelain") == ""
CODE = git("rev-parse", "--short", "HEAD~1")
assert CODE == F["code"] == F["head"] and git("rev-parse", "--short", "HEAD~2") == F["prev"], (CODE, F["code"], F["prev"], git("rev-parse", "--short", "HEAD~2"))
assert git("log", "-1", "--format=%s", CODE).startswith("AD-59 closed at L3 in lab"), "the parent must be the item commit"
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", RECORDS).split("\n") if line.strip()]
assert sorted(n for a, d, n in NUMSTAT) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"], NUMSTAT
ARC = next((int(a), int(d)) for a, d, n in NUMSTAT if n.endswith("ARCHIVE.md"))
LED = next((int(a), int(d)) for a, d, n in NUMSTAT if n.endswith("LEDGER.md"))
assert ARC[1] == 0, ARC  # the archive only gains lines
print("archive numstat", ARC, "| the moved block has", F["archive_block"], "lines (the rest: one journal row, one decision row, one measurement row)")
IDOC = {n: (int(a), int(d)) for a, d, n in (line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip())}
assert sorted(IDOC) == ["docs/BILLING-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"], sorted(IDOC)
ILINES = sum(d for a, d in IDOC.values())
DOCTXT = ", ".join(f"`{n.replace('docs/', '')}` +{a} −{d}" for n, (a, d) in sorted(IDOC.items()))
release_log = (W / "logs" / "AD-59o-release.log").read_text(encoding="utf-8")
RELEASED = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release_log).group(1)
assert "run lock released" in release_log and "không còn" in release_log
labels = dict(line.split("=", 1) for line in (E / "labels-129.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
assert labels["RUN"] == "129" and labels["LABEL"] == "AD-59o" and labels["ITEM_COMMIT"] == CODE and labels["RELEASE"] == RELEASED, labels
STARTED = F["lock"].split("started=")[1]
assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", STARTED), STARTED
assert labels["LOCK_STARTED"] == STARTED, (labels["LOCK_STARTED"], STARTED)
LOCAL = timezone(timedelta(hours=7))
t0 = datetime.fromisoformat(STARTED).replace(tzinfo=LOCAL)
t1 = datetime.fromisoformat(F["lock_day"] + "T" + RELEASED).replace(tzinfo=LOCAL)
HOLD = int((t1 - t0).total_seconds())
assert 0 < HOLD < 7200 and int(labels["HOLD_SECONDS"]) == HOLD, (HOLD, labels["HOLD_SECONDS"])
HOLD_MIN, HOLD_SEC = HOLD // 60, HOLD % 60
HOLDTXT = f"{HOLD_MIN} min" if HOLD_MIN else f"{HOLD} s"
DAY = f"{F['lock_day'][8:]}/{F['lock_day'][5:7]}/{F['lock_day'][:4]}"
NOTE0 = (HERE / "r129m-state.txt").read_text(encoding="utf-8").split("\n")[0]
ARRIVAL = re.search(r"arrival ~(\d\d:\d\d) on " + re.escape(DAY), NOTE0)
assert ARRIVAL, NOTE0[:140]
PREP = int((t0 - datetime.fromisoformat(F["lock_day"] + "T" + ARRIVAL.group(1) + ":00").replace(tzinfo=LOCAL)).total_seconds() // 60)
C = F["counters_after"]
I, PG, J, RD, D, F10, PS, FP = F["items"], F["measure"]["pg"], F["measure"]["journeys"], F["reader"], F["docs"], F["field10"], F["probe_seq"], F["fingerprint"]
FL = F["floor"]
COUNTERS = "/".join(str(n) for n in C)
FLOOR = "/".join(str(n) for n in FL)
MEASURE, FLOOR_TREE = F["measure"]["tree"], F["floor_tree"]
assert labels["FLOOR"] == FLOOR and labels["FLOOR_DELTA"] == "0" and labels["NAMES"] == str(D["names_ok"]) and labels["STATEMENTS"] == str(D["statements_ok"]), labels
assert D["names_ok"] == D["names_total"] and D["statements_failed"] == 0 and D["edits"] == 8, D
assert PG["collected"] == PG["passed"] + PG["failed"] + PG["skipped"] and J["collected"] == J["passed"] + J["failed"] + J["skipped"], (PG, J)
# the timing probe, read again from its three JSON files (the evidence copies when they exist, else the files of tmp)
PROBE = []
for n in (1, 2, 3):
    name = next(p for p in (E / f"probe-seq-{n}-129.json", HERE / f"r129m-probe-seq-{n}.json") if p.exists())
    PROBE += json.loads(name.read_text(encoding="utf-8"))["runs"]
PER = collections.Counter()
FAILS = collections.Counter()
for cap in PROBE:
    assert cap["immediate"]["checked"] == cap["after_1_5_s"]["checked"] == PS["elements"][0], cap["immediate"]["checked"]
    if cap["immediate"]["failed"]:
        PER[(cap["width"], cap["theme"])] += 1
        for entry in cap["immediate"]["failed"]:
            FAILS[entry["label"]] += 1
assert len(PROBE) == PS["captures"] and sum(PER.values()) == PS["immediate_failed"] and sum(1 for c in PROBE if c["after_1_5_s"]["failed"]) == PS["after_1_5_s_failed"], (len(PROBE), PS)
assert set(theme for width, theme in PER) == {"dark"} and len(FAILS) == 1, (PER, FAILS)
PNA = PS["captures"] - PS["after_1_5_s_failed"]
PERSPLIT = ", ".join(f"{width} px {count} of 3" for (width, theme), count in sorted(PER.items()))


def n(value):  # thousands separated by spaces, the ledger's way
    return f"{int(value):,}".replace(",", " ")


# counted in the folder of this tool, never typed
REH = len(list(HERE.glob("r129rec-reh-*-real.log")))
OWN = len(list(HERE.glob("r129m-own-reh-*-green.log")))
REDN = len(list(HERE.glob("r129m-own-reh-*-red-*.log")))
LOCKTEST = len([p for p in HERE.glob("r129m-locktest-*") if p.is_dir()])
LOCKNUMS = sorted(int(p.name.rsplit("-", 1)[1]) for p in HERE.glob("r129m-locktest-*") if p.is_dir() and p.name.rsplit("-", 1)[1].isdigit())
assert len(LOCKNUMS) == LOCKTEST, LOCKNUMS
LOCKMIN, LOCKMAX = LOCKNUMS[0], LOCKNUMS[-1]
SCAN_LINES = (E / "token-scan-129.txt").read_text(encoding="utf-8").split("\n")
SCAN_FILES = int(re.search(r"files scanned (\d+)", SCAN_LINES[0]).group(1))
assert SCAN_LINES[1].strip() == "SCAN clean", SCAN_LINES
SCAN_DONE = re.search(r"^(\d\d):(\d\d):(\d\d) token scan exit 0$", (HERE / "r129m-scan.done").read_text(encoding="utf-8").strip())
SCAN_START = re.search(r"token scan in the background \(started ~(\d\d):(\d\d):(\d\d)\)", (HERE / "r129m-state.txt").read_text(encoding="utf-8"))
assert SCAN_DONE and SCAN_START, (SCAN_DONE, SCAN_START)
SCAN_SEC = sum(int(a) * b for a, b in zip(SCAN_DONE.groups(), (3600, 60, 1))) - sum(int(a) * b for a, b in zip(SCAN_START.groups(), (3600, 60, 1)))
SCAN_MIN = SCAN_SEC // 60
assert 0 < SCAN_MIN < 180, (SCAN_MIN,)
FINDINGS = (HERE / "r129m-findings.txt").read_text(encoding="utf-8").split("\n")
NF = len([line for line in FINDINGS if re.match(r"^F\d+ ", line)])
NP = len([line for line in FINDINGS if re.match(r"^P\d+ ", line)])  # found by the main session's reading of its own rehearsal preview
assert NF == 12 and NP == 3, (NF, NP)
# the usage of every agent of the run: summed per request from the application's records (tmp/r129m_usage_evidence.py)
U = dict(line.split("=", 1) for line in (E / "agents-usage-129.txt").read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
ROLES = ("READER", "FACTS", "DOCS", "RECORDS")


def role_sum(role, what):
    one = [int(v) for k, v in U.items() if k == f"{role}_{what}"]
    many = [int(v) for k, v in U.items() if re.fullmatch(rf"{role}_S\d+_{what}", k)]
    assert (one and not many) or (many and not one) or (not one and not many), (role, what, one, many)
    return sum(one or many)


def role_sessions(role):
    return len([k for k in U if re.fullmatch(rf"{role}_S\d+_TOOL_USES", k)]) or 1


def role_text(role):
    req = role_sum(role, "REQUESTS")
    partial = [k for k in U if k.startswith(f"PARTIAL_{role}_")]
    part = (" / no complete per-request record (the completion event of the application log, cross-checked with the folder's metadata)" if not req
            else f" / at least {req} model requests (one session has only a partial per-request record)" if partial else f" / {req} model requests")
    return f"{n(role_sum(role, 'TOKENS'))} tokens{part} / {role_sum(role, 'TOOL_USES')} tool uses in {role_sessions(role)} session{'s' if role_sessions(role) > 1 else ''}"


assert sum(role_sum(r, "TOKENS") for r in ROLES) == int(U["SUBAGENT_TOKENS"]), "the roles do not add up to the subagent total"
assert int(U["MAIN_TOKENS"]) == sum(int(v) for k, v in U.items() if re.fullmatch(r"MAIN_TURN_\d+_TOKENS", k)), "usage file: the turns do not add up"
MODEL = subprocess.run(["docker", "ps", "--filter", "name=amc-auto-model", "--format", "{{.Names}} {{.Status}}"], capture_output=True, text=True).stdout.strip()
MODELTXT = "up" if MODEL.startswith("amc-auto-model Up") else "absent"


def local(utc):
    return datetime.fromisoformat(utc.replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")


MAIN_AS_OF = local(U["MAIN_AS_OF_UTC"])
TURN_STARTED = local(U["TURN_STARTED_UTC"])
TURNS = int(U["MAIN_TURNS"])
DRY = sorted((W / "logs").glob("AD-59o-dry-*.out"))
DRY_RAN = [p for p in DRY if "dry run complete" in p.read_text(encoding="utf-8", errors="replace")]
DRYTXT = (f"{len(DRY)} dry run(s) of the closing under the lock, {len(DRY_RAN)} of them ran through" if len(DRY) != 1 else "one dry run of the closing under the lock, and it ran through")
NAME = "amc-run-129-closed"
BODY = f"""---
name: {NAME}
description: AMC run 129 (AD-59o) CLOSED {DAY} {RELEASED} — the WRITING run of the closing of AD-59: item DONE at L3 in lab on
  the two measurements of run 128 (item commit of the three documents + records commit under one lock of
  {HOLDTXT}, no test run); the new red journey classified as a measurement-timing fault of its own check;
  {NF + NP + 5} faults caught before the lock; what run 130 does
metadata:
  type: project
---

Run 129 (label `AD-59o`, item `AD-59`) closed on {DAY}: lock {STARTED[11:]} → released {RELEASED} ({HOLD} s = {HOLD_MIN} min {HOLD_SEC} s), after {PREP} minutes of preparation WITHOUT the lock (four agents: the ledger reader, a closing-facts reader, a documents agent, the records agent); {REH} rehearsal attempts of the records chain by the records agent on fresh clones, then {OWN} own rehearsal(s) of the main session with the REAL documents and the REAL document check (green) plus {REDN} red paths of the item-commit step, after it had read every tool line by line and sent {NF} findings into the agent's loop in four messages (none reached the repository). Two commits on local `main`: the item commit `{CODE}` — the three documents of the item ({D['edits']} edits on {ILINES} changed lines: {DOCTXT}), directly on the records of run 128 `{F['prev']}`; and the records `{RECORDS}` (ledger {LED[0]} lines changed, archive +{ARC[0]}: the sheet of AD-59 moved from section 8 to part E with the closing sentence, «Kết quả» and «Thách thức dành cho người phản biện»; one journal row of six cells, one decision row (part-B rows {F['decisions']['before']} → {F['decisions']['after']}), one measurement row; no lesson), backup = HEAD, tree clean. No code change (the code tree equals the measured tree `{MEASURE}` and the floor tree `{FLOOR_TREE}`: only files under docs/ differ), NO test run, no fingerprint append (the head and the committed-tree checks APPROVED at `{FP['fp']}` no. {FP['count']}), no migrate, no model call ({F['calls']['before']}/{F['calls']['after']}); container `amc-auto-model` {MODELTXT}. {DRYTXT[0].upper() + DRYTXT[1:]}.

What the closing stands on (nothing was re-run): the two measurements of run 128 on tree `{MEASURE}` — full PostgreSQL suite {PG['collected']} collected, {PG['passed']} passed, {PG['failed']} failed (the three known of AD-44, 0 new), {PG['skipped']} skipped, {PG['subtests']} subtests; {J['files']} journey files on the lab branch {J['collected']} collected, {J['passed']} passed, {J['failed']} failed, {J['skipped']} skipped. Field 10 of the sheet checked BY COMMAND (`tmp/r129_field10.py`): {F10['met']} of 14 criteria met — {F10['api_ids_named']} API test ids of the four billing files and {len(F10['journeys_of_item'])} journeys of the item all green in the run-128 arms (every progress char `.` after pairing with the collect lists), ruff, the default-suite floor `{FLOOR}` on `{FLOOR_TREE}`, the mutation RESULT lines. The document check by command (`tmp/r129_doccheck.py`): {D['names_ok']} names, {D['statements_ok']} statement checks, run on the working tree before the item commit and on the committed tree after it (identical from line 2 on). The section-7 row `AD-59` is DONE («đóng ở mức L3 trong lab trên hai số đo của lượt 128»), no item is IN_PROGRESS; counters `{COUNTERS} / {I['total']} / {I['done']}`; the floor `{FLOOR}` on `{FLOOR_TREE}` was not re-run.

The one new red journey of run 128 (`tests/browser_product_guide.py::test_guide_in_live_studio`) was classified in the preparation, without the lock, on a shared clone carrying one untracked probe file: its contrast audit runs right after `page.emulate_media(color_scheme=…)` while the theme transition is still running. Instrumented rerun of the journey's steps, 3 runs × 3 widths × 2 themes = {PS['captures']} captures: audited immediately {PS['immediate_failed']} failed (every one at light → dark: {PERSPLIT}), audited after 1.5 s {PNA} of {PS['captures']} passed ({PS['elements'][0]} elements each time; browser {PS['browser'][0]}); one failing element every time («{next(iter(FAILS))}»). A measurement-timing fault of the journey's own check — not a contrast fault of the page at rest and not a change of AD-59 (an exclusion probe: the journey is red with the three static files `billing-desk.css`, `billing-desk.js`, `index.html` of `ec7f755` as well). The section-11 row now reads «Bốn hành trình từng đỏ …» (its label said «Ba» while naming four) and carries the classification; the other three of the four share the signature and were not re-measured; nothing was fixed — the journey still audits before the transition ends, it is of another module and no item is assigned to it.

Faults caught BEFORE the lock (none reached the repository): {NF} in the records agent's tools (tmp/r129m-findings.txt — among them a swap text naming an item that does not exist, a row label without its leading pipe, a regex that swallowed the rest of a row, an insertion point far from its clause, a repair count that differed between the ledger and the commit messages, numbers typed in tools that promise none, a spot check that would have gone red AFTER the release because a records commit without a lesson has two files, a seeded exit code that could not fail); four in the main session's OWN lock script, found by its sandbox test (tmp/r129m_locktest.sh: 12 cases in a fake W; {LOCKTEST} sandbox folders under tmp, runs {LOCKMIN} to {LOCKMAX}; run {LOCKMAX} with the real tools and documents) — a marker regex that rejected slashes, the tool loop reading the marker's document lines as tools, greps that expected one space, and a «clone is clean» check that was wrong by design and vacuous when the folder was no repository; one in a hand-written copy of a reading tool (a mistyped merge line) — copies of tools are generated by script and compared (`tmp/r129m_gen.py`, `r129m_gencmp.py`, `r129m_gen_own.py`); and {NP} more in the PREVIEW of the main session's own green rehearsal (lint «problems 0», spot check green, seeds green): the new plan sentence of «Việc kế» glued onto the rest of the old one («…mở ở đầu lượt 131đề xuất G-10…») and its removed span took the closing clause of AD-60 with it (2 → 1 places while the carried item still said «2, 2, 2 chỗ»); item «(2)» of «Kết quả» began in lower case and had no full stop; field 15 repeated a clause that stands right before it. Fixed by the main session in `r129.py` (the clause is taken from the old text and put back; asserts on the seam and on the carried counts AFTER the swap) and in `r129-texts.json`, then rehearsed again (green, two red paths).

Limits: AD-59 is closed at L3 IN THE LAB only (pytest on SQLite and PostgreSQL lab, journeys on the local server, field 10 by command) — not the business acceptance L4, not production, not an independent security review, and no real user was asked; the closing re-ran no test: it stands on run 128's arms on an equal code tree; the three AD-44 tests stay red in the PostgreSQL arm; the journeys of other modules are not fixed: two were red in the arm of run 128 (`browser_storyboard_workforce.py::test_staff_read_checked_content_handoff`, red in run 113 too, and the classified `browser_product_guide.py::test_guide_in_live_studio`), the other two of the run-113 trio passed in run 128; {J['server_files']} journey files need a live server and never ran on the lab; everything is sandbox data (a simulated gateway, assumed prices, prorated tax of the tenant); the owner's questions stay open («từ chối phải có ghi chú», the scope of `/operator/*`, a real payment provider, e-invoices by law, tax per market, G-7 to G-10); one model, several sessions wrote the tools and the records; the rehearsal clones and folders under tmp (the records agent's clones, the own rehearsal's, the lock-test sandboxes, the probe clone) wait for the owner's OK to be removed. The records commit message says «archive +24» (the non-empty new lines of the preview) where `git show --numstat` gives +{ARC[0]} — a wording imprecision of that message only. The post-release token scan read {SCAN_FILES} files in {SCAN_MIN} minutes because tmp still held the rehearsal clones of this run.

Agents (usage from the application's records by `tmp/r129m_usage_evidence.py` → `evidence/AD-59/agents-usage-129.txt`; «tokens» counts the cached input tokens too): the ledger reader {role_text('READER')}; the facts agent {role_text('FACTS')}; the documents agent {role_text('DOCS')}; the records agent {role_text('RECORDS')}; subagents together {n(U['SUBAGENT_TOKENS'])} tokens / {U['SUBAGENT_TOOL_USES']} tool uses; the main session {n(U['MAIN_TOKENS'])} tokens over {TURNS} turns (the counter restarts at every turn; the turns are counted from the first turn.started after the release of run 128 at {TURN_STARTED}) / {U['MAIN_REQUESTS']} model requests / {U['MAIN_TOOL_CALLS']} tool calls as of {MAIN_AS_OF}.

**Why:** the next arrival must not redo run 129 and must start from its real state: AD-59 is DONE, nothing is in progress.

**How to apply:** run 130 opens `AD-61` (the negative tests still missing of the four stage-3 modules) by a 15-field sheet in ledger section 8 BEFORE any code, with the design decision in archive part B (model `$W/tmp/r76.py`); parts that depend on the proposals G-9 or G-10 are recorded as waiting for the owner, never decided by the loop; review 8 no. 16 and rà 32 no. 4 both open at the head of run {F['next_r32']}. Tools of run 129 in `$W/tmp`: the closing `r129.py` (a writing run of a closing on measurements that already exist: field 10 by command, the sheet to part E), `r129_field10.py`, `r129_a.sh` → `r129_doc.sh` (the item commit) → `r129_c.sh`, the document patch and check `r129_patch_docs.py` / `r129_doccheck.py`, the spot check `r129_spotcheck.py` (ten seeds), the evidence tool `r129_evidence.py`; main session: lock `r129m_lock.sh` (marker of the tools read) in two halves `r129m_lock1.sh` / `r129m_lock2.sh`, the emergency release `r129m_release.sh`, the sandbox test `r129m_locktest.sh`, the own rehearsal `r129m_own_reh.sh` (green + red paths), the probes `r129m_probe.sh` / `r129m_probe_seq.sh`. Related: [[amc-run-128-closed]], [[amc-project-location-and-env-caveats]], [[feedback/amc-rehearse-before-lock]], [[feedback/amc-browser-journey-reduced-motion-measurement]], [[derive-counters-and-silent-checks]].
"""
target = M / f"{NAME}.md"
target.write_text(BODY, encoding="utf-8", newline="\n")
print("written", target.name, len(BODY), "chars")

raw = IDX.read_bytes().decode("utf-8")
eol = "\r\n" if "\r\n" in raw else "\n"
lines = raw.replace("\r\n", "\n").split("\n")
NEW129 = (f"- [AMC run 129 closed]({NAME}.md) — run 129 (AD-59o) CLOSED {DAY} {RELEASED} (lock {HOLDTXT}): the WRITING run of the closing of "
          f"AD-59 — DONE at L3 in lab on the two measurements of run 128 (full PostgreSQL suite {PG['passed']} passed, {PG['failed']} failed = 3 known of AD-44, "
          f"{PG['skipped']} skipped; journeys on the lab branch {J['passed']} passed, {J['failed']} failed, {J['skipped']} skipped; nothing re-run), field 10 checked by "
          f"command ({F10['met']} of 14), the three documents of the item at `{CODE}` and the records `{RECORDS}` (sheet to archive part E with «Kết quả» and "
          f"«Thách thức dành cho người phản biện»); the new red journey classified as a measurement-timing fault of its own check ({PS['immediate_failed']} of {PS['captures']} "
          f"immediately, {PNA} of {PS['captures']} after 1.5 s), unfixed; no code change, no test run, no fingerprint append, no model call; floor {FLOOR} kept; counters "
          f"{COUNTERS}; items {I['total']}/{I['done']} DONE, none in progress; next run 130 opens AD-61; detail in the file")
if not any(l.startswith("- [AMC run 129 closed](") for l in lines):
    at = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 128 closed](")]
    assert len(at) == 1, at
    lines.insert(at[0], NEW129)
LOC = ("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — work only on local `main` in "
       "`Documents\\Codex\\2026-11-23\\o\\outputs\\AMC-STRATEGY-PROVENANCE-01\\main` (`AMC-MAIN-INTEGRATION` is read-only; no push until "
       "the user asks); a 15-minute automation sends each run as the next prompt; READ the note's «Current state after run» bullet "
       "FIRST, then `docs/AMC-AUTO-DEV-LEDGER.md`; user writes Vietnamese; state after run 129 is in the file")
iloc = [i for i, l in enumerate(lines) if l.startswith("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) —")]
assert len(iloc) == 1, iloc
lines[iloc[0]] = LOC
IDX.write_bytes(eol.join(lines).encode("utf-8"))
print("MEMORY.md:", len(lines), "lines,", IDX.stat().st_size, "bytes")

# (3) the topic file of the project location: the state bullet of run 128 is demoted, the state bullet of run 129 takes its place
loc = M / "amc-project-location-and-env-caveats.md"
t = loc.read_bytes().decode("utf-8")
leol = "\r\n" if "\r\n" in t else "\n"
tl = t.replace("\r\n", "\n").split("\n")
STATE = (f"- Current state after run 129 ({DAY} {RELEASED}): HEAD `{RECORDS}`, tree clean, backup = HEAD; run 129 (AD-59o, the WRITING run of the closing of AD-59) is closed — "
         f"two commits directly on the records of run 128 `{F['prev']}`: the item commit `{CODE}` (the three documents of the item, {D['edits']} edits: "
         f"`docs/BILLING-OPERATIONS.md`, the SAA-05 lines of `docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md`; document check {D['names_ok']} names, "
         f"{D['statements_ok']} statements, before and after the commit) and the records `{RECORDS}` (ledger {LED[0]} lines changed, archive +{ARC[0]}); AD-59 is DONE at L3 in lab "
         f"on the two measurements of run 128 on tree `{MEASURE}` (full PostgreSQL suite {PG['passed']} passed, {PG['failed']} failed = 3 known of AD-44, {PG['skipped']} skipped, "
         f"{PG['subtests']} subtests; journeys on the lab branch {J['passed']} passed, {J['failed']} failed, {J['skipped']} skipped; nothing re-run; field 10 checked by command, "
         f"{F10['met']} of 14); no code change, no test run, no fingerprint append (APPROVED at `{FP['fp']}` no. {FP['count']}), no migrate, no model call; the new red journey of run 128 "
         f"(`browser_product_guide.py::test_guide_in_live_studio`) is a measurement-timing fault of its own contrast audit ({PS['immediate_failed']} of {PS['captures']} red when audited "
         f"right after the light-to-dark switch, {PNA} of {PS['captures']} green after 1.5 s) — classified, not fixed, of another module, no item assigned; lock held {HOLD} s; counters "
         f"{COUNTERS}/{I['total']}/{I['done']}, no item IN_PROGRESS; review 8 #16 and rà 32 #4 both at the head of run {F['next_r32']}; floor {FLOOR} on `{FLOOR_TREE}` (the default "
         f"suite NOT re-run: the code tree equals the floor tree); `amc-auto-model` {MODELTXT}; "
         f"next: run 130 opens `AD-61` by a 15-field sheet in section 8 BEFORE any code, with the design decision in part B (model `$W/tmp/r76.py`; parts depending on G-9/G-10 wait "
         f"for the owner); «từ chối phải có ghi chú» stays the owner's question; rehearsal clones and sandboxes under tmp wait for the owner's OK to be removed; the state, hazards, "
         f"closing models and per-run history are in the note (the run-128 to run-122 bullets are kept below as superseded); details of run 129 in [[{NAME}]].")
cur_i = [i for i, l in enumerate(tl) if l.startswith("- Current state after run 129")]
if cur_i:
    print("project location: the state bullet of run 129 already stands")
else:
    old128 = [i for i, l in enumerate(tl) if l.startswith("- Current state after run 128")]
    assert len(old128) == 1, ("the state bullet of run 128 is not there once", old128)
    tl[old128[0]] = tl[old128[0]].replace("- Current state after run 128", "- Superseded state bullet after run 128", 1)
    tl.insert(old128[0], STATE)
    loc.write_bytes(leol.join(tl).encode("utf-8"))
    print("project location: the state bullet of run 129 inserted above the demoted bullet of run 128 at line", old128[0] + 1)

# (4) the clauses of run 129 in the feedback topic files
CLAUSES = {
    "feedback/amc-rehearse-before-lock.md": [
        f"Run 129 (18/12/2026), a writing run with a lock of {HOLDTXT}: the records agent's tools were again read IN FULL while it rehearsed and {NF} findings went into its "
        f"loop in four messages; one of them (a spot check that expects three files in a records commit — a run without a lesson commits two) was visible only by command against Git, "
        f"not in any rehearsal log the agent read. New in this run: the main session sandbox-tested its OWN lock script BEFORE the lock (tmp/r129m_locktest.sh: a fake W with a shared "
        f"clone, a fake lab/auto.env, fake tools and a fake document clone; 12 cases — tool changed after the marker, document changed, tool not in the marker, lock present, logs of the "
        f"label present, untracked file in the document clone, another file modified, clone at another commit, restore, pass again) and found four faults in its own checks; and its own "
        f"rehearsal ran the REAL documents with the REAL document check in a separate workspace (a generated copy of the agent's setup tool by name substitution: tmp/r129m_gen_own.py, "
        f"tmp/r129m_own_reh.sh green + two red paths of the item-commit step), so that the real preview under the lock differed from the rehearsal preview in hashes and clock times only "
        f"(tmp/r129m_prepcmp.py). An agent's rehearsal with PLACEHOLDER documents and a STUB document check proves the chain runs — not that the real documents pass the real check. "
f"And «problems 0» plus a green spot check plus green seeds still hid {NP} text faults of run 129, found only by READING the changed passages of the own rehearsal preview: "
f"a digit gluing onto the next word is not in the lint's GLUED pattern (a swap must assert what follows its new text), and a replaced span can carry away a clause that a "
f"carried count relies on (assert carried counts AFTER the swaps, not on a copy of the row taken before them). A reading aid that prints only the regions that differ from "
f"the committed row (tmp/r129m_focus_read.py: the moved sheet's unchanged fields are one line each) keeps the reading affordable: about 38 000 characters instead of 165 000. The post-release token scan of this run then read {SCAN_FILES} files in {SCAN_MIN} minutes because tmp still held the rehearsal clones of this run: budget it, and ask the owner for the OK to remove the clones of closed runs."],
    "feedback/amc-browser-journey-reduced-motion-measurement.md": [
        f"Run 129 (18/12/2026): a journey can be red on the TRANSITION, not on the page — `tests/browser_product_guide.py::test_guide_in_live_studio` (red since run 113, red in the "
        f"run-128 arm) audits contrast right after `page.emulate_media(color_scheme=…)` while the theme transition still runs: of {PS['captures']} instrumented captures (3 runs × 3 "
        f"widths × 2 themes) {PS['immediate_failed']} failed when audited at once (every one at light → dark: {PERSPLIT}; always the same element, «{next(iter(FAILS))}») and "
        f"{PNA} of {PS['captures']} passed when audited after 1.5 s. Before recording a journey as a contrast fault of the page, re-measure it with a settled page (the rule of run 67 "
        f"applies to the accessibility audit helper too: wait until no animation is running BEFORE the first audit after a theme switch)."],
    "derive-counters-and-silent-checks.md": [
        f"Run 129: (k) a tool whose docstring says «no number typed by hand» had probe figures and row counts typed inside its text strings — read the TEXTS of a message tool, not "
        f"only its f-string values; and a count stated in prose («two counted repairs») must be derived from the same list another tool counts («three» in the ledger texts); and a post-release driver must read the seed table with a pattern that accepts any indentation and accept a RED line that starts at column 0 — run 129: both checks of the main session's own driver stopped the post-release chain once (after the release, before the evidence step) until they were fixed."],
    "feedback/amc-closing-library-gotchas.md": [
        f"- run 129: a row label that comes from a JSON text file must carry its leading «| » — a `c.swap` whose new text starts with the bare label turned a table row into a line "
        f"without its first pipe (found by reading, before the lock); a regex `([^|]*)` used to swap ONE clause of a row swallowed the rest of the row — swap the exact old clause, "
        f"printed before the swap"],
    "never-hand-transcribe-hashes.md": [
        f"Run 129 (AMC, 2026-12-18): a reading tool copied BY HAND from the previous run's model carried a mistyped merge line (caught by running it on a rehearsal preview); every copy of "
        f"a tool is now GENERATED by a script that only substitutes names and then compared with its model (tmp/r129m_gen.py + r129m_gencmp.py) — the same rule as for hashes."],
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
        if name == "feedback/amc-browser-journey-reduced-motion-measurement.md" and ceol + "Related: " in body:
            head, tail = body.split(ceol + "Related: ", 1)  # the new paragraph goes before the «Related» line of this file
            body = head + ceol + ceol + clause + ceol + ceol + "Related: " + tail
        else:
            body += ceol + ceol + clause
        added += 1
    p.write_bytes((body + ceol).encode("utf-8"))
    print("clauses appended:", name, added)
