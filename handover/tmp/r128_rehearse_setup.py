"""Run 128: build the temporary workspace `$W/tmp/r128-agent-w` for the records rehearsal (a fresh copy every time; nothing
outside it and the given clone is touched). It copies the tools the closing script imports and every r128 tool of the records
agent (byte-identical, hashes printed), the REAL inputs of this run (the two collect lists, the journey-excluded list, the
server-files collect, the reader report, the facts report, the usage record, the wrapped ledger copy) and the public logs the
closing reads (the release log of run 127, the run tally with its folded marker, the automation log of run 127), and writes
FICTITIOUS logs for this run: a masked lock copy with a fictitious start ten minutes before the rehearsal (after the release
of run 127 at 03:01:20), a run-begin with a fictitious token, the model measures (`before: 0`, `after: 0`), the runtime check
placeholder copied from the real logs/AD-59m-fpcheck-head.out of run 127 (same fingerprint 8102935b98cf; overwritten by the
REAL check of the rehearsal clone in part A), a PLACEHOLDER red PG log (progress line of exactly the collected length with an
«s» at the six known skips and an «F» at the three known failures — the positions are FOUND IN THE COLLECT LIST by command),
the FAILED and SKIPPED lines, the summary «3 failed, X passed, 6 skipped, 43 subtests passed in 1.00s (0:00:01)» with
X = collected − 3 − 6, «pytest exit=1», the exit and times files, a PLACEHOLDER green journeys log pairing with the journey
collect list, the moved-folder listing, and the lab-versions placeholder. NO arm is run, no browser, no Docker, no lab, no
suite, no migrate, no model call. Usage: r128_rehearse_setup.py <W> <clone>"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
MODE = sys.argv[3] if len(sys.argv) > 3 else "green"  # green | red113 (journeys red as in run 113) | billred (one billing journey red + one contrast)
assert MODE in ("green", "red113", "billred"), MODE
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r128-agent-w"
PREV = "b17a914"
LB = "AD-59n"
RELEASE_RUN127 = "03:01:20"  # asserted below against the copied release log (never trusted blind)
# the known red/skip places of the full suite (ids from evidence/AD-19/full-run.json and the ledger row; the POSITIONS are found by command below)
KNOWN_FAILED = ["tests/test_business_authority_paths.py::test_compatible_business_writers_share_authority_and_revision[postgres]",
                "tests/test_production_studios.py::test_restricted_production[False]",
                "tests/test_production_studios.py::test_predecessor_can_still_serve_approved_v1"]
KNOWN_SKIPPED = ["tests/test_device_sessions.py::test_wrong_tab_leaves_postgres_family_and_history_unchanged[sqlite]",
                 "tests/test_device_sessions.py::test_two_workers_commit_orders_and_credential_change[sqlite]",
                 "tests/test_evidence_statement_scope.py::test_statement_of_no_document_here_cannot_be_resolved[postgres]",
                 "tests/test_reviewer_qualification_scope.py::test_resolution_cannot_stand_on_a_qualification_of_another_tenant[postgres]",
                 "tests/test_webhooks.py::test_raw_sql_records_an_event_only_as_the_signed_receiver_and_one_effect_per_event[sqlite]",
                 "tests/test_webhooks.py::test_a_delivery_that_loses_the_race_to_its_own_twin_gets_the_twin_s_answer_and_records_nothing_more[sqlite]"]
ADDENDUM_LINES = {181, 828, 830, 464, 473, 530, 935, 1245, 1247}


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


out = []
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 1. the tools, byte-identical (run_close imports its sibling run_docs_lib)
TOOLS = ["run_close.py", "run_docs_lib.py", "r128.py", "r128_messages.py", "r128_spotcheck.py", "r128_evidence.py",
         "r128_redacted.py", "r128_title.py", "r128_previewdiff.py"]
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")

# 2. the inputs the tools of this run read from <W>/tmp
for name in ("r128-full-collected.txt", "r128-journey-collected.txt", "r128-journey-excluded.txt", "r128-server-files-collect.txt",
             "agent-128-read.txt", "agent-128-facts.txt", "r128m-usage-agents.json", "r128-ledger-wrapped.txt"):
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"input copy {name}: sha256[:16] {sha(SRC / name)}")
# the known-failure source of run 113 (read-only evidence of AD-19), copied for the workspace
(WS / "evidence" / "AD-19").mkdir(parents=True, exist_ok=True)
shutil.copyfile(W / "evidence" / "AD-19" / "full-run.json", WS / "evidence" / "AD-19" / "full-run.json")
assert sha(W / "evidence" / "AD-19" / "full-run.json") == sha(WS / "evidence" / "AD-19" / "full-run.json")
out.append(f"input copy evidence/AD-19/full-run.json: sha256[:16] {sha(W / 'evidence' / 'AD-19' / 'full-run.json')}")

# 3. the public logs the closing reads
for name in ("AD-59m-release.log", "run-tally.log", "run-tally.folded", "AD-59m-automation.log"):
    shutil.copyfile(LOGS / name, WS / "logs" / name)
rel = (WS / "logs" / "AD-59m-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)
assert RELEASE == RELEASE_RUN127, RELEASE
out.append(f"public logs copied; release of run 127 at {RELEASE} (asserted)")

# 4. the runtime check placeholder and the automation log placeholder (both overwritten by the REAL checks in part A of the real run)
assert (LOGS / "AD-59m-fpcheck-head.out").exists(), "the real runtime check log of run 127 is missing"
shutil.copyfile(LOGS / "AD-59m-fpcheck-head.out", WS / "logs" / f"{LB}-fpcheck-head.out")
_text = (WS / "logs" / f"{LB}-fpcheck-head.out").read_text(encoding="utf-8", errors="replace")
assert "RESULT: APPROVED" in _text and "8102935b98cf" in _text
assert (LOGS / "AD-59m-automation.log").exists(), "the real automation log of run 127 is missing"
shutil.copyfile(LOGS / "AD-59m-automation.log", WS / "logs" / f"{LB}-automation.log")  # one IDENTICAL line, enabled 1, status active
out.append("runtime check and automation placeholders copied from run 127 (part A of the real run overwrites both with the REAL checks)")

# 5. the fictitious logs of this run: the lock ten minutes ago on TODAY, after the release of run 127
NOW = datetime.now()
LOCK_S = max(int((NOW - timedelta(minutes=10)).timestamp()), 0)
LOCK_DT = datetime.fromtimestamp(LOCK_S)
LOCKDAY, LOCK_AT = LOCK_DT.strftime("%Y-%m-%d"), LOCK_DT.strftime("%H:%M:%S")
y, m_, d = map(int, LOCKDAY.split("-"))
gap = int((LOCK_DT - datetime(y, m_, d, *map(int, RELEASE.split(":")))).total_seconds() // 60)
if not 0 <= gap <= 600:  # past midnight: the release of run 127 was the day before
    gap = int((LOCK_DT - (datetime(y, m_, d, *map(int, RELEASE.split(":"))) - timedelta(days=1))).total_seconds() // 60)
assert 0 < gap <= 600, gap
TOKEN = hashlib.sha256(b"r128 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-59\nstarted={LOCKDAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={LOCKDAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={LOCKDAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / f"{LB}-model-before.txt").write_text("model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-after.txt").write_text("model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-lab-versions.log").write_text("billing versions: [(1,), (2,), (3,), (4,), (5,)]\n(rehearsal placeholder: the real run reads the lab with r116_labversions.py -- metadata only)\n", encoding="utf-8", newline="\n")
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")
out.append(f"lock of this run: item=AD-59 started {LOCKDAY}T{LOCK_AT} (release of run 127 at {RELEASE}: gap {gap} minutes)")
out.append("model logs: placeholders `before: 0` / `after: 0`; lab versions placeholder with the billing first line")

# 6. the placeholder PG log: the progress line is built FROM THE COLLECT LIST by command
lines = (WS / "tmp" / "r128-full-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n")
ids = [l.strip().replace("\\", "/") for l in lines if "::" in l and l.strip().startswith("tests/")]
POS = {}
for t in KNOWN_FAILED + KNOWN_SKIPPED:
    POS[t] = next(i for i, x in enumerate(ids) if x == t)  # 0-based collection position, found by command
assert {p + 1 for p in POS.values()} == ADDENDUM_LINES, sorted(POS.values())  # the addendum's 1-based line numbers
progress = ["."] * len(ids)
for t in KNOWN_FAILED:
    progress[POS[t]] = "F"
for t in KNOWN_SKIPPED:
    progress[POS[t]] = "s"
PTEXT = "".join(progress)
X = len(ids) - len(KNOWN_FAILED) - len(KNOWN_SKIPPED)
PG = [
    f"tree {PREV} uncommitted=0 | full PostgreSQL suite (AMC_TEST_PG=1, lab env sourced), --tb=short -rfs --no-fold-skipped, started {NOW.strftime('%H:%M:%S')} on {LOCKDAY} (REHEARSAL placeholder: no suite run)",
    PTEXT + " [100%]",
]
for t in KNOWN_FAILED:
    PG.append(f"FAILED {t.replace('/', chr(92))} - AssertionError: (REHEARSAL placeholder message)")
GATE_REASON = "The content gate lab is SQLite-only: it pins the registry in place of a publisher"  # the real reason of the two [postgres] gate skips (pytest 9.2.0 --no-fold-skipped shape)
for i, t in sorted((POS[t], t) for t in KNOWN_SKIPPED):
    rsn = GATE_REASON if t.split("::")[0].split("/")[-1] in ("test_evidence_statement_scope.py", "test_reviewer_qualification_scope.py") \
        else "(REHEARSAL placeholder: the real reason comes from the arm log)"
    PG.append(f"SKIPPED {t.replace('/', chr(92))} - Skipped: {rsn}")
PG.append(f"3 failed, {X} passed, {len(KNOWN_SKIPPED)} skipped, 43 subtests passed in 1.00s (0:00:01)")
PG.append("pytest exit=1")
(WS / "logs" / f"{LB}-pg-full-1.log").write_text("\n".join(PG) + "\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-pg-full-1.exit").write_text("exit 1\n", encoding="utf-8", newline="\n")
S0, S1 = int((NOW - timedelta(seconds=90)).timestamp()), int(NOW.timestamp())  # within the 120 s cross-check of the file stamps
(WS / "logs" / f"{LB}-pg-full-1.times").write_text(f"start {S0} | end {S1} | wall {S1 - S0}\n", encoding="utf-8", newline="\n")
out.append(f"PG placeholder log: {len(ids)} progress places, F at {[POS[t] + 1 for t in KNOWN_FAILED]}, "
           f"s at {[POS[t] + 1 for t in KNOWN_SKIPPED]}, summary «3 failed, {X} passed, {len(KNOWN_SKIPPED)} skipped, 43 subtests passed», exit=1, .times wall {S1 - S0} s")

# 7. the placeholder journeys log (GREEN, or RED built BY COMMAND from the real run-113 log) and the moved-folder listing
JLINES = (WS / "tmp" / "r128-journey-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n")
JIDS = [l.strip().replace("\\", "/") for l in JLINES if "::" in l and l.strip().startswith("tests/")]
if MODE == "green":
    JL = [
        f"tree {PREV} uncommitted=0 | browser journeys, lab branch (env sourced, AMC_TEST_PG=1), started {NOW.strftime('%H:%M:%S')} on {LOCKDAY}, after the PostgreSQL suite exit file: exit 1",
        "(REHEARSAL placeholder: no browser run)",
        "files:37",
        "." * len(JIDS) + " [100%]",
        f"{len(JIDS)} passed in 0.50s",
        "pytest exit=0",
        f"journeys end {NOW.strftime('%H:%M:%S')}",
    ]
    jnote = "green, exit 0"
else:
    real = (LOGS / "AD-60t-journeys-lab-1.log").read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    fl_start = real.index("FAILURES ==")
    summ = re.search(r"^(\d+) failed, (\d+) passed, (\d+) skipped in ([\d.]+)s \(([\d:]+)\)$", real, re.M)
    assert summ, real[-200:]
    rsecs, rwall = summ.group(4), summ.group(5)
    hdr_idx = real.index("short test summary info")
    body = real[fl_start:hdr_idx].rstrip("\n")  # only the FAILURES blocks; the folded -rs block is replaced by the UNFOLDED shape (pytest 9.2.0 --no-fold-skipped)
    sumhdr = real[real.rindex("\n", 0, hdr_idx) + 1:hdr_idx + len("short test summary info")]
    sumhdr = "=" * len(sumhdr)
    # the failed/skipped names of the real log, mapped BY NAME into the run-128 collect list (positions are never copied)
    def find(file, func):
        hit = [t for t in JIDS if t.split("::")[0].endswith("/" + file) and f"::{func}" in t]
        assert len(hit) == 1, (file, func, hit)
        return hit[0]
    f_ids = []
    cur = None
    for line in body.split("\n"):
        m = re.match(r"^_{10,} (\S+) _{10,}$", line.strip())
        if m:
            cur = m.group(1).split("[")[0]
            continue
        m = re.match(r"^tests[/\\](\S+?):\d+: in (\S+)$", line)
        if m and cur and m.group(2).split("[")[0] == cur:
            f_ids.append(find(m.group(1), cur))
            cur = None
    skipfs = re.findall(r"^SKIPPED \[\d+\] (\S+?):\d+: (.*)$", real, re.M)
    s_ids, skiprs = [], {}
    for f, _rsn in skipfs:
        ff = f.replace("\\", "/")
        cand = [t for t in JIDS if t.split("::")[0] == ff]
        assert len(cand) >= 1, (ff, _rsn)
        s_ids.append(cand[0])
        skiprs[cand[0]] = _rsn  # the real skip reason, reused verbatim in the unfolded line
    if MODE == "billred":
        # keep only the FIRST contrast block, and add a billing failure (a non-contrast assertion) before the SKIPPED block
        blocks = body.split("\n")
        starts = [n for n, l in enumerate(blocks) if re.match(r"^_{10,} \S+ _{10,}$", l.strip())]
        assert len(starts) == 3, starts
        first_block = blocks[:starts[1]]
        bill_id = find("browser_billing.py", "test_owner_pays_fails_runs_dunning_and_refunds_through_the_page")
        bill_block = [
            f"_________________ {bill_id.split('::')[1]} _{'_' * 10}",
            f"{bill_id.split('::')[0].replace('/', chr(92))}:660: in {bill_id.split('::')[1]}",
            "    assert response.status_code == http_status, response.text",
            "E   AssertionError: assert 200 == 409 (REHEARSAL placeholder: a non-contrast assertion of the flaky billing journey)",
            "E   assert 200 == 409",
        ]
        body = "\n".join(first_block + bill_block)
        f_ids = [t for t in f_ids if not t.startswith("tests/browser_billing.py")][:1] + [bill_id]
        nf, np_, ns = 2, len(JIDS) - 2 - len(s_ids), len(s_ids)
    else:
        nf, np_, ns = len(f_ids), len(JIDS) - len(f_ids) - len(s_ids), len(s_ids)
    prog = ["."] * len(JIDS)
    for t in f_ids:
        prog[JIDS.index(t)] = "F"
    for t in s_ids:
        prog[JIDS.index(t)] = "s"
    unfolded = [sumhdr] + [f"SKIPPED {t.replace('/', chr(92))} - Skipped: {skiprs[t]}" for t in s_ids]
    # -rfs: the short summary names every failed test too (the run-113 log used -rs alone and holds no FAILED line)
    failed_lines = [f"FAILED {t.replace('/', chr(92))} - AssertionError: (the first characters of the assertion message)" for t in f_ids]
    JL = [
        f"tree {PREV} uncommitted=0 | browser journeys, lab branch (env sourced, AMC_TEST_PG=1), started {NOW.strftime('%H:%M:%S')} on {LOCKDAY}, after the PostgreSQL suite exit file: exit 1",
        f"(REHEARSAL placeholder built from the REAL logs/AD-60t-journeys-lab-1.log, mode {MODE}: the real FAILURES blocks verbatim and the real skip reasons in the UNFOLDED --no-fold-skipped shape; the progress places are mapped BY NAME into tmp/r128-journey-collected.txt, never copied)",
        "files:37",
        "".join(prog) + " [100%]",
        body,
        *failed_lines,
        *unfolded,
        f"{nf} failed, {np_} passed, {ns} skipped in {rsecs}s ({rwall})",
        "pytest exit=1",
        f"journeys end {NOW.strftime('%H:%M:%S')}",
    ]
    jnote = f"RED mode {MODE}: F at {[JIDS.index(t) + 1 for t in f_ids]}, s at {[JIDS.index(t) + 1 for t in s_ids]}, summary «{nf} failed, {np_} passed, {ns} skipped», exit=1"
(WS / "logs" / f"{LB}-journeys-lab-1.log").write_text("\n".join(JL) + "\n", encoding="utf-8", newline="\n")
for folder in ("content-evidence", "marketing-studio", "unit-clarification"):
    (WS / "logs" / f"{LB}-knowledge-browser-evidence-lab" / folder).mkdir(parents=True, exist_ok=True)
    (WS / "logs" / f"{LB}-knowledge-browser-evidence-lab" / folder / "placeholder.txt").write_text("REHEARSAL placeholder\n", encoding="utf-8", newline="\n")
out.append(f"journeys placeholder log: {len(JIDS)} progress places ({jnote}); moved-folder listing with the three folders")
print("\n".join(out))
print(f"r128-agent-w ready under {WS}")
