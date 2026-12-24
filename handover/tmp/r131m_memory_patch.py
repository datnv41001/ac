"""Run 131 (main session): the memory patch of run 131 — written for THIS run (the copy generated from the run-130 tool held the
old run's anchors and is not used). Every figure is READ from files (closing-facts-131.json, the review fact files, Git, the
release log, the masked lock copy, the fingerprint check log, agents-usage-131.txt, the post-release evidence files when they
exist), never typed. Edits by exact match only (each anchor must be found EXACTLY ONCE; an edit already applied is skipped),
so the tool runs TWICE: once before the slow post-release steps (the closed record then says that they are still open) and once
after them (only the last paragraph, «Post-release and main-session usage», may differ between the two runs — asserted).
  1. new file amc-run-131-closed.md; the in-progress note amc-run-131-in-progress.md is removed (it said «IN PREPARATION»)
  2. new feedback file feedback/amc-usage-limit-stall-and-takeover.md
  3. MEMORY.md: the in-progress index line of run 131 becomes the closed line; a feedback index line; the location line says
     «state after run 131»
  4. amc-project-location-and-env-caveats.md: a new «Current state after run 131» bullet above the run-130 bullet, which becomes
     «Superseded state bullet after run 130»
  5. three feedback files get a paragraph of run 131
Rehearse on a COPY of the memory directory first, read the diff, then run it on the real one.
Usage: r131m_memory_patch.py <memory dir> <W>"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

M, W = Path(sys.argv[1]), Path(sys.argv[2])
E, T = W / "evidence" / "AD-61", W / "tmp"
RUN, LABEL, ITEM_CODE = 131, "AD-61b", "AD-61"
LOCAL = timezone(timedelta(hours=7))


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, check=True, encoding="utf-8").stdout


def kv(path):
    return dict(line.split("=", 1) for line in path.read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)


def sp(n):
    return f"{int(n):,}".replace(",", " ")


def loc(iso, fmt="%H:%M:%S"):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(LOCAL).strftime(fmt)


def sec(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


def numstat(sha):
    rows = [l.split("\t") for l in git("show", "--numstat", "--format=", sha).split("\n") if l.strip()]
    return {r[2]: (int(r[0]), int(r[1])) for r in rows}


F = json.loads((E / "closing-facts-131.json").read_text(encoding="utf-8"))
assert F["label"] == LABEL and F["item_code"] == ITEM_CODE and F["has_item"] is True and F["shape"] == "item", (F["label"], F["item_code"], F["shape"])
ITEM, PARENT, HEAD = F["head"], F["prev"], git("rev-parse", "--short", "HEAD").strip()
assert git("rev-parse", "--short", "HEAD^").strip() == ITEM and git("rev-parse", "--short", "HEAD^^").strip() == PARENT, "HEAD is not the records commit on the item commit"
assert git("status", "--porcelain").strip() == "", "the tree is not clean"
NSI, NSR = numstat(ITEM), numstat(HEAD)
assert sorted(NSI) == sorted(F["files_item"]) and all(d == 0 for a, d in NSI.values()) and all(p.startswith("tests/") for p in NSI), NSI
L, A, MX = NSR["docs/AMC-AUTO-DEV-LEDGER.md"], NSR["docs/AMC-AUTO-DEV-ARCHIVE.md"], NSR["docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"]
assert sorted(NSR) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"], sorted(NSR)
REL = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", (W / "logs" / "AD-61b-release.log").read_text(encoding="utf-8")).group(1)
LOCKTXT = (W / "logs" / "AD-61b-lock.txt").read_text(encoding="utf-8")
RUNTOKEN = re.search(rb"token=(\S+)", (W / "logs" / "AD-61b-run-begin.out").read_bytes()).group(1)  # the run's token value, in memory only, never printed
assert len(RUNTOKEN) >= 16 and RUNTOKEN not in LOCKTXT.encode("utf-8"), "the lock copy is not masked"
LOCK_AT = re.search(r"^started=\d{4}-\d\d-\d\dT(\d\d:\d\d:\d\d)$", LOCKTXT, re.M).group(1)
PREVREL = kv(E / "labels-130.txt")["RELEASE"]  # the release of the run before


def secs(value):  # a duration with two decimals and a decimal comma, whether a fact holds a float or a string
    return f"{float(str(value).replace(',', '.')):.2f}".replace(".", ",")
HOLD = sec(REL) - sec(LOCK_AT)
assert 0 < HOLD < 7200 and F["lock_at"] == LOCK_AT[:5] and F["at"] == REL[:5], (LOCK_AT, REL, F["lock_at"], F["at"])
C = F["counters_after"]
TL = F["items"]["tally"]
assert C[0] == RUN and F["counters_before"][0] == RUN - 1 and F["items"]["total"] == 62 and TL["IN_PROGRESS"] == 1, (C, F["items"])
D, MU, IT = F["item"]["floor"], F["item"]["mutations"], F["item"]
FLOOR, FLOOR_OLD = "/".join(str(x) for x in (D["collected"], D["passed"], D["skipped"], D["subtests"])), "/".join(str(x) for x in D["old"])
assert (D["collected"] - D["old"][0], D["passed"] - D["old"][1], D["skipped"] - D["old"][2], D["subtests"] - D["old"][3]) == (D["delta"], D["delta_passed"], D["delta_skipped"], 0), D
FPTXT = (W / "logs" / "AD-61b-fpcheck-head.out").read_text(encoding="utf-8")
FP = re.search(r"^fingerprint\s*:\s*([0-9a-f]{64})$", FPTXT, re.M).group(1)
assert "already recorded           : True" in FPTXT and FPTXT.rstrip().endswith("RESULT: APPROVED") and F["calls"]["used"] == 0
RV = json.loads((E / "review16-facts.json").read_text(encoding="utf-8"))
R32 = json.loads((E / "ra32-4-facts.json").read_text(encoding="utf-8"))
W0, W1, NW = RV["window"][0], RV["window"][-1], len(RV["runs"])
R0, R1, NR = R32["runs"][0]["run"], R32["runs"][-1]["run"], len(R32["runs"])
assert (W0, W1, NW) == (RUN - 8, RUN - 1, 8), (W0, W1, NW)  # review 16: the eight locked runs before the run that writes it
assert (R0, R1, NR) == (RUN - 31, RUN - 1, 31) and R32["window_run_writing_the_review"] == RUN and R32["window_runs_per_counter_rule"][-1] == RUN, (R0, R1, NR)  # rà 32 no. 4: 31 measured runs 100-130; the counter rule's window ends with run 131 itself
FPN = RV["fingerprint_numbers"]
FPNO = FPN[-1] if isinstance(FPN, list) else FPN
U = kv(E / "agents-usage-131.txt")
N = int(U["MAIN_TURNS"])
turns = [(n, U[f"MAIN_TURN_{n}_STARTED_UTC"], U.get(f"MAIN_TURN_{n}_LAST_UTC", "-"), int(U[f"MAIN_TURN_{n}_TOKENS"])) for n in range(1, N + 1)]
zero = [t[0] for t in turns if t[3] == 0]
assert not zero or zero == list(range(zero[0], zero[-1] + 1)), zero
assert U["RECORDS_STATUS"] == "failed" and U["READER_STATUS"] == U["TESTS_STATUS"] == U["REVIEW_STATUS"] == "completed"
rid = json.loads((T / "r131m-roles.json").read_text(encoding="utf-8"))["records"][1]
RESET = None
for raw in (Path("C:/Users/PC/.zcode/cli/log") / f"zcode-{F['day'][6:]}-{F['day'][3:5]}-{F['day'][:2]}.jsonl").read_bytes().decode("utf-8", errors="replace").split("\n"):
    if raw.strip() and rid in raw:
        ev = json.loads(raw)
        if ev.get("event") == "subagent.background.failed" and (ev.get("context") or {}).get("agentId") == rid:
            RESET = re.search(r"reset at (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", str(ev["context"].get("errorMessage"))).group(1)
assert RESET, "the reset time of the provider is not in the application log"
RESET_LOCAL = (datetime.strptime(RESET, "%Y-%m-%d %H:%M:%S") - timedelta(hours=1)).strftime("%H:%M:%S")
scan_out = (T / "r131m-scan-131.out").read_text(encoding="utf-8") if (T / "r131m-scan-131.out").exists() else ""
SCAN_START = (re.search(r"SCAN start (\d\d:\d\d:\d\d)", scan_out).group(1) if re.search(r"SCAN start (\d\d:\d\d:\d\d)", scan_out) else "?")
spot = (E / "spotcheck-131.txt").read_text(encoding="utf-8").strip().splitlines()[-1] if (E / "spotcheck-131.txt").exists() else ""
SPOT = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", spot)
scan_txt = (E / "token-scan-131.txt").read_text(encoding="utf-8") if (E / "token-scan-131.txt").exists() else ""
DONE = bool(SPOT and SPOT.group(2) == "0" and scan_txt.rstrip().endswith("SCAN clean") and (E / "labels-131.txt").exists() and (E / "agent-131-reports-sha256.txt").exists())
CH = "/".join(str(x) for x in C + [F["items"]["total"], F["items"]["done"]])
MAIN = (f"the main session {sp(U['MAIN_TOKENS'])} tokens over {N} turn(s) (the counter restarts at every turn; the first turn.started after the release of run 130 "
        f"was at {loc(U['TURN_STARTED_UTC'])} machine time" + (f"; {len(zero)} turns between {loc(turns[zero[0] - 2][2])} and {loc(turns[zero[-1]][1])} hold ZERO model requests: the scheduled arrivals the provider refused while its usage limit was reached" if zero else "")
        + f") / {U['MAIN_REQUESTS']} model requests / {U['MAIN_TOOL_CALLS']} tool calls as of {loc(U['MAIN_AS_OF_UTC'])}")
NOW = datetime.now(LOCAL).strftime("%H:%M:%S")
if DONE:
    LB = kv(E / "labels-131.txt")
    seeded = (E / "spotcheck-131-seeded.txt").read_text(encoding="utf-8").split("\n")
    RED, REFUSED = sum(1 for x in seeded if x.startswith("RED")), sum(1 for x in seeded if "refuses to plant it" in x)
    NHASH = len((E / "hashes-131.txt").read_text(encoding="utf-8").split("\n")) - 1
    aglines = [x for x in (E / "agent-131-reports-sha256.txt").read_text(encoding="utf-8").split("\n") if "evidence/AD-61/agent-131-" in x and " <- " in x]
    NNOTE = sum(1 for x in aglines if "NOTE of the main session" in x)
    NVERB = len(aglines) - NNOTE
    SCANNED = scan_txt.split("\n")[0].strip()[:150]
    OLDF = E / f"secret-scan-old-findings-{RUN}.txt"  # secret-like text in files OLDER than this run, listed by the evidence tool for the owner
    NOLD = len([x for x in OLDF.read_text(encoding="utf-8").split("\n") if " (char " in x]) if OLDF.exists() else 0
    POST = (f"Post-release DONE (memory written {NOW} on 18/12/2026): the token scan of the whole workspace is clean (started {SCAN_START}; «{SCANNED}»); the spot check on the committed record — "
            f"repaired by the main session in four exact-match patches after its author stopped — reads «{SPOT.group(0)}»; of its {RED + REFUSED} seeds {RED} go red and {REFUSED} (the no-item seed) "
            f"is refused in the item shape; "
            + (f"{NOLD} secret-like hits in files OLDER than this run (per-test lab DSNs in logs of 12/12/2026) are listed for the owner in secret-scan-old-findings-{RUN}.txt, left untouched; "
               if NOLD else "no secret-like hit outside this run's files; ")
            + f"labels-131.txt, hashes-131.txt ({NHASH} files) and the agent reports ({NVERB} verbatim files: the reports and the final messages the main session saved; {NNOTE} NOTE about the stopped records agent) are in evidence/AD-61; "
            f"the usage record is final. {MAIN}.")
else:
    POST = (f"POST-RELEASE STILL OPEN at {NOW} on 18/12/2026: the spot check on the committed record — repaired by the main session in four exact-match patches after its author stopped — "
            + (f"reads «{SPOT.group(0)}»" if SPOT else "has no result line") + "; the usage record is written; the whole-workspace token scan was still running (started "
            f"{SCAN_START}) — no «SCAN clean» yet; NOT yet run: the post driver with «after-scan» (seeds, labels-131.txt, hashes-131.txt), the agent-report copies, the state "
            f"close of tmp/r131m-state.txt, the token rescan. The next session finishes exactly these before run {RUN + 1} takes the lock; run this tool again afterwards. {MAIN}.")
REC_END, STALL_FROM, STALL_TO = U["RECORDS_ENDED_LOCAL"].split()[0], (loc(turns[zero[0] - 2][2], "%H:%M") if zero else "-"), (loc(turns[zero[-1]][1], "%H:%M") if zero else "-")
SUB = sp(U["SUBAGENT_TOKENS"])
FILES = ", ".join(f"`{p}`" for p in F["files_item"])

REPORT = []
NEW, FB = "amc-run-131-closed.md", "feedback/amc-usage-limit-stall-and-takeover.md"
CORE = f"""---
name: amc-run-131-closed
description: AMC run 131 (AD-61b) CLOSED 18/12/2026 {REL} — review 8 no. 16 and rà 32 no. 4 written at the head of the run
  (both since-counters reset), then part one of AD-61 as TESTS ONLY (three files, no product code): item commit `{ITEM}` +
  records `{HEAD}`; new floor {FLOOR}; the records agent STOPPED on the provider's usage limit and the main session took
  over its tools; what run 132 does
metadata:
  type: project
---

Run {RUN} (label `{LABEL}`, item `{ITEM_CODE}`) closed on 18/12/2026: lock {LOCK_AT} → released {REL} ({HOLD} s = {HOLD // 60} min {HOLD % 60} s), taken {F['gap']} minutes after run 130 released ({PREVREL}); the preparation without the lock ran from the arrival of {loc(U['TURN_STARTED_UTC'], '%H:%M')} with four agents and was interrupted by the provider's usage limit (below). Two commits on local `main`, both under the lock: the item `{ITEM}` (tests only: {FILES}; +{sum(a for a, d in NSI.values())} lines, nothing under `app/`, `migrations/` or `catalog/`) on the records of run 130 `{PARENT}`, then the records `{HEAD}` (ledger +{L[0]} −{L[1]}; archive +{A[0]} −{A[1]}; matrix +{MX[0]} −{MX[1]}); backup = HEAD, tree clean. The default suite ran again because the test count changed: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests passed in {secs(IT['default_seconds'])} s → NEW FLOOR {FLOOR}, measured on the tree of `{ITEM}` (before: {FLOOR_OLD} on `{D['old_head']}`; +{D['delta_passed']} passed, +{D['delta_skipped']} skipped, all from the new tests). Targeted runs: SQLite {IT['sqlite'][0]} passed {IT['sqlite'][1]} skipped ({secs(IT['sqlite_seconds'])} s), PostgreSQL lab {IT['lab'][0]} passed ({secs(IT['lab_seconds'])} s); ruff clean. Mutations on the lab: {MU['killed']} of {MU['total']} killed, {MU['controls_green']} of {MU['controls_total']} controls green (`q131_mutate.py`, in-memory changes on copies `amc_test_r131_*`: 1–2 drop the author clause, 3–4 one clock overwrite each, 5–6 the guard of the pointer step). Runtime fingerprint `{FP[:12]}`: already recorded (no. {FPNO}), no append, no migrate; model calls {F['calls']['before']}/{F['calls']['after']}. Counters {CH}; no lesson line in this run.

What the run wrote: review 8 no. 16 (window {W0}–{W1}: {NW} locked runs, all with progress, no failed and no lockless run in between) as a block in archive part A on review 15, and rà 32 no. 4 ({NR} measured runs {R0}–{R1}, all with progress — the counter rule's window ends with run {RUN} itself) in ledger section 9 right after the third block; both since-counters are 0 now — review 17 opens at the head of run {RUN + 8}, the next rà 32 at run {RUN + 32}. Part one of AD-61 by fields 8, 10 and 11 of its sheet: {IT['new_functions']} test functions pinning the author clause of the two pointer triggers (`sow_pointer`, `influence_item_step`) and the clock overwrite of the incident trigger (`support_incident_transition`) — each red on a weakened copy and green on the real code; {IT['matrix_rows']} matrix rows with run and commit. The tests pin behaviour that already held: no defect was found, nothing was fixed.

The records agent STOPPED at {REC_END} (machine time) on «{U['RECORDS_ERROR']}» (HTTP 429, not retried) after {sp(U['RECORDS_TOKENS'])} tokens, {U['RECORDS_REQUESTS_STARTED']} model requests started and {U['RECORDS_TOOL_USES']} tool calls — before it could rehearse its closing and post-release tools; it was NOT resumed. The main session stalled too (the provider refused its requests until the reset at {RESET_LOCAL}; its announced reset time {RESET} is on the provider's clock, one hour ahead). The main session took the tools over: read in full, patched by exact match (`tmp/r131m_fix_r131.py`, `-b.py`, `-c.py`, `r131m_fix_d.py`, `r131m_fix_c.py` — anchors and assertions on the REAL ledger, the order of the matrix rows after the records write, the facts keys, the records message), rehearsed on a scratch clone with the REAL logs of the run (the item shape and the no-item shape end to end through the guard and the records commit; six red paths including a protected section changed; the REAL preview read span by span; the lock test in a sandbox), then ran the lock phase alone in {HOLD} s with no subagent. None of the faults reached the repository.

**Why:** the next arrival must not redo run {RUN} and must start from its real state: AD-61 is IN_PROGRESS with part one tested, parts two to five not written.

**How to apply:** run {RUN + 1} takes the lock with `AD-61` for part two (audit events of one tenant not visible to another; T-06) by the sheet — tests first, red on a weakened copy, green on SQLite and the PostgreSQL lab, one matrix row with run and commit, ruff, the default suite when the test count changes; a real defect goes to ledger section 11 and a separate change; no review at its head (review 17 at run {RUN + 8}, rà 32 at run {RUN + 32}); parts that wait for the owner (G-9 for the breadth of the line-3 sweep; the caller-set times question; «từ chối phải có ghi chú») are recorded as waiting, never decided. Take the lock only with no agent running and far from a quota boundary ([[amc-usage-limit-stall-and-takeover]]). Tools of run {RUN} in `$W/tmp`: records agent (repaired): `r131.py`, `r131_c.sh`, `r131_review_text.py`, `r131_messages.py`, `r131_matrix.py`, `r131_item_message.py`, `q131_mutate.py`, `r131_a.sh` … `r131_default.sh`, `r131_spotcheck.py`, `r131_evidence.py`; main session: `r131m_lock.sh` (HEAD0={PARENT}, FLOOR={D['old_head']}), `r131m_wait.sh`, `r131m_release.sh`, `r131m_rehearse.sh` + `r131m_rehearse_seed.py`, `r131m_rehearse_tamper.py`, `r131m_locktest.sh`, `r131m_post.py`, `r131m_usage.sh`, `r131m_usage_evidence.py`, `r131m_evidence_agents.py`, `r131m_ev_rehearse.sh`, `r131m_state_close.py`, this tool; run book `tmp/r131m-runbook2.txt`. Related: [[amc-run-130-closed]], [[amc-project-location-and-env-caveats]], [[feedback/amc-rehearse-before-lock]], [[feedback/amc-review-records-tools-in-parallel]], [[derive-counters-and-silent-checks]], [[never-hand-transcribe-hashes]].

Post-release and main-session usage: {POST}
"""
MARK = "\nPost-release and main-session usage: "
target = M / NEW
if target.exists():
    # the application's own memory writer may add to or rewrap a file after it was written: the tool replaces ONLY the paragraph it
    # owns (from the marker to the next blank line) and asserts nothing about the rest of the file
    old = target.read_bytes().decode("utf-8")
    tail = CORE.split(MARK, 1)[1].rstrip("\n")
    if MARK in old:
        before, rest = old.split(MARK, 1)
        after = rest.split("\n\n", 1)[1] if "\n\n" in rest else ""
        new = before + MARK + tail + ("\n\n" + after if after else "") + "\n"
        REPORT.append(f"{NEW}: the post-release paragraph replaced ({'DONE' if DONE else 'STILL OPEN'})")
    else:
        new = old.rstrip("\n") + "\n" + MARK + tail + "\n"
        REPORT.append(f"{NEW}: the post-release paragraph appended ({'DONE' if DONE else 'STILL OPEN'})")
    target.write_bytes(new.encode("utf-8"))
else:
    target.write_bytes(CORE.encode("utf-8"))
    REPORT.append(f"written {NEW}")
gone = M / "amc-run-131-in-progress.md"
if gone.exists():
    gone.unlink()
    REPORT.append("removed amc-run-131-in-progress.md (it said IN PREPARATION)")
else:
    REPORT.append("amc-run-131-in-progress.md already gone")

FBTEXT = f"""---
name: amc-usage-limit-stall-and-takeover
description: AMC — the model provider's 5-hour usage limit can stop a subagent AND stall the main session mid-turn (run 131);
  never hold the lock near a quota boundary; a stopped agent is not resumed — the main session takes over its tools by reading
  them in full, patching by exact match and rehearsing with REAL logs, the post-release tools included
metadata:
  type: feedback
---

Run 131 (18/12/2026). The records-tools agent stopped at {REC_END} (machine time) on «{U['RECORDS_ERROR']}» (HTTP 429, not retried) after {sp(U['RECORDS_TOKENS'])} tokens and {U['RECORDS_REQUESTS_STARTED']} model requests — before it could rehearse its closing, spot-check and evidence tools. The main session stalled too: {len(zero) or 'no'} scheduled arrivals between {STALL_FROM} and {STALL_TO} opened turns with ZERO model requests (the provider refused them) until the reset at {RESET_LOCAL}; the reset time the provider announces ({RESET}) is on ITS clock, one hour ahead of the machine (+07:00). No lock was held, so no limit was breached. The run's four agents spent {SUB} tokens (the cached input tokens counted); the records agent alone {sp(U['RECORDS_TOKENS'])}.

**Why:** the lock has a hard limit of two hours and nothing progresses while the quota is exhausted; a run that takes the lock with a large agent still running, or near the end of a 5-hour window, can lose its lock phase altogether. An agent that writes many tools and then rehearses them is the most expensive one and the one most likely to die before its rehearsal.

**How to apply:**
- Read the stall for what it is: turns with zero model requests right after a «Usage limit reached» failure are the quota, not a fault of the run. Do not retry agents, do not take the lock; wait for the reset (the provider's time minus one hour), then continue in the main session.
- Take the lock only with no agent running and far from a quota boundary. When a records agent is still working late in the preparation, finish the lock phase WITHOUT it rather than wait: the main session's own scripts ran the lock phase of run 131 in {HOLD} s with no subagent.
- Do NOT resume a stopped agent whose context is huge (it would burn the quota again and may stop a second time). Take over instead: read every tool it left IN FULL; list each against what the real workspace holds (facts keys, row shapes of the REAL ledger rows, regexes run on the real rows, the order of the steps); patch only by exact match with a file-based patch script (one old string, found exactly once, compile-checked); rehearse on a scratch clone with the REAL logs of the run — both shapes end to end through the guard and the records commit, and every red path.
- A tool's document part is unproven until a dry run on real documents runs. Anchor and assertion faults on the real ledger were found by check scripts before any dry run; faults of the written document itself (a block in the wrong order, a carried clause cut off, an unfilled placeholder in the no-item segment) only at the first dry run and in the preview — so the REAL preview is read span by span, not only the lint's «problems 0».
- Post-release tools of a stopped agent get the same treatment on a TEMPORARY W that holds copies of the real facts, logs and evidence, never straight on the real W. Measured on run 131's spot check: it read constants computed BEFORE its seed, judged «plantable» after writing its fault (a seed would have corrupted the real mutation log), planted two seeds in the wrong document; four of its eleven seeds turned no check red on the real workspace and six red lines of its first real run were all tool faults. After the repair every seed bites; the mutation log's hash is compared before and after. Rules: judge each seed on the ORIGINAL text first, let the checks read the SEEDED text, put the original bytes of any real log back at exit, and read WHICH check went red and why.
- A «RED» seed result can be an artifact: in a crashed rehearsal the seeds «went red» because the tool itself crashed.
- The evidence tool carried the item commit as HEAD, a typed previous floor, a mid-run usage snapshot presented as final, the stopped agent listed as if it had finished, the hashes file off its own list and three different file counts — an evidence tool writes documents too; rehearse it and read what it wrote.
- Final numbers of an agent come from the application's records. A failed agent has no completion event and no totals in its metadata: its tokens are the cumulative counter at its last completed request (the counter the completion event of a finished agent carries — assert that equality for every finished agent), its requests and tool uses are the counts it started (`tmp/r131m_usage_evidence.py`: keys `<ROLE>_STATUS`, `_ENDED_LOCAL`, `_ERROR`, `_REQUESTS_STARTED/_COMPLETED/_FAILED`). Never print a failed agent's raw error text: it ends with a bracketed id.

Related: [[feedback/amc-schedule-arrivals-stall-a-running-turn]], [[feedback/amc-review-records-tools-in-parallel]], [[feedback/amc-rehearse-before-lock]], [[amc-run-131-closed]].
"""
fb = M / FB
fb.parent.mkdir(parents=True, exist_ok=True)
if fb.exists():
    REPORT.append(f"kept {FB} (the application's memory writer may have added to it)")
else:
    fb.write_bytes(FBTEXT.encode("utf-8"))
    REPORT.append(f"written {FB}")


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


# ---- MEMORY.md
path = M / "MEMORY.md"
text, crlf = load(path)
lines = text.split("\n")
INDEX = (f"- [AMC run 131 closed]({NEW}) — run 131 (AD-61b) CLOSED 18/12/2026 {REL} (lock {HOLD} s): review 8 no. 16 + rà 32 no. 4 written at the head (both since-counters 0; "
         f"review 17 at run {RUN + 8}, rà 32 at run {RUN + 32}), then part one of AD-61 as TESTS ONLY (three files, no product code; mutations {MU['killed']}/{MU['total']}, controls "
         f"{MU['controls_green']}/{MU['controls_total']}); commits `{ITEM}` (item) + `{HEAD}` (records); default suite re-run → NEW floor {FLOOR} on `{ITEM}`; counters {CH}; "
         f"the records agent STOPPED on the provider's usage limit — the main session took over its tools; next run {RUN + 1} = part two (audit events between tenants, T-06); detail in the file")
FBINDEX = ("- [AMC: usage-limit stall and takeover of a stopped agent](feedback/amc-usage-limit-stall-and-takeover.md) — the provider's 5-hour usage limit can stop a subagent AND stall the main session "
           "mid-turn (run 131: turns with zero model requests; provider clock one hour ahead); never hold the lock near a quota boundary; a stopped agent is not resumed — read its tools in full, patch by exact "
           "match, rehearse with REAL logs, the post-release tools on a temporary W")
i_old = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 131 in progress](amc-run-131-in-progress.md) — ")]
i_new = [i for i, l in enumerate(lines) if l.startswith(f"- [AMC run 131 closed]({NEW}) — ")]
if i_old:
    assert len(i_old) == 1 and not i_new, (i_old, i_new)
    lines[i_old[0]] = INDEX
    REPORT.append("MEMORY.md: the in-progress line of run 131 replaced by the closed line")
elif not i_new:
    lines.insert(line_once("\n".join(lines), "- [AMC run 130 closed](amc-run-130-closed.md) — ", "MEMORY run-130 index line"), INDEX)
    REPORT.append("MEMORY.md: closed index line of run 131 inserted above run 130")
else:
    REPORT.append("MEMORY.md: closed index line of run 131 kept as it stands")
i_new = line_once(text="\n".join(lines), prefix=f"- [AMC run 131 closed]({NEW}) — ", name="MEMORY run-131 closed line")
lines = "\n".join(lines).split("\n")
if not any(l.startswith("- [AMC: usage-limit stall and takeover of a stopped agent](") for l in lines):
    lines.insert(i_new + 1, FBINDEX)
    REPORT.append("MEMORY.md: feedback index line inserted")
else:
    REPORT.append("MEMORY.md: feedback index line kept as it stands")
text, done = once("\n".join(lines), "state after run 130 is in the file", "state after run 131 is in the file", "MEMORY location line")
REPORT.append(f"MEMORY.md: {'edited' if done else 'kept'} the location line")
save(path, text, crlf)

# ---- the location note
path = M / "amc-project-location-and-env-caveats.md"
text, crlf = load(path)
lines = text.split("\n")
OLDHEAD = "- Current state after run 130 (18/12/2026 11:20:34): HEAD `88b5a33`, tree clean, backup = HEAD; run 130"
NEWHEAD = (f"- Current state after run 131 (18/12/2026 {REL}): HEAD `{HEAD}` (the records commit) on the item commit `{ITEM}`, tree clean, backup = HEAD; run 131 (AD-61b) is closed — "
           f"lock {LOCK_AT} → released {REL} ({HOLD} s); two commits: the item `{ITEM}` (part one of AD-61 as TESTS ONLY: {FILES}; no product code) on the records of run 130 `{PARENT}`, "
           f"then the records `{HEAD}` (ledger +{L[0]} −{L[1]}; archive +{A[0]} −{A[1]}; matrix +{MX[0]} −{MX[1]}); review 8 no. 16 (window {W0}–{W1}) and rà 32 no. 4 (runs {R0}–{R1}) are WRITTEN: "
           f"both since-counters are 0 now — review 17 opens at the head of run {RUN + 8}, the next rà 32 at run {RUN + 32}; NEW FLOOR {FLOOR} measured on the tree of `{ITEM}` (the default suite "
           f"re-run: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests; before: {FLOOR_OLD} on `{D['old_head']}`); targeted: SQLite {IT['sqlite'][0]} passed {IT['sqlite'][1]} skipped, "
           f"lab {IT['lab'][0]} passed; mutations {MU['killed']}/{MU['total']}, controls {MU['controls_green']}/{MU['controls_total']}; fingerprint `{FP[:12]}` already recorded (no. {FPNO}), "
           f"no append, no migrate, no model call; counters {CH}; items: DONE {TL['DONE']}, OPEN {TL['OPEN']}, IN_PROGRESS 1 = AD-61 (parts two to five not written), BLOCKED-OWNER {TL['BLOCKED-OWNER']}; "
           f"next: run {RUN + 1} takes the lock with `AD-61` for part two (audit events of one tenant not visible to another; T-06) by the sheet — tests first, red on a weakened copy, green on SQLite and the lab, "
           f"one matrix row with run and commit, ruff, the default suite when the test count changes; no review at its head; the owner's open decisions: G-9 (breadth of the line-3 sweep = part five), G-10, "
           f"«từ chối phải có ghi chú», the caller-set times of T-03; the records agent of run 131 STOPPED on the provider's usage limit and the main session took over its tools — take the lock only "
           f"with no agent running and far from a quota boundary ([[amc-usage-limit-stall-and-takeover]]); rehearsal clones and folders under tmp wait for the owner's OK to be removed; the state, hazards, "
           f"closing models and per-run history are in the note (the run-130 to run-122 bullets are kept below as superseded); details of run 131 in [[amc-run-131-closed]].")
if any(l.startswith("- Current state after run 131 (") for l in lines):
    line_once(text, "- Current state after run 131 (", "location: the run-131 state bullet")
    REPORT.append("location: the run-131 state bullet is already there (kept as it stands)")
else:
    i = line_once(text, OLDHEAD, "location: the run-130 state bullet")
    lines[i] = lines[i].replace(OLDHEAD, "- Superseded state bullet after run 130 (18/12/2026 11:20:34): HEAD `88b5a33`, tree clean; run 130", 1)
    assert lines[i].startswith("- Superseded state bullet after run 130 (18/12/2026 11:20:34): HEAD `88b5a33`, tree clean; run 130")
    lines.insert(i, NEWHEAD)
    REPORT.append("location: run-131 state bullet inserted; run-130 bullet demoted to «Superseded»")
save(path, "\n".join(lines), crlf)


def append(name, paragraph, before_related=False):
    path = M / name
    text, crlf = load(path)
    head = paragraph.strip().split("\n")[0][:60]
    if head in text:  # the application's memory writer may have rewrapped the file: the first 60 characters identify the paragraph
        REPORT.append(f"{name}: kept (paragraph already there)")
        return
    if before_related:
        hits = [i for i, l in enumerate(text.split("\n")) if l.startswith("Related: [[")]
        assert len(hits) == 1, (name, len(hits))
        lines = text.split("\n")
        lines[hits[0]:hits[0]] = paragraph.strip().split("\n") + [""]
        text = "\n".join(lines)
    else:
        text = text.rstrip("\n") + "\n\n" + paragraph.strip() + "\n"
    save(path, text, crlf)
    REPORT.append(f"{name}: {'inserted' if before_related else 'appended'} «{head}…»")


append("feedback/amc-review-records-tools-in-parallel.md", f"""Run 131 (18/12/2026): a records agent can STOP before its rehearsal (the provider's usage limit, at {REC_END}). Its item-phase tools had been rehearsed by the agent; its closing and post-release tools had not — the main session took them over: read in full, patched by exact match, rehearsed on a scratch clone with the REAL logs (both shapes, every red path, the REAL preview read span by span); after the release the spot check and the evidence tool again, on a temporary W holding copies of the real facts and logs. An agent's «green rehearsal» report is not the proof of its post-release tools. See [[amc-usage-limit-stall-and-takeover]].""", before_related=True)
append("feedback/amc-schedule-arrivals-stall-a-running-turn.md", f"""Run 131 (18/12/2026): a second way a turn stalls — the model provider's 5-hour usage limit. The records agent stopped on it at {REC_END}; {len(zero)} arrivals between {STALL_FROM} and {STALL_TO} opened turns with ZERO model requests until the reset at {RESET_LOCAL} (the provider announces {RESET} on its own clock, one hour ahead). Nothing could progress in between; no lock was held, so no limit was breached. See [[amc-usage-limit-stall-and-takeover]].""")
append("feedback/amc-rehearse-before-lock.md", f"""Run 131 (18/12/2026), a run with two reviews and a tests-only item, lock {HOLD} s: the own rehearsal seeded the REAL logs of the pre-lock run into the scratch workspace (`tmp/r131m_rehearse.sh <case> <n>`: green-item, green-noitem, red-marker, red-dirty, red-wronghead, red-mutresult, red-nomutlines, red-protected) — typed placeholder logs had hidden faults of the real log format. Seeds that must end RED are judged on the ORIGINAL text first and the checks read the SEEDED text; a seed that writes into a real log puts the original bytes back at exit (the caller compares the hash). Post-release tools are rehearsed on a temporary W with copies of the real facts, logs and evidence (`tmp/r131m_ev_rehearse.sh <n>`), never straight on the real W. See [[amc-usage-limit-stall-and-takeover]].""")
print("\n".join(REPORT))
print(f"memory patch of run 131 applied to {M} | post-release {'DONE' if DONE else 'STILL OPEN'} | hold {HOLD} s | floor {FLOOR} | commits {ITEM} + {HEAD}")
