"""Run 132 (main session): the memory files of run 132, written from the evidence files and Git (never a number typed).
  main <memory dir> <W> <repo> <HEAD7>   after the release: writes amc-run-132-closed.md, removes amc-run-132-in-progress.md,
                                         replaces its index line in MEMORY.md, moves the location note's «Current state» bullet
                                         (the run-131 bullet becomes a superseded one) and appends the run-132 paragraph to
                                         feedback/amc-rehearse-before-lock.md. Refuses to run twice.
  done <memory dir> <W> <HEAD7>          after the post-release steps: appends the «Post-release and main-session usage»
                                         paragraph to the closed note (once). The scan result is read, never assumed.
The application's own memory writer may rewrap these files afterwards: this tool replaces only its own lines/paragraphs by
exact match and never asserts byte equality of a whole file.
Usage: r132m_memory.py main|done <memory dir> <W> <repo> <HEAD7>"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

MODE = sys.argv[1]
MEM = Path(sys.argv[2])
W, REPO, HEAD = Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5].strip()
assert MODE in ("main", "done") and len(HEAD) == 7 and all(c in "0123456789abcdef" for c in HEAD), (MODE, HEAD)
E = W / "evidence" / "AD-61"
LOCAL = timezone(timedelta(hours=7))
NOW = datetime.now(LOCAL).strftime("%H:%M:%S")


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout


def kv(path):
    return dict(line.split("=", 1) for line in path.read_bytes().decode("utf-8").split("\n\n")[0].split("\n") if "=" in line)


def sp(n):  # thousands with a space
    return f"{int(n):,}".replace(",", " ")


# written right after the release: the lock time from the masked lock copy, the release time from the release log, every other figure
# from the closing facts and Git; the labels of the evidence tool are read only to cross-check when they already exist
facts = json.loads((E / "closing-facts-132.json").read_text(encoding="utf-8"))
HI = facts["shape"] == "item" and facts["has_item"]
HEAD7 = git("rev-parse", "--short", "HEAD").strip()
assert HEAD7 == HEAD and not git("status", "--porcelain").strip(), "the repo is not clean at HEAD"
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-61 run 132 records:"), "HEAD is not the records commit of run 132"
assert git("rev-parse", "--short", "HEAD^").strip() == facts["head"] and facts["prev"] == "cef150e", (git("rev-parse", "--short", "HEAD^").strip(), facts["head"])
assert (facts["head"] != "cef150e") == HI, (facts["head"], HI)
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-61c-lock.txt").read_text(encoding="utf-8"))
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", (W / "logs" / "AD-61c-release.log").read_text(encoding="utf-8"))
assert lk and rel, (bool(lk), bool(rel))


def secs(h):
    h, m, s = (int(x) for x in h.split(":"))
    return h * 3600 + m * 60 + s


HOLD = secs(rel.group(1)) - secs(lk.group(2))
if (E / "labels-132.txt").exists():  # the evidence tool has run: its labels must say the same
    labels = kv(E / "labels-132.txt")
    assert labels["RUN"] == "132" and labels["LABEL"] == "AD-61c" and labels["HEAD"] == HEAD == labels["RECORDS_COMMIT"], (labels.get("RUN"), labels.get("LABEL"), HEAD)
    assert labels["LOCK_STARTED"] == f"{lk.group(1)}T{lk.group(2)}" and labels["RELEASE"] == rel.group(1) and int(labels["HOLD_SECONDS"]) == HOLD, labels
DAY = f"{lk.group(1)[8:10]}/{lk.group(1)[5:7]}/{lk.group(1)[:4]}"
assert DAY == "18/12/2026", DAY
LOCK, REL = lk.group(2)[:5], rel.group(1)
RELH = REL[:5]
preview = (W / "tmp" / "r132_preview.txt").read_text(encoding="utf-8").split("\n")[0]
M = re.search(r"ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d)", preview)
assert M and M.group(4) == "0" and M.group(3) == "0", preview[:120]
LEDN, ARCN = M.group(1), M.group(2)
C = facts["counters_after"]
I = facts["items"]
CT = f"{C[0]}/{C[1]}/{C[2]}/{C[3]}/{C[4]}/{C[5]}/{I['total']}/{I['done']}"
assert C[0] == 132 and C[1] == 130 and C[2] == 2 and C[4] == C[5] == 1 and (I["total"], I["done"]) == (62, 26), (C, I["total"], I["done"])
assert facts["next_review_run"] == 139 and facts["next_r32"] == 163
R = facts["reader"]
RP = facts["repairs"]
HD = facts["read"]
assert RP["count"] == 3
CODE = facts["head"]
if HI:
    D, MU, FL = facts["item"], facts["item"]["mutations"], facts["item"]["floor"]
    assert (MU["killed"], MU["total"], MU["controls_green"], MU["controls_total"], D["matrix_rows"], D["new_functions"]) == (3, 3, 2, 2, 2, 2), (MU, D["matrix_rows"], D["new_functions"])
    assert FL["old"] == [1325, 801, 524, 43] and FL["old_head"] == "45abeb3" and (FL["delta_passed"], FL["delta_skipped"]) == (2, 2), FL
    num_i = git("show", "--numstat", "--format=", CODE).strip().split("\t")
    num_r = [n.split("\t") for n in git("show", "--numstat", "--format=", HEAD).strip().split("\n")]
    assert len(num_i) == 3 and num_i[2] == "tests/test_support_desk.py" and num_i[1] == "0", num_i
    mat = [n for n in num_r if n[2] == "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"]
    assert len(mat) == 1 and mat[0][1] == "0", num_r
    ITEM = (f"Two commits on local `main`, both under the lock: the item `{CODE}` (tests only: `tests/test_support_desk.py`, +{num_i[0]} lines, {D['new_functions']} test functions added to the file that "
            f"already existed; nothing under `app/`, `migrations/` or `catalog/`) on the records of run 131 `cef150e`, then the records `{HEAD}` (ledger {LEDN} new or changed rows; archive +{ARCN}; matrix "
            f"+{mat[0][0]} −{mat[0][1]}); backup = HEAD, tree clean. Targeted runs: SQLite {D['sqlite'][0]} passed {D['sqlite'][1]} skipped ({D['sqlite_seconds']} s), PostgreSQL lab {D['lab'][0]} passed "
            f"({D['lab_seconds']} s); ruff clean. Mutations on the lab: {MU['killed']} of {MU['total']} killed, {MU['controls_green']} of {MU['controls_total']} controls green (`q132_mutate.py`: the row policy "
            f"`audit_read` accepting every row; the policy dropped — caught by the control; the listing route without its tenant filter — killed on the SQLite arm, alive on the lab arm because the policy "
            f"hides the rows: stated, not counted). The default suite moved the floor to {FL['collected']}/{FL['passed']}/{FL['skipped']}/{FL['subtests']} ({D['default_seconds']} s; before: 1325/801/524/43 on "
            f"`45abeb3`; +{FL['delta_passed']} passed, +{FL['delta_skipped']} skipped, all from the new tests), measured on the tree of `{CODE}`. Matrix: {D['matrix_rows']} rows of requirement line 8 "
            f"«{facts['requirement']}» with run and commit. ")
    FLOORS = f"floor {FL['collected']}/{FL['passed']}/{FL['skipped']}/{FL['subtests']} measured on the tree of `{CODE}` (before: 1325/801/524/43 on `45abeb3`)"
    SHORT = f"run 132 (AD-61c: part two of AD-61, audit events between tenants) CLOSED 18/12/2026 {REL} (lock {HOLD} s): item `{CODE}` (two test functions in `tests/test_support_desk.py`, tests only) + records `{HEAD}`; mutations {MU['killed']}/{MU['total']}, controls {MU['controls_green']}/{MU['controls_total']}; NEW floor {FL['collected']}/{FL['passed']}/{FL['skipped']}/{FL['subtests']} on `{CODE}`; counters {CT}; three stale sentences repaired after the ledger reader's report, one finding recorded; next run 133 = part three (error-response bodies of the four module routes, T-06); detail in the file"
    STATE1 = (f"- Current state after run 132 ({DAY} {REL}): HEAD `{HEAD}` (the records commit) on the item commit `{CODE}`, tree clean, backup = HEAD; run 132 (AD-61c) is closed — lock {LOCK} → released {REL} ({HOLD} s); "
              f"two commits: the item `{CODE}` (part two of AD-61 as TESTS ONLY: {D['new_functions']} test functions added to `tests/test_support_desk.py`; no product code) on the records of run 131 `cef150e`, "
              f"then the records `{HEAD}` (ledger {LEDN} new or changed rows; archive +{ARCN}; matrix +{mat[0][0]}; no lesson); {FLOORS}; counters {CT}; ")
    DESC = (f"AMC run 132 (AD-61c) CLOSED 18/12/2026 {REL} — part two of AD-61 as TESTS ONLY (two test functions added to the existing tests/test_support_desk.py, no product code): item commit `{CODE}` + "
            f"records `{HEAD}`; new floor {FL['collected']}/{FL['passed']}/{FL['skipped']}/{FL['subtests']}; three stale ledger sentences repaired after the ledger reader's report; what run 133 does")
else:
    ITEM = (f"One commit on local `main`, under the lock: the records `{HEAD}` (ledger {LEDN} new or changed rows; archive +{ARCN}); no item commit: the tests of part two were not ready when the lock "
            f"was taken, part two moves to run 133; no test run, no fingerprint append, no migrate; backup = HEAD, tree clean. ")
    FLOORS = "floor 1325/801/524/43 kept (measured on `45abeb3`)"
    SHORT = (f"run 132 (AD-61c: part two of AD-61) CLOSED 18/12/2026 {REL} (lock {HOLD} s): records `{HEAD}` only — no item commit, part two moves to run 133; floor 1325/801/524/43 kept; counters {CT}; "
             f"three stale sentences repaired after the ledger reader's report, one finding recorded; detail in the file")
    STATE1 = (f"- Current state after run 132 ({DAY} {REL}): HEAD `{HEAD}`, tree clean, backup = HEAD; run 132 (AD-61c) is closed — lock {LOCK} → released {REL} ({HOLD} s); one commit, the records `{HEAD}`, on the "
              f"records of run 131 `cef150e`; no item commit (part two moves to run 133); {FLOORS}; counters {CT}; ")
    DESC = f"AMC run 132 (AD-61c) CLOSED 18/12/2026 {REL} — records only: the tests of part two of AD-61 were not ready when the lock was taken (part two moves to run 133); three stale ledger sentences repaired after the ledger reader's report; records `{HEAD}`"
HEADLINE = (f"Run 132 (label `AD-61c`, item `AD-61`) closed on {DAY}: lock {LOCK} → released {REL} ({HOLD} s = {HOLD // 60} min {HOLD % 60} s), taken {facts['gap']} minutes after run 131 released "
            f"({facts['prev_release']}). One subagent only (a read-only ledger reader, started before the lock; the tests, the mutation proofs and every tool of the lock phase are the main session's own work: "
            f"one model, one session). {ITEM}Runtime fingerprint `8102935b98cf`: already recorded (no. 223), no append, no migrate; model calls {facts['calls']['before']}/{facts['calls']['after']}. Counters {CT}; no lesson line in this run.")
assert facts["calls"]["before"] == facts["calls"]["after"] == 0
READPARA = (f"Why the tests stand in the file of the first module: the reader of the negative-test matrix (tests/test_threat_model_stage3.py, in every default suite) accepts a test only in the four module "
            "files; a first version in a file of its own (`tests/test_audit_tenant_isolation.py`, scratch commit `909dc22`) could not be led to from the matrix and was moved before the lock. The requirement "
            "line is 8 (where the matrix had already put the audit-listing test of AD-05), not 3. " if HI else "") + (
    f"What the run wrote besides: no review at the head (review 17 opens at the head of run {facts['next_review_run']}, the fifth rà 32 at run {facts['next_r32']}; both since-counters count this run). "
    f"The reader read the ledger in full ({R['lines']} lines, {sp(R['tokens'])} tokens, {R['tools']} tool uses) before the lock and found no owner request to stop or pause; it named the standing «not do» "
    f"instructions of the owner (no push, protected documents, frozen sources, the read-only checkout). {RP['count'] if False else 'Three'} stale sentences it found were repaired in the records commit by "
    "exact-match swaps with every number read from the ledger: the last sentence of «Việc kế» («AD-61 xếp sau nhóm đó…»), the status cell of the SAA-05 risk row (AD-59 «còn mở» after its closing at run "
    f"{HD['ad59_closed_run']}) and the PostgreSQL sentence of the Docker risk row (the full suite was re-run at run {HD['pg_rerun_run']}). One new finding (a difference of {HD['hold_gap']} minutes between two sums of "
    f"lock minutes in a committed review block: {HD['hold_total']} − {HD['hold_progressive']} against {HD['hold_idle_minutes']} for run {HD['hold_idle_run']}) is recorded in «Lượt trước», not repaired; the one new "
    "report of run 131 (two counting conventions of the review window) moved into the standing list.")
NEXT = (f"**How to apply:** run 133 takes the lock with `AD-61` for part three (the error-response bodies of the routes of the four modules; T-06, low) by the sheet — tests first, red on a weakened copy, "
        "green on SQLite and the PostgreSQL lab; the tests must stand in one of the four module files for the matrix reader of AD-19 (check the requirement line the matrix gives the error-body tests of AD-05 "
        "before choosing a label); matrix rows with run and commit; ruff; the default suite when the test count changes; no review at its head (review 17 at run 139, rà 32 at run 163); part five waits for the "
        "owner's G-9; parts that wait for the owner are recorded as waiting, never decided. Take the lock only with no agent running and far from a quota boundary ([[amc-usage-limit-stall-and-takeover]]). "
        "Tools of run 132 in `$W/tmp`: `r132.py`, `r132_texts_fill.py`, `r132_messages.py`, `r132_matrix.py`, `r132_item_message.py`, `r132_a.sh` … `r132_default.sh`, `q132_mutate.py` + `r132mut.py`, "
        "`r132_spotcheck.py`, `r132_evidence.py`; main session: `r132m_lock.sh` (HEAD0=cef150e, FLOOR=45abeb3), `r132m_release.sh`, `r132_rehearse.sh` + `r132_rehearse_setup.py`, `r132_red.sh`, "
        "`r132m_spot_rehearse.sh`, `r132m_post_rehearse.sh`, `r132m_locktest.sh`, `r132m_post.py`, `r132m_usage.sh`, `r132m_usage_evidence.py`, `r132m_evidence_agents.py`, `r132m_state_close.py`, this tool. "
        "Related: [[amc-run-131-closed]], [[amc-project-location-and-env-caveats]], [[feedback/amc-rehearse-before-lock]], [[feedback/amc-texts-filler-and-reader-findings]], [[never-hand-transcribe-hashes]].")
CLOSED = MEM / "amc-run-132-closed.md"
OPEN = MEM / "amc-run-132-in-progress.md"
INDEX = MEM / "MEMORY.md"
LOC = MEM / "amc-project-location-and-env-caveats.md"
FEEDB = MEM / "feedback" / "amc-rehearse-before-lock.md"


def rd(p):
    return p.read_bytes().decode("utf-8")


def wr(p, text, crlf):
    p.write_bytes(("\r\n" if crlf else "\n").join(text.replace("\r\n", "\n").split("\n")).encode("utf-8"))


STATE_REST = (f"AD-61 is IN_PROGRESS: parts one and two tested, part three (error-response bodies of the four module routes) at run 133, part four after it, part five waits for the owner's G-9 — tests first, "
              "red on a weakened copy, green on SQLite and the lab, matrix rows (the reader of the matrix accepts the four module files only) with run and commit, ruff, the default suite when the test count "
              "changes; no review at its head (review 17 at run 139, the fifth rà 32 at run 163); the owner's open decisions: G-9, G-10, «từ chối phải có ghi chú», the caller-set times of T-03; take the lock "
              "only with no agent running and far from a quota boundary ([[amc-usage-limit-stall-and-takeover]]); rehearsal clones and folders under tmp wait for the owner's OK to be removed; the state, hazards, "
              "closing models and per-run history are in the note (the run-131 to run-122 bullets are kept below as superseded); details of run 132 in [[amc-run-132-closed]].") if HI else (
    "AD-61 is IN_PROGRESS: part one tested, part two (audit events of one tenant not visible to another) at run 133, parts three to five not written; no review at the head of run 133 (review 17 at run 139, the "
    "fifth rà 32 at run 163); take the lock only with no agent running and far from a quota boundary ([[amc-usage-limit-stall-and-takeover]]); details of run 132 in [[amc-run-132-closed]].")
FEEDPARA = (
    "Run 132 (18/12/2026), a tests-and-mutations run prepared by the main session alone (one read-only ledger reader): the first full rehearsal of the POST-release tools — run before the lock, on the rehearsal "
    "workspace of the lock phase with a snapshot of the evidence folder taken before the evidence tool — showed three faults of a spot check that had been written while the reader ran and never re-read (a "
    "sentence-initial capital after a swapped span: «phần hai …» checked where the row says «Phần một …»; a second operand without the f-prefix, so `{CODE}` stayed literal and the count was 0; a number the "
    "sheet writes in WORDS checked as digits) and a no-item branch of the evidence tool that had never run (two unconditional reads of item-only files). **How to apply:** the post-release tools belong to the "
    "chain rehearsed before the lock, in BOTH shapes, with the driver itself (`r132m_post.py` on a temporary W), not only its parts; print every sub-condition of a red check before deciding whether the text or "
    "the check is wrong (a debug copy found all three in four minutes). A reader's final report is copied byte-exact from the application's output file (`agents/<session>/<agent>/output.txt`), never retyped "
    "from the notification; a reader may word the stop-request sentence differently from the brief (it named the owner's standing «not do» instructions): the closing asserts the semantic facts and the ledger "
    "text carries the reader's nuance. The part of «Lượt trước» before «Chỉ báo, chưa sửa» is rewritten every run: a «mới báo» item of the run before is carried into the standing list by an exact-match swap, "
    "or it is lost. Also: the first test file of a new AD-61 part was a file of its own — the matrix reader of AD-19 accepts the four module files only (it runs in every default suite): check "
    "`tests/test_threat_model_stage3.py` BEFORE writing tests that a matrix row must lead to.")

if MODE == "main":
    assert OPEN.exists() and not CLOSED.exists(), (OPEN.exists(), CLOSED.exists())
    note = (f"---\nname: amc-run-132-closed\ndescription: {DESC}\nmetadata:\n  type: project\n---\n\n{HEADLINE}\n\n{READPARA}\n\n"
            f"**Why:** the next arrival must not redo run 132 and must start from its real state: AD-61 is IN_PROGRESS with "
            + ("parts one and two tested, parts three to five not written." if HI else "part one tested, parts two to five not written.") + f"\n\n{NEXT}\n")
    CLOSED.write_text(note, encoding="utf-8", newline="\n")
    OPEN.unlink()
    # MEMORY.md: the pointer line of the open run becomes the pointer line of the closed run; the hook of the location note names the new state
    raw = rd(INDEX)
    crlf = "\r\n" in raw
    lines = raw.replace("\r\n", "\n").split("\n")
    idx = [i for i, l in enumerate(lines) if l.startswith("- [AMC run 132 in progress](amc-run-132-in-progress.md)")]
    assert len(idx) == 1, idx
    lines[idx[0]] = f"- [AMC run 132 closed](amc-run-132-closed.md) — {SHORT}"
    oldhook, newhook = "state after run 131 is in the file", "state after run 132 is in the file"
    hits = [i for i, l in enumerate(lines) if l.startswith("- [AMC project location & env caveats](amc-project-location-and-env-caveats.md)")]
    assert len(hits) == 1, hits
    if oldhook in lines[hits[0]]:
        lines[hits[0]] = lines[hits[0]].replace(oldhook, newhook, 1)
    else:
        assert newhook in lines[hits[0]], lines[hits[0]][-200:]
    wr(INDEX, "\n".join(lines), crlf)
    # the location note: the run-132 state bullet goes on top; the run-131 bullet becomes a superseded one
    raw = rd(LOC)
    crlf = "\r\n" in raw
    lines = raw.replace("\r\n", "\n").split("\n")
    cur = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 131 (18/12/2026 16:46:43)")]
    new = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 132 (")]
    assert len(cur) == 1 and not new, (cur, new)
    lines[cur[0]] = lines[cur[0]].replace("- Current state after run 131 (18/12/2026 16:46:43)", "- Superseded state bullet after run 131 (18/12/2026 16:46:43)", 1)
    assert lines[cur[0]].startswith("- Superseded state bullet after run 131 (")
    lines.insert(cur[0], STATE1 + STATE_REST)
    assert sum(1 for l in lines if l.startswith("- Current state after run ")) == 1
    wr(LOC, "\n".join(lines), crlf)
    # the feedback note: one paragraph of its own at the end
    raw = rd(FEEDB)
    assert "Run 132 (18/12/2026), a tests-and-mutations run prepared by the main session alone" not in raw, "the run-132 paragraph is already there"
    crlf = "\r\n" in raw
    wr(FEEDB, raw.replace("\r\n", "\n").rstrip("\n") + "\n\n" + FEEDPARA + "\n", crlf)
    print(f"memory written: {CLOSED.name} ({len(note)} chars), {OPEN.name} removed, MEMORY.md line {idx[0] + 1} replaced, location bullet inserted at line {cur[0] + 1}, feedback paragraph appended")
    print(SHORT[:300])
else:
    note = rd(CLOSED)
    assert "Post-release and main-session usage: Post-release DONE" not in note, "the post-release paragraph is already there"
    scan = [l for l in (E / "token-scan-132.txt").read_text(encoding="utf-8").split("\n") if l.strip()]
    assert scan[-1].strip() == "SCAN clean" and "files scanned" in scan[0], scan[:2]
    spot = [l for l in (W / "tmp" / "r132-spotcheck-stdout.txt").read_text(encoding="utf-8").split("\n") if re.search(r"\d+ ok, \d+ red", l)]
    assert len(spot) == 1 and spot[0].endswith("0 red"), spot
    seeded = (E / "spotcheck-132-seeded.txt").read_text(encoding="utf-8").split("\n")
    RED = sum(1 for l in seeded if l.startswith("RED"))
    REFUSED = sum(1 for l in seeded if "refuses to plant it" in l)
    assert RED >= 1 and len([l for l in seeded if re.match(r"seed \d+ exit \d+", l)]) == RED + REFUSED, (RED, REFUSED)
    hashes = [l for l in (E / "hashes-132.txt").read_text(encoding="utf-8").split("\n") if l.strip()]
    oldf = E / "secret-scan-old-findings-132.txt"
    OLDN = len([l for l in oldf.read_text(encoding="utf-8").split("\n") if " (char " in l]) if oldf.exists() else 0
    usage = kv(E / "agents-usage-132.txt")
    assert usage["READER_STATUS"] == "completed", usage.get("READER_STATUS")
    as_of = datetime.fromisoformat(usage["MAIN_AS_OF_UTC"].replace("Z", "+00:00")).astimezone(LOCAL).strftime("%H:%M:%S")
    para = (f"Post-release and main-session usage: Post-release DONE (memory written {NOW} on {DAY}): the token scan of the whole workspace is clean ({scan[0].strip()[:200]} | {scan[1].strip()}); the spot check "
            f"on the committed record reads «{spot[0].strip()}»; of its {RED + REFUSED} seeds {RED} go red and {REFUSED} {'was' if REFUSED == 1 else 'were'} refused (bound to the other shape); "
            + (f"{OLDN} secret-like hits in files OLDER than this run are listed for the owner in secret-scan-old-findings-132.txt, left untouched; " if OLDN else "no secret-like hit in an older file was listed; ")
            + f"labels-132.txt, hashes-132.txt ({len(hashes)} files) and the reader's report (agent-132-read.txt, a verbatim copy of the application's output file) are in evidence/AD-61; the usage record is final: "
            f"the reader {sp(usage['READER_TOKENS'])} tokens / {usage['READER_TOOL_USES']} tool uses / {usage['READER_REQUESTS']} model requests; the main session {sp(usage['MAIN_TOKENS'])} tokens over "
            f"{usage['MAIN_TURNS']} turn(s) (the counter restarts at every turn; the first turn.started after the release of run 131 was at "
            f"{datetime.fromisoformat(usage['TURN_STARTED_UTC'].replace('Z', '+00:00')).astimezone(LOCAL).strftime('%H:%M:%S')} machine time) / {usage['MAIN_REQUESTS']} model requests / {usage['MAIN_TOOL_CALLS']} tool "
            f"calls as of {as_of}.")
    wr(CLOSED, rd(CLOSED).replace("\r\n", "\n").rstrip("\n") + "\n\n" + para + "\n", "\r\n" in rd(CLOSED))
    print("post-release paragraph appended:", len(para), "chars")
    print(para[:420])
