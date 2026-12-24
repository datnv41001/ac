"""Run 122: build the temporary workspace `$W/tmp/r122-w` for the records rehearsal (a fresh copy every time; nothing outside it
and the given clone is touched). It copies the tools the closing script imports and every r122 tool (byte-identical, hashes
printed), the public logs the closing reads (the release log of run 121, the run tally, and the two targeted logs of runs 116
and 117 whose numbers the repairs quote), and writes FICTITIOUS logs for this run (a masked lock copy with a start after the
release of run 121, a run-begin with a fictitious token, the model measures, the automation log — the REAL one of this run
when it exists, else a placeholder with `enabled: 1 | status: active` as CronList answered on 17/12/2026 —, the targeted log of the lab
branch and the default-suite log, complete with a PLACEHOLDER floor 1281/782/499/43 in the finished mode, only started in the
`--suite-running` mode; the rehearse script rewrites their tree lines with the real hashes and the lab numbers from the real
SQLite run on the clone). The PLACEHOLDER ITEM FILES are built here too, under `$W/tmp/r122-placehold`, one file per path of
`r122-item-files.txt`: copies of the clone's files where the item patches an existing file (the contract gate, the publisher,
main.py, the gate test) and clearly marked minimal placeholders for the three new files (the migration, the gateway module,
the test file), real enough for git, ruff, the real fingerprint check/append and the targeted tests on SQLite. The REAL steps
of the rehearsal (the fingerprint checks and the append, the sheet amendment and commit, the targeted tests on SQLite, ruff,
the item commit, the dry run, the write, the guard, the messages, the records commit) produce their own logs. The usage file
of the reader agent is the real one of this run when it exists, else a byte copy of run 121's (status completed); the other
agents have none unless the real files are there. The review-14 facts file is copied into the workspace evidence so the
closing can read the 78-minute holds by command.
Modes (after the two positional arguments):
  (default)                 build the workspace and the placeholder item files
  --lab-recheck <SHEET7>    rewrite the lab placeholder's tree line and its passed count from the real SQLite log
  --default-tree <CODE7>    rewrite the default placeholder's tree line with the item commit
  --restamp                 re-stamp the REAL logs of the rehearsal in the order of the lock phase
Usage: r122_rehearse_setup.py <W> <clone> [--suite-running | --lab-recheck H | --default-tree H | --restamp]"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
REST = sys.argv[3:]
RUNNING = "--suite-running" in REST
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r122-w"
PREV = "52416d8"
LB = "AD-59h"
PASS, SKIP, SUB = 782, 499, 43  # the PLACEHOLDER floor of run 122 in the finished mode (the real run reads the real log)
assert PASS + SKIP == 1281 and PASS > 778 and SKIP > 497  # the floor moved and the collected number stayed collected = passed + skipped
COLL = PASS + SKIP


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def sec(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


if "--restamp" in REST:
    L = WS / "logs"
    assert L.resolve().as_posix().endswith("tmp/r122-w/logs"), L  # the rehearsal workspace only, never the real logs
    A = (L / f"{LB}-fp-append.out").stat().st_mtime
    LAST = 220
    if A + LAST > time.time():
        A = time.time() - LAST - 5
    ORDER = ((f"{LB}-fp-check.out", -15), (f"{LB}-fp-append.out", 0), (f"{LB}-fp-check-2.out", 5), (f"{LB}-sqlite-1.log", 15),
             (f"{LB}-lab-up.log", 30), (f"{LB}-lab-migrate.log", 40), (f"{LB}-lab-1.log", 100),
             (f"{LB}-ruff.log", 160), (f"{LB}-fp-check-committed.out", 165), (f"{LB}-default-1.log", 220))
    moved = []
    for name, offset in ORDER:
        path = L / name
        if path.exists():
            os.utime(path, (A + offset, A + offset))
            moved.append(name)
    assert (L / f"{LB}-fp-append.out").stat().st_mtime < (L / f"{LB}-lab-migrate.log").stat().st_mtime
    print(f"re-stamped {len(moved)} logs of the rehearsal workspace: append at {time.strftime('%H:%M:%S', time.localtime(A))}, "
          f"default suite last at {time.strftime('%H:%M:%S', time.localtime(A + LAST))}")
    sys.exit(0)

if "--lab-recheck" in REST:
    SHEET7 = REST[REST.index("--lab-recheck") + 1]
    lab = WS / "logs" / f"{LB}-lab-1.log"
    lines = lab.read_text(encoding="utf-8").split("\n")
    assert lines[0].startswith("tree 0000000+part3 uncommitted=12 |"), lines[0]
    lines[0] = f"tree {SHEET7}+part3 uncommitted=12 | AD-59 part three, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started " + lines[0].split("started ", 1)[1]
    sql = (WS / "logs" / f"{LB}-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^(\d+) passed, (\d+) skipped", sql, re.M)
    assert m, sql[-200:]
    LABN = int(m.group(1)) + int(m.group(2))
    text = "\n".join(lines).replace("collected 50 items", f"collected {LABN} items").replace("50 passed in 40.00s", f"{LABN} passed in 40.00s")
    assert f"{LABN} passed in 40.00s" in text
    lab.write_text(text, encoding="utf-8", newline="")
    print(f"lab placeholder rewritten: tree {SHEET7}+part3, {LABN} passed on the lab arm (SQLite {m.group(1)} passed {m.group(2)} skipped)")
    sys.exit(0)

if "--default-tree" in REST:
    CODE7 = REST[REST.index("--default-tree") + 1]
    defl = WS / "logs" / f"{LB}-default-1.log"
    lines = defl.read_text(encoding="utf-8").split("\n")
    assert lines[0].startswith("tree 000000000000 uncommitted=0 |"), lines[0]
    lines[0] = f"tree {CODE7} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started " + lines[0].split("started ", 1)[1]
    defl.write_text("\n".join(lines), encoding="utf-8", newline="")
    print(f"default placeholder rewritten: tree {CODE7} uncommitted=0")
    sys.exit(0)

# ---------------- the build mode ----------------
out = []
# 1. a fresh workspace
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59", "evidence/AD-60", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)
RV = SRC.parent / "evidence" / "AD-60" / "review14-facts.json"  # the real file of the workspace W, read by the repairs block
assert RV.exists(), RV
(WS / "evidence" / "AD-60" / "review14-facts.json").write_bytes(RV.read_bytes())
out.append("evidence copy evidence/AD-60/review14-facts.json (the holds of the 78-minute locks, read by the repairs block)")

# 2. the tools, byte-identical
TOOLS = ["run_close.py", "run_docs_lib.py"] + sorted(p.name for p in SRC.iterdir() if p.is_file() and re.match(r"^r122[a-z0-9_]*\.(py|sh)$", p.name))
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")
# the inputs the tools of this run read from <W>/tmp: the design brief (the sheet texts and the two part-B rows), the lists, the fp reason, the wrapped read
for name in ("r122-design.md", "r122-item-files.txt", "r122-item-tests.txt", "r122-fp-reason.txt", "r122-ledger-w.txt",
             "r122m-state.txt", "r122m-resume-facts.json", "r122-lockless-cause-stop.txt"):  # patch 5: the stop, the resume and the cause of the stop-state arrivals
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"input copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")

# 3. the public logs the closing reads (under the label of run 121 where this run reads them)
shutil.copyfile(LOGS / "AD-59g-release.log", WS / "logs" / "AD-59g-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
shutil.copyfile(LOGS / "AD-59b-sqlite-1.log", WS / "logs" / "AD-59b-sqlite-1.log")  # run 116: 13 passed, 11 skipped (the repairs quote it)
shutil.copyfile(LOGS / "AD-59c-sqlite-1.log", WS / "logs" / "AD-59c-sqlite-1.log")  # run 117: 12 passed, 11 skipped
rel = (WS / "logs" / "AD-59g-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)

# 4. the fictitious logs of this run. Patch 5: the real lock of run 122 came on the day AFTER the release of run 121 (the loop was
#    stopped between the two), so the rehearsal puts its lock two minutes ago on TODAY and reads the gap across the days.
TODAY = datetime.now().strftime("%Y-%m-%d")
NOW = datetime.now()
LOCK_S = max(sec(RELEASE) + 3 * 60, sec(NOW.strftime("%H:%M:%S")) - 120)
if LOCK_S >= 24 * 3600:  # the lock may fall after midnight: keep the same day for the rehearsal labels
    LOCK_S = sec(RELEASE) + 8 * 60
LOCK_AT = f"{LOCK_S // 3600:02d}:{LOCK_S % 3600 // 60:02d}:{LOCK_S % 60:02d}"
gap = 24 * 60 + (LOCK_S - sec(RELEASE)) // 60  # the release of run 121 was on 16/12/2026, the lock of this rehearsal is on TODAY
assert 0 < gap <= 60 * 24 * 3, gap
TOKEN = hashlib.sha256(b"r122 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={TODAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / f"{LB}-model-before.txt").write_text(
    "model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-after.txt").write_text(
    "model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
if (LOGS / f"{LB}-automation.log").exists():  # the REAL automation log of this run, when it exists: the rehearsal sees the real state of the schedule
    (WS / "logs" / f"{LB}-automation.log").write_bytes((LOGS / f"{LB}-automation.log").read_bytes())
    out.append("automation log: the REAL log of this run (the rehearsal sees the real state of the schedule)")
else:
    (WS / "logs" / f"{LB}-automation.log").write_text(
        "title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\n"
        "stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\nIDENTICAL\n(rehearsal placeholder log: the real run writes its own output)\n",
        encoding="utf-8", newline="\n")
    out.append("automation log: placeholder with `enabled: 1 | status: active` (the state CronList answered at the head of the arrival of 17/12/2026; the real file was not there yet)")
# the migrate log of the lab (real mode only; the placeholder stands so the closing script's ordering assert keeps its teeth)
(WS / "logs" / f"{LB}-lab-migrate.log").write_text(
    "> migrations/apply.py\n(rehearsal placeholder log: the real migrate prints one line per release and installs 004_payments.sql on the lab)\n"
    "Migrations and releases are current.\n", encoding="utf-8", newline="\n")

# 5. the placeholder lab log (the numbers are rewritten by --lab-recheck from the real SQLite run on the clone; the tree
#    line is rewritten when the sheet commit exists)
(WS / "logs" / f"{LB}-lab-1.log").write_text(
    f"tree 0000000+part3 uncommitted=12 | AD-59 part three, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {LOCK_AT[:5]}:40 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected 50 items\n"
    f"..................................................................\n"
    f"50 passed in 40.00s\n"
    f"pytest exit=0\n"
    f"(rehearsal placeholder log: the real run writes its own output on the lab)\n", encoding="utf-8", newline="\n")

# 6. the default-suite log (complete with the PLACEHOLDER floor in the finished mode, only started in the running mode)
DEFLOG = WS / "logs" / f"{LB}-default-1.log"
if not RUNNING:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        f"...........................................................ss..ss..s.s  [ 92%]\n"
        f".sss.s.sss.s.............s..........................................   [100%]\n"
        f"{PASS} passed, {SKIP} skipped, {SUB} subtests passed in 452.10s (0:07:32)\n"
        f"pytest exit=0\n"
        f"(rehearsal placeholder log: the real suite writes its own output)\n", encoding="utf-8", newline="\n")
else:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        f"(rehearsal placeholder log, --suite-running mode: the real suite appends its own output and its final exit line)\n", encoding="utf-8", newline="\n")
base = NOW.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
for name, minutes in ((f"{LB}-lab-migrate.log", 25), (f"{LB}-lab-1.log", 31), (f"{LB}-default-1.log", 39)):
    stamp = base + sec(LOCK_AT) + minutes * 60
    os.utime(WS / "logs" / name, (stamp, stamp))
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")

# 7. the agent usage files (the reader's REAL file of this run when it exists, else run 121's; the others only when real)
if (SRC / "r122-agent-meta.json").exists():
    shutil.copyfile(SRC / "r122-agent-meta.json", WS / "tmp" / "r122-agent-meta.json")
    out.append("agent usage: r122-agent-meta.json (the real file of the reader agent)")
elif (SRC / "r121-agent-meta.json").exists():
    shutil.copyfile(SRC / "r121-agent-meta.json", WS / "tmp" / "r122-agent-meta.json")
    out.append("agent usage: r122-agent-meta.json (placeholder, byte copy of run 121's reader file; the real file was not there)")
for name in ("r122-codefacts-agent-meta.json", "r122-code-agent-meta.json", "r122-records-agent-meta.json"):  # the REAL files when they exist
    if (SRC / name).exists():
        shutil.copyfile(SRC / name, WS / "tmp" / name)
        out.append(f"agent usage: {name} (the real file)")
    else:
        out.append(f"agent usage: {name} absent (the closing script names the agent in words)")
# the pre-lock rehearsal of the main session on the code clone (the lab ran 004 there) and the reads of the lab's billing version
REHSRC = SRC / "r122-w0" / "logs"
if REHSRC.exists():
    (WS / "tmp" / "r122-w0" / "logs").mkdir(parents=True, exist_ok=True)
    for path in sorted(REHSRC.glob(f"{LB}-rehearsal-*")):
        shutil.copy2(path, WS / "tmp" / "r122-w0" / "logs" / path.name)  # copy2: the closing reads the moment of the migrate from the file time
    out.append(f"pre-lock rehearsal logs copied: {len(list(REHSRC.glob(f'{LB}-rehearsal-*')))}")
    # patch 5: the arms on the scratch copy (the lab branch was red twice there for two faults of the tests, then green), with their file times
    for path in sorted(REHSRC.glob(f"{LB}-scratch-*")):
        shutil.copy2(path, WS / "tmp" / "r122-w0" / "logs" / path.name)
    out.append(f"scratch-arm logs copied: {len(list(REHSRC.glob(f'{LB}-scratch-*')))}")
# patch 5: the rebuild of the lab (no run-label prefix on purpose) with its file times; the closing reads the rebuild from these files
for path in sorted(LOGS.glob("labrebuild-1-*")):
    if path.name != "labrebuild-1-status.out":  # the one step of the rebuild script that failed on a flag (status takes no --env-file); its redo is status2
        shutil.copy2(path, WS / "logs" / path.name)
out.append(f"lab-rebuild logs copied: {len(list(LOGS.glob('labrebuild-1-*')))}")
if (LOGS / f"{LB}-labver-before-lock.out").exists():
    for name in (f"{LB}-labver-before-lock.out", f"{LB}-labver-after-migrate.out"):  # the read before the lock stands for both reads of the lock phase
        shutil.copyfile(LOGS / name, WS / "logs" / name)
    out.append("lab version reads: copies of the real read before the lock stand for both reads of the lock phase")
if not (WS / "logs" / f"{LB}-labver-after-migrate.out").exists():  # patch 5c: the closing requires the read after the migrate
    (WS / "logs" / f"{LB}-labver-after-migrate.out").write_text(
        f"read at {LOCK_AT} on {TODAY} | one SELECT on amc_acl.billing_versions (lab, env sourced; no DSN printed)\nbilling_versions [1, 2, 3, 4]\n",
        encoding="utf-8", newline="\n")
    out.append("lab version read after the migrate: placeholder billing_versions [1, 2, 3, 4] (the real run reads the lab under the lock)")

# 8. the PLACEHOLDER ITEM FILES under <WS>/tmp/r122-placehold, one per path of r122-item-files.txt (inside the rehearsal workspace)
PH = WS / "tmp" / "r122-placehold"
if PH.exists():
    shutil.rmtree(PH)
ITEMFILES = [line.strip() for line in (SRC / "r122-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(ITEMFILES) == 11, ITEMFILES
NEW = {"migrations/billing/004_payments.sql", "app/billing_payments.py", "tests/test_billing_payments.py"}
PATCHED = {"migrations/billing_contract.py": lambda t: t.replace('return list(conn.scalars(text("SELECT version FROM amc_acl.billing_versions ORDER BY version"))) == [1, 2, 3]',
                                                                  'return list(conn.scalars(text("SELECT version FROM amc_acl.billing_versions ORDER BY version"))) == [1, 2, 3, 4]').
            replace('The billing line is installed whole when its own version table holds versions 1, 2 and 3: the subscription of 001, the\ninvoicing of 002 and the trial with the credit ledger of 003.',
                    'The billing line is installed whole when its own version table holds versions 1 to 4: the subscription of 001, the\ninvoicing of 002, the trial with the credit ledger of 003 and the payments, refunds and dunning of 004.'),
           "migrations/apply.py": lambda t: t.replace(
              '        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,)]:\n            conn.execute((HERE / "billing" / "003_balance.sql").read_text(encoding="utf-8"))\n',
              '        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,)]:\n            conn.execute((HERE / "billing" / "003_balance.sql").read_text(encoding="utf-8"))\n'
              '        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,), (3,)]:\n            conn.execute((HERE / "billing" / "004_payments.sql").read_text(encoding="utf-8"))\n').
            replace('if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() != [(1,), (2,), (3,)]:',
                    'if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() != [(1,), (2,), (3,), (4,)]:'),
           "app/main.py": lambda t: t.replace("from .billing_balance import router as billing_balance_router",
                                              "from .billing_balance import router as billing_balance_router\nfrom .billing_payments import router as billing_payments_router").
            replace("app.include_router(billing_balance_router)", "app.include_router(billing_balance_router)\napp.include_router(billing_payments_router, prefix=\"/api/tenants/{tenant_id}/billing\", tags=[\"Billing\"])"),
           "app/billing.py": lambda t: t + "\n\n# PLACEHOLDER of the records rehearsal (r122): the states part three adds are named here so the closing's code facts read true.\nPAST_DUE = \"past_due\"\nUNPAID = \"unpaid\"\n",
           "app/billing_models.py": lambda t: t + ("\n\n# PLACEHOLDER of the records rehearsal (r122): the mirrors of the four new tables stand as plain names.\n"
                                                   "paid_at = \"paid_at\"\n\n\nclass BillingPayment:\n    \"\"\"One payment of the assumed gateway (placeholder name only).\"\"\"\n\n\nclass BillingRefund:\n    \"\"\"One refund of a succeeded payment (placeholder name only).\"\"\"\n\n\nclass BillingDunningAttempt:\n    \"\"\"One attempt of the retry schedule (placeholder name only).\"\"\"\n\n\nclass BillingDunningPolicy:\n    \"\"\"The retry policy of a tenant (placeholder name only).\"\"\"\n"),
           "app/billing_invoicing.py": lambda t: t + "\n\n# PLACEHOLDER of the records rehearsal (r122): the paid state and the database-level void rule are named here.\nPAID_AT = \"paid_at\"\nVOID_COVERED_MARKER = \"invoice_void_covered\"\n",
           "app/billing_balance.py": lambda t: t + ('\n\n# PLACEHOLDER of the records rehearsal (r122): the covered amount of an invoice is a named helper.\n\n\ndef covered_of(db, tenant_id, invoice_id):\n    """The credit uses plus the succeeded payments minus the recorded refunds of the invoice."""\n    raise NotImplementedError("placeholder of the records rehearsal")\n'),
           "tests/test_billing.py": lambda t: t.replace('"UPDATE amc_acl.billing_versions SET version = 4 WHERE version = 1"', '"UPDATE amc_acl.billing_versions SET version = 5 WHERE version = 1"').
            replace('"INSERT INTO amc_acl.billing_versions VALUES (5)"', '"INSERT INTO amc_acl.billing_versions VALUES (6)"'),
           "tests/test_billing_invoicing.py": None,
           "tests/test_billing_balance.py": None,
           "tests/test_body_identifier_inventory.py": None}
NEW_MIGRATION = """-- PLACEHOLDER of the records rehearsal (r122): the shape of migrations/billing/004_payments.sql, never applied here.
CREATE TABLE public.billing_payments (
    id varchar(36) PRIMARY KEY,
    tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
    invoice_id varchar(36) NOT NULL REFERENCES public.billing_invoices(id),
    amount_minor integer NOT NULL CHECK (amount_minor > 0),
    status varchar(9) NOT NULL,
    request_key varchar(96) NOT NULL,
    created_at timestamptz NOT NULL
);
ALTER TABLE public.billing_payments ENABLE ROW LEVEL SECURITY;
CREATE TABLE public.billing_refunds (
    id varchar(36) PRIMARY KEY,
    tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
    payment_id varchar(36) NOT NULL REFERENCES public.billing_payments(id),
    amount_minor integer CHECK (amount_minor > 0),
    status varchar(9),
    created_at timestamptz
);
ALTER TABLE public.billing_refunds ENABLE ROW LEVEL SECURITY;
CREATE TABLE public.billing_dunning_attempts (
    id varchar(36) PRIMARY KEY,
    tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
    invoice_id varchar(36) NOT NULL REFERENCES public.billing_invoices(id),
    payment_id varchar(36) NOT NULL REFERENCES public.billing_payments(id),
    attempt_no integer CHECK (attempt_no BETWEEN 1 AND 3),
    scheduled_for timestamptz NOT NULL,
    created_at timestamptz
);
ALTER TABLE public.billing_dunning_attempts ENABLE ROW LEVEL SECURITY;
CREATE TABLE public.billing_dunning_policies (
    tenant_id varchar(36) PRIMARY KEY REFERENCES public.tenants(id),
    day_1 integer CHECK (day_1 BETWEEN 1 AND 60),
    day_2 integer CHECK (day_2 BETWEEN 1 AND 60),
    day_3 integer CHECK (day_3 BETWEEN 1 AND 60),
    version integer CHECK (version > 0),
    updated_at timestamptz NOT NULL
);
ALTER TABLE public.billing_dunning_policies ENABLE ROW LEVEL SECURITY;
INSERT INTO amc_acl.billing_versions VALUES (4);
"""
NEW_GATEWAY = '''"""PLACEHOLDER of the records rehearsal (r122): the shape of app/billing_payments.py — the Gateway interface, the ONE
assumed gateway in process and the eight routes. Real enough for git, ruff, the imports of the API and the targeted tests
on SQLite; it imports nothing that opens a connection."""
from dataclasses import dataclass
import hashlib
from typing import Literal, Protocol

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


@dataclass(frozen=True)
class Charge:
    tenant_id: str
    invoice_id: str
    request_key: str


@dataclass(frozen=True)
class Answer:
    outcome: Literal["succeeded", "failed"]
    reference: str
    failure: str


class Gateway(Protocol):
    def charge(self, charge: Charge) -> Answer:
        ...


class AssumedGateway:
    """The ONE gateway in process: deterministic on the request alone, no network, no secret."""

    def charge(self, charge: Charge) -> Answer:
        seed = hashlib.sha256(f"{charge.tenant_id}:{charge.invoice_id}:{charge.request_key}".encode()).hexdigest()[:16]
        return Answer("succeeded", f"assumed-{seed}", "")


GATEWAY = AssumedGateway()

REFUSALS = {
    "payment_invoice_open": "Chỉ hóa đơn đã phát hành mới được thanh toán",
    "payment_paid": "Hóa đơn đã được trả đủ",
    "payment_amount": "Số tiền không vượt số còn phải trả của hóa đơn",
    "refund_payment": "Chỉ hoàn tiền cho lần thanh toán thành công",
    "refund_amount": "Số hoàn tiền không vượt số đã ghi là thành công của lần thanh toán",
    "refund_version": "Yêu cầu hoàn tiền đã thay đổi từ lúc được đọc",
    "refund_state": "Yêu cầu hoàn tiền không còn ở trạng thái này",
    "policy_version": "Chính sách nhắc nợ đã thay đổi từ lúc được đọc",
    "invoice_void_covered": "Hóa đơn đã dùng tín dụng hoặc đã có lần thanh toán thành công nên không vô hiệu được",
}


class PaymentBody(BaseModel):
    amount_minor: int
    simulated_outcome: Literal["succeeded", "failed"]
    request_key: str
    note: str = ""


class RefundBody(BaseModel):
    amount_minor: int
    reason: str
    request_key: str


class DecisionBody(BaseModel):
    decision: Literal["approve", "reject"]
    note: str = ""
    expected_version: int


class RecordBody(BaseModel):
    reference: str
    expected_version: int


class RunBody(BaseModel):
    simulated_outcome: Literal["succeeded", "failed"]


class PolicyBody(BaseModel):
    retry_days: list[int]
    expected_version: int


@router.post("/invoices/{invoice_id}/payments")
async def record_payment(invoice_id: str, body: PaymentBody) -> dict:
    raise NotImplementedError("placeholder of the records rehearsal")


@router.get("/payments")
async def list_payments() -> dict:
    raise NotImplementedError("placeholder of the records rehearsal")


@router.post("/payments/{payment_id}/refunds")
async def request_refund(payment_id: str, body: RefundBody) -> dict:
    raise NotImplementedError("placeholder of the records rehearsal")


@router.post("/refunds/{refund_id}/decide")
async def decide_refund(refund_id: str, body: DecisionBody) -> dict:
    raise NotImplementedError("placeholder of the records rehearsal")


@router.post("/refunds/{refund_id}/record")
async def record_refund(refund_id: str, body: RecordBody) -> dict:
    raise NotImplementedError("placeholder of the records rehearsal")


@router.post("/dunning/run")
async def dunning_run(body: RunBody) -> dict:
    raise NotImplementedError("placeholder of the records rehearsal")


@router.get("/dunning")
async def read_dunning() -> dict:
    raise NotImplementedError("placeholder of the records rehearsal")


@router.post("/dunning/policy")
async def set_policy(body: PolicyBody) -> dict:
    raise NotImplementedError("placeholder of the records rehearsal")
'''
NEW_TESTS = '''"""PLACEHOLDER of the records rehearsal (r122): the shape of tests/test_billing_payments.py — pure tests of the assumed
gateway and of the module shape, green on SQLite without a database (the real file carries the dual-arm fixture)."""
import inspect

from app import billing_payments
from app.billing_payments import Answer, AssumedGateway, Charge, GATEWAY, Gateway, REFUSALS

TENANT, INVOICE, KEY = "t-rehearsal", "inv-rehearsal", "key-rehearsal"


def test_the_assumed_gateway_answers_from_the_request_alone():
    a = GATEWAY.charge(Charge(TENANT, INVOICE, KEY))
    b = GATEWAY.charge(Charge(TENANT, INVOICE, KEY))
    assert a == b and a.outcome == "succeeded" and a.failure == ""


def test_another_key_carries_another_reference():
    a = GATEWAY.charge(Charge(TENANT, INVOICE, KEY))
    b = GATEWAY.charge(Charge(TENANT, INVOICE, KEY + "-2"))
    assert a.reference != b.reference


def test_the_reference_names_the_assumed_gateway():
    a = GATEWAY.charge(Charge(TENANT, INVOICE, KEY))
    assert a.reference.startswith("assumed-")


def test_the_seed_is_a_hash_of_tenant_invoice_and_key():
    import hashlib
    a = GATEWAY.charge(Charge(TENANT, INVOICE, KEY))
    seed = hashlib.sha256(f"{TENANT}:{INVOICE}:{KEY}".encode()).hexdigest()[:16]
    assert a.reference == f"assumed-{seed}"


def test_the_answer_is_a_frozen_dataclass():
    a = GATEWAY.charge(Charge(TENANT, INVOICE, KEY))
    assert isinstance(a, Answer)
    try:
        a.outcome = "failed"
        raised = False
    except Exception:
        raised = True
    assert raised


def test_the_gateway_protocol_names_charge():
    assert hasattr(AssumedGateway, "charge") and hasattr(Gateway, "charge")


def test_the_module_defines_one_gateway_constant():
    assert isinstance(GATEWAY, AssumedGateway)


def test_refusals_map_the_markers_to_vietnamese_texts():
    for marker in ("payment_invoice_open", "payment_paid", "payment_amount", "refund_payment", "refund_amount",
                   "refund_version", "refund_state", "policy_version", "invoice_void_covered"):
        assert marker in REFUSALS and REFUSALS[marker]


def test_the_gateway_module_imports_nothing_that_opens_a_connection():
    source = inspect.getsource(billing_payments)
    for banned in ("import socket", "import http", "import urllib", "import requests"):
        assert banned not in source


def test_the_module_defines_exactly_the_eight_routes():
    source = inspect.getsource(billing_payments)
    assert source.count("@router.") == 8
'''
out_files = []
for path in ITEMFILES:
    dest = PH / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    if path in NEW:
        body = {"migrations/billing/004_payments.sql": NEW_MIGRATION, "app/billing_payments.py": NEW_GATEWAY, "tests/test_billing_payments.py": NEW_TESTS}[path]
        dest.write_text(body, encoding="utf-8", newline="\n")
        out_files.append(f"{path} (new placeholder, {len(body)} chars)")
    else:
        text = git("show", f"52416d8:{path}")  # pinned to the base commit: the code clone may be mid-flight
        patch = PATCHED[path]
        if patch is not None:
            text = patch(text)
            assert ("PLACEHOLDER of the records rehearsal" in text or "004_payments.sql" in text or "billing_payments_router" in text
                    or "version = 5" in text or "[1, 2, 3, 4]" in text), path
        dest.write_text(text, encoding="utf-8", newline="\n")
        out_files.append(f"{path} (52416d8 copy patched)" if patch is not None else f"{path} (52416d8 copy)")
assert sorted(p.relative_to(PH).as_posix() for p in PH.rglob("*") if p.is_file()) == sorted(ITEMFILES), "the placeholder folder holds exactly the item files"
out.append(f"placeholder item files under tmp/r122-w/tmp/r122-placehold: " + "; ".join(out_files))
out.append(f"lock of this run: item=AD-59 started {TODAY}T{LOCK_AT} (release of run 121 at {RELEASE}: gap {gap} minutes)")
out.append("default-suite log: " + (f"complete, {COLL}/{PASS}/{SKIP}/{SUB}, mtime lock + 39 minutes (finished mode)" if not RUNNING else "started only (--suite-running mode)"))
out.append("placeholder lab/model/automation logs written; sqlite-1.log, ruff.log, fp checks, sheet-write, write, guard, docshape, dupecheck, dry logs come from the REAL rehearsal steps")
print("\n".join(out))
print(f"r122-w ready under {WS}")
