"""Run 127: the document check of AD-59 after the page run — docs/BILLING-OPERATIONS.md, the repaired SAA-05 lines of the two status
documents, the page and the fifth journey against the repository, by command (made from r126m_doccheck.py by r127m_doccheck_make.py).
NAMES: every backticked span of the handbook and of the three changed status lines, every link target of those lines and
every «…» span of the handbook must exist in the repository: a file, a test id, a route, a commit, a status or SQLSTATE
code, a word of the code, the migrations, the tests, the static page, or the ledger and the archive of 44506d8.
STATEMENTS: every count and claim of the handbook's prose is measured here again, independently of how the text was written.
Runs on the working tree before the item commit and on the committed tree after it; the two outputs are identical from
line 2 on (nothing after line 1 depends on the mode).
Usage: r127m_doccheck.py <repo> <W> <out>   (exit 0 only when no name is missing and no statement fails)"""
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E, L = W / "evidence" / "AD-59", W / "logs"
IMPL, PR9, DOC = "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md", "docs/BILLING-OPERATIONS.md"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
PREV = "38ab5ce"  # the records commit of run 126: the state before this run (the sheet commit of run 127 may stand on it)
STATUS_LINES = {IMPL: (7, 85), PR9: (33,)}  # the lines naming AD-59
CHANGED_LINES = {IMPL: (7,), PR9: (33,)}  # the lines this run repairs
ITEM_FILES = [IMPL, PR9, DOC, "app/static/billing-desk.js", "tests/browser_billing.py"]
def _lf(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
PAGE, JOURNEY_FILE = _lf("app/static/billing-desk.js"), _lf("tests/browser_billing.py")
out = []


def say(line):
    out.append(line)
    print(line)


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


TEXT_SUFFIX = {".py", ".sql", ".json", ".js", ".css", ".html", ".txt", ".md", ".toml", ".yml", ".yaml"}
status = [line[3:].strip() for line in git("status", "--porcelain").splitlines() if line.strip()]
TREE = git("rev-parse", "--short", "HEAD").strip()
now = datetime.now()
say(f"tree {TREE} uncommitted={len(status)} | document check of AD-59 after the page run (the handbook, the repaired SAA-05 lines, the page and the fifth journey), "
    f"started {now:%H:%M:%S} on {now:%Y-%m-%d}")

FILES = {name: git("show", f"{PREV}:{name}").replace("\r\n", "\n") for name in (IMPL, PR9, LEDGER, ARCHIVE)}
TRACKED = git("ls-files").split()
BASENAMES = {Path(name).name for name in TRACKED}
corpus, static = [], []
for folder in ("app", "migrations", "tests", "catalog", "scripts"):
    for path in sorted((repo / folder).rglob("*")):
        if path.is_file() and path.suffix in TEXT_SUFFIX and "__pycache__" not in path.parts:
            text = path.read_bytes().decode("utf-8", errors="replace")
            corpus.append(text)
            if folder == "app" and "static" in path.parts:
                static.append(text)
CORPUS, STATIC = "\n".join(corpus), "\n".join(static)
BILL = {n: read(f"app/billing{n}.py") for n in ("", "_invoicing", "_balance", "_payments", "_models")}
SQL = {n: read(f"migrations/billing/{n}") for n in ("001_subscription.sql", "002_invoicing.sql", "003_balance.sql", "004_payments.sql", "005_refund_note.sql")}
ALLSQL = "\n".join(SQL.values())
doc = read(DOC)
doc_lines = {DOC: doc.split("\n"), IMPL: read(IMPL).split("\n"), PR9: read(PR9).split("\n")}

# --- names -------------------------------------------------------------------------------------------------------------------------------------------------
spans = []  # (kind, span, where)
for m in re.finditer(r"`([^`\n]+)`", doc):
    spans.append(("name", m.group(1), "BILLING-OPERATIONS.md"))
for m in re.finditer(r"«([^»\n]+)»", doc):
    spans.append(("phrase", m.group(1), "BILLING-OPERATIONS.md"))
for name, numbers in STATUS_LINES.items():
    for number in numbers:
        line = doc_lines[name][number - 1]
        for m in re.finditer(r"`([^`\n]+)`", line):
            spans.append(("name", m.group(1), f"{Path(name).name} L{number}"))
        for m in re.finditer(r"\]\(([^)#]+)\)", line):
            spans.append(("link", m.group(1), f"{Path(name).name} L{number}"))
        for m in re.finditer(r"«([^»\n]+)»", line):
            spans.append(("phrase", m.group(1), f"{Path(name).name} L{number}"))
TABLES = re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+\.\w+)", ALLSQL)
seen, names, missing = set(), [], []
for kind, span, where in spans:
    if (kind, span) in seen:
        continue
    seen.add((kind, span))
    s = span.strip()
    if kind == "link":
        ok, rule = (repo / "docs" / s).exists(), "link target from docs/"
    elif kind == "phrase":
        ok, rule = s in STATIC or s in FILES[LEDGER] or s in FILES[ARCHIVE], "phrase of the static page, the ledger or the archive"
    elif re.fullmatch(r"[0-9a-f]{7,40}", s):
        ok, rule = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", s + "^{commit}"], capture_output=True).returncode == 0, "commit of the repository"
    elif re.fullmatch(r"(?:GET|POST|PUT|DELETE) \S+", s):
        ok, rule = f'"{s.split(" ", 1)[1]}"' in CORPUS, "route path of the API"
    elif s.startswith("#/"):
        ok, rule = s in STATIC, "route of the page in the static files"
    elif s.startswith("$W/"):
        ok, rule = (W / s[3:]).exists(), "folder of the workspace"
    elif re.fullmatch(r"[a-z_]+\.[a-z_0-9]+", s) and s.split(".")[0] in {t.split(".")[1] for t in TABLES}:
        table, column = s.split(".")
        block = re.search(rf"CREATE TABLE (?:IF NOT EXISTS )?(?:public\.|amc_acl\.)?{table}\s*\((.*?)\n\);", ALLSQL, re.S)
        ok, rule = block is not None and (re.search(rf"\b{column}\s+\w", block.group(1)) is not None or f"ADD COLUMN {column} " in ALLSQL), "column of its table in the migrations"
    elif s.startswith("/"):
        ok, rule = f'"{s}"' in CORPUS or s in CORPUS or s in FILES[LEDGER], "route prefix of the API or a path the ledger names"
    elif s.startswith("tests/") and "::" in s:
        path, function = s.split("::", 1)
        ok, rule = (repo / path).exists() and re.search(rf"^def {re.escape(function)}\(", read(path), re.M) is not None, "test id of the repository"
    elif "/" in s or re.search(r"\.(?:py|sql|md|js|css|json|html)$", s):
        ok, rule = (repo / s).exists() or (s in TRACKED) or ("/" not in s and s in BASENAMES), "file of the repository"
    elif re.fullmatch(r"\d+", s):
        ok, rule = s in {"200", "201", "403", "404", "409", "422", "500", "42501", "55000"} and s in CORPUS, "status or SQLSTATE code of the code"
    else:
        ok, rule = s in CORPUS or s.rstrip("()") in CORPUS, "word of the code, the migrations, the tests or the ledger"
    names.append((kind, span, where, ok, rule))
    if not ok:
        missing.append((kind, span, where))
for kind, span, where, ok, rule in names:
    say(("ok   " if ok else "MISSING") + f" | {where} | {'«' + span[:70] + '»' if kind == 'phrase' else '`' + span[:70] + '`'} | {rule}")
say(f"NAMES: RESULT: names {len(names) - len(missing)} of {len(names)} names found")

# --- statements --------------------------------------------------------------------------------------------------------------------------------------------
results = []


def check(text, ok, detail=""):
    results.append(bool(ok))
    say(("ok   " if ok else "FAIL ") + "| " + text + (f" | {detail}" if detail and not ok else ""))


ROUTE = r'@router\.(?:get|post|put|delete)\(\s*"([^"]+)"'
ROUTES = {n: re.findall(ROUTE, BILL[n]) for n in ("", "_invoicing", "_balance", "_payments")}
check("the handbook's 23 routes: 6 in app/billing.py, 6 in app/billing_invoicing.py, 3 in app/billing_balance.py, 8 in app/billing_payments.py",
      [len(v) for v in ROUTES.values()] == [6, 6, 3, 8] and sum(len(v) for v in ROUTES.values()) == 23)
HAND_ROUTES = {m.group(2) for m in re.finditer(r"(GET|POST) (/[A-Za-z0-9_/{}.+-]+)", doc)}
check("every route the handbook names is a route of the four files, and every route of the four files is named in the handbook",
      HAND_ROUTES == {f"{path}" for v in ROUTES.values() for path in v}, sorted(HAND_ROUTES ^ {path for v in ROUTES.values() for path in v}))
check("five migrations; twelve data tables plus the version table; twelve tables with ROW LEVEL SECURITY enabled and eleven with FORCE",
      len(SQL) == 5 and len(TABLES) == 13 and TABLES[0] == "amc_acl.billing_versions"
      and len(re.findall(r"ENABLE ROW LEVEL SECURITY", ALLSQL)) == 12 and len(re.findall(r"FORCE ROW LEVEL SECURITY", ALLSQL)) == 11)
check("44 policies and 23 triggers in the five migrations",
      len(re.findall(r"CREATE POLICY (\w+)", ALLSQL)) == 44 and len(re.findall(r"CREATE TRIGGER (\w+)", ALLSQL)) == 23)
WRITERS = ["billing_tax_rate_add", "invoice_open_draft", "invoice_issue", "invoice_void", "credit_add", "payment_add", "refund_add", "refund_decide", "refund_record", "dunning_policy_set", "dunning_run"]
check("the eleven write functions the handbook names are functions of the migrations; the two helpers it calls internal exist and are not granted to the runtime role",
      all(re.search(rf"CREATE (?:OR REPLACE )?FUNCTION amc_acl\.{f}\(", ALLSQL) for f in WRITERS)
      and all(re.search(rf"REVOKE ALL ON FUNCTION amc_acl\.{f}\(", ALLSQL) for f in ("billing_covered", "billing_reconcile"))
      and all(re.search(rf"CREATE (?:OR REPLACE )?FUNCTION amc_acl\.{f}\(", ALLSQL) for f in ("billing_covered", "billing_reconcile")))
check("every trigger the handbook names is a trigger of the migrations and the advisory lock is taken in the write functions",
      all(re.search(rf"CREATE TRIGGER {t} ", ALLSQL) for t in ("subscription_step", "billing_invoice_step", "billing_credit_first", "billing_payment_first", "billing_refund_first"))
      and "pg_advisory_xact_lock" in ALLSQL and "SECURITY DEFINER" in ALLSQL)
CONTRACT = read("migrations/billing_contract.py")
check("the startup gate lets the API start only at the line [1, 2, 3, 4, 5]; each migration appends exactly one version",
      "== [1, 2, 3, 4, 5]" in CONTRACT and all(len(re.findall(r"INSERT INTO amc_acl\.billing_versions VALUES \((\d)\);", text)) == 1 for text in SQL.values()))
PLANS = re.search(r"PLANS = \{([^}]*)\}", BILL["_models"]).group(1)
check("three sandbox plans with their assumed prices in the SQLite model and in migration 002 (starter 199000, team 799000, scale 299000)",
      PLANS.count(": (") == 3 and all(p in PLANS and p in SQL["002_invoicing.sql"] for p in ("199000", "799000", "2990000")))
check("trial days 0 to 30; the default dunning days (3, 7, 14) in the code and in migration 004; policy days from 1 to 60, growing; the rate per mille from 0 to 1000",
      re.search(r"trial_days: int = Field\(default=0, ge=0, le=30\)", BILL[""]) is not None and "DEFAULT_RETRY_DAYS = (3, 7, 14)" in BILL["_payments"]
      and re.search(r"v_day1 := 3;\s+v_day2 := 7;\s+v_day3 := 14;", SQL["004_payments.sql"]) is not None
      and len(re.findall(r"CHECK \(day_\d BETWEEN 1 AND 60\)", SQL["004_payments.sql"])) == 3 and "day_1 < day_2" in SQL["004_payments.sql"]
      and "rate_per_mille BETWEEN 0 AND 1000" in SQL["002_invoicing.sql"])
check("the note of a decision is at most 160 characters in the API and in migration 005; the reference of a recording 1 to 80",
      'note: str = Field(default="", max_length=160)' in BILL["_payments"] and "decision_note varchar(160)" in SQL["005_refund_note.sql"]
      and "reference: str = Field(min_length=1, max_length=80)" in BILL["_payments"])
TEST = r"^def (test_\w+)"
COUNTS = {f: len(re.findall(TEST, read(f"tests/test_billing{f}.py"), re.M)) for f in ("", "_invoicing", "_balance", "_payments")}
JOURNEYS = len(re.findall(TEST, read("tests/browser_billing.py"), re.M))
check("test functions: 5 in tests/test_billing.py, 12 in tests/test_billing_invoicing.py, 11 in tests/test_billing_balance.py, 26 in tests/test_billing_payments.py; 5 Chromium journeys",
      [COUNTS[f] for f in ("", "_invoicing", "_balance", "_payments")] == [5, 12, 11, 26] and JOURNEYS == 5)
EVENTS = sorted(set(re.findall(r'"(billing\.[a-z_]+)"', "\n".join(BILL.values()))))
HAND_EVENTS = sorted(set(re.findall(r"`(billing\.[a-z_]+)`", doc)))
check("the fourteen audit events the handbook lists are exactly the billing events of the five modules", len(EVENTS) == 14 and HAND_EVENTS == EVENTS, (len(EVENTS), len(HAND_EVENTS)))
check("the decision note stands in the API (refund_view) and since run 127 on the page: one helper writes it as text, used in the row of a request and in the line under the payment; the handbook's sentence that the page shows it is true",
      "def refund_view(" in BILL["_payments"] and "decision_note" in BILL["_payments"]
      and "const decisionNote=r=>r.decision_note ? ' · ghi chú của quyết định: '+r.decision_note : '';" in PAGE and PAGE.count("decisionNote(r)") == 2
      and "textContent" in PAGE and "innerHTML" not in PAGE)
check("the fifth journey exists, names its three cases and asserts the words of the page and the heading that takes the focus",
      "def test_owner_reads_the_note_of_a_refund_decision_through_the_page(" in JOURNEY_FILE and JOURNEYS == 5
      and "The fifth journey (AD-59, the note of a decision)" in JOURNEY_FILE and 'lead = " · ghi chú của quyết định: "' in JOURNEY_FILE
      and "<b>ghi chú</b>" in JOURNEY_FILE and '"x" * 48' in JOURNEY_FILE and '"billing-refunds-title"' in JOURNEY_FILE
      and 'decide(first_reason, "Duyệt", sentence, "decide_to_note_ms")' in JOURNEY_FILE and 'decide(second_reason, "Từ chối", markup, "reject_to_note_ms")' in JOURNEY_FILE
      and 'decide(third_reason, "Duyệt", "", "decide_to_row_ms")' in JOURNEY_FILE)
check("the handbook's proof row of the page names the fifth journey once; the handbook and the status lines say five journeys and no sentence of the three documents says the page does not show the note",
      doc.count("tests/browser_billing.py::test_owner_reads_the_note_of_a_refund_decision_through_the_page") == 1
      and "| Trang hiện ghi chú của quyết định hoàn tiền:" in doc
      and all("năm hành trình Chromium" in text and "bốn hành trình" not in text for text in (doc, doc_lines[IMPL][6], doc_lines[PR9][32]))
      and all("trang chưa hiện ghi chú" not in text and "chưa hiện ghi chú" not in text for text in (doc, read(IMPL), read(PR9))))
check("the dates of the status lines run to 18/12/2026 (the day of the page)",
      "đến 18/12/2026 (mục `AD-59`)" in doc_lines[IMPL][6] and "đến 18/12/2026 (`AD-59`)" in doc_lines[PR9][32]
      and "đến 17/12/2026 (mục `AD-59`)" not in read(IMPL) and "đến 17/12/2026 (`AD-59`)" not in read(PR9))
check("the page is mounted for staff only and carries the title «Thuê bao và mức dùng»",
      "Thuê bao và mức dùng" in STATIC and "client_viewer" in read("app/static/billing-desk.js"))


def result_of(name):
    text = (L / name).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")
    return re.search(r"^RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", text, re.M)


MUT = {part: result_of(name) for part, name in (("one", "AD-59d-mutate.log"), ("two", "AD-59g-mut-lab-1.log"), ("three", "AD-59k-mut-lab-1.log"))}
check("mutations measured on the lab by runs 118, 121 and 125: part one 10 of 10, part two 17 of 17, part three 36 of 36 killed, three controls green each",
      all(MUT.values()) and [(m.group(1), m.group(2), m.group(3), m.group(4)) for m in MUT.values()] == [("10", "10", "3", "3"), ("17", "17", "3", "3"), ("36", "36", "3", "3")])
LABELS = dict(line.split("=", 1) for line in (E / "labels-125.txt").read_text(encoding="utf-8").strip().split("\n") if "=" in line)
check("the floor the handbook quotes (1319 collected, 798 passed, 521 skipped, 43 subtests on tree 13eddc9) is the floor labels-125.txt holds",
      LABELS["FLOOR"] == "1319/798/521/43" and LABELS["ITEM_COMMIT"] == "13eddc9" and LABELS["MUTATIONS"] == "36/36")
SV = re.search(r"^(\d+) passed, (\d+) skipped in [\d.]+s", (L / "AD-59k-sqlite-1.log").read_bytes().decode("utf-8", errors="replace"), re.M)
LV = re.search(r"^(\d+) passed in [\d.]+s", (L / "AD-59k-lab-1.log").read_bytes().decode("utf-8", errors="replace"), re.M)
check("the targeted numbers the handbook quotes (run 125): SQLite 42 passed 48 skipped, PostgreSQL lab 90 passed",
      SV and LV and (SV.group(1), SV.group(2), LV.group(1)) == ("42", "48", "90"))
HEADINGS = re.findall(r"^## (.+)$", doc, re.M)
check("the handbook has the five sections of docs/PR16-ONBOARDING.md in its order and a title naming AD-08, AD-59 and SAA-05",
      HEADINGS == ["Hành trình và trạng thái", "Lưu trữ và nâng cấp", "API, giao diện và ma trận quyền", "Mô hình đe dọa và ranh giới vận hành", "Nghiệm thu và bằng chứng"]
      and doc.startswith("# Thanh toán giả định, hóa đơn, hoàn tiền và nhắc nợ trong sandbox (AD-08, AD-59; module SAA-05)\n"))
check("the handbook says what is out of scope, that the page shows the note of a decision, and what remains before closing",
      "Không gọi mạng" in doc and "trang hiện ghi chú đó" in doc and "Việc còn lại của `AD-59` trước khi đóng" in doc and "Chưa có nghiệm thu L4" in doc)
for name, numbers in STATUS_LINES.items():
    before = FILES[name].split("\n")
    after = doc_lines[name]
    changed = [i for i, (a, b) in enumerate(zip(before, after), 1) if a != b]
    check(f"{Path(name).name}: the lines naming AD-59 are still {list(numbers)} (same number of lines) and only {list(CHANGED_LINES[name])} differ from {PREV}",
          len(before) == len(after) and changed == list(CHANGED_LINES[name]) and [i for i, line in enumerate(after, 1) if "AD-59" in line] == list(numbers), changed)
    linked = [n for n in numbers if "](" in before[n - 1]]
    check(f"{Path(name).name}: the changed lines that carry links ({linked}) link the handbook and name it once",
          linked and all(f"](BILLING-OPERATIONS.md)" in after[n - 1] and after[n - 1].count("BILLING-OPERATIONS.md") == 1 for n in linked))
    rows = [n for n in numbers if after[n - 1].startswith("|")]
    for n in rows:
        cells_now = [c.strip() for c in after[n - 1].strip().strip("|").split("|")]
        cells_before = [c.strip() for c in before[n - 1].strip().strip("|").split("|")]
        check(f"{Path(name).name} L{n}: the table row keeps {len(cells_before)} cells, no cell empty, the first cell unchanged",
              len(cells_now) == len(cells_before) and all(cells_now) and cells_now[0] == cells_before[0])
READERS = [name for name in TRACKED if name.startswith("tests/") and name.endswith(".py")
           and any(k in (repo / name).read_text(encoding="utf-8", errors="replace") for k in ("BILLING-OPERATIONS", "IMPLEMENTATION_STATUS", "PR9-TRACEABILITY"))]
check("no test reads the content of the three documents", not READERS, READERS)
TREE_TEXT = ("the handbook, the two repaired status documents, the page and the journey are the whole change of this run on top of the sheet commit "
             "(uncommitted on the working tree; the only commit on the sheet commit when committed, or on 38ab5ce in a rehearsal without the sheet)")
BETWEEN = sorted(git("diff", "--name-only", f"{PREV}..HEAD").split())
if status:
    check(TREE_TEXT, sorted(status) == sorted(ITEM_FILES) and BETWEEN in ([], [LEDGER]), (status, BETWEEN))
else:
    COUNT = git("rev-list", f"{PREV}..HEAD").count("\n")
    check(TREE_TEXT, (COUNT == 2 and BETWEEN == sorted([LEDGER] + ITEM_FILES) and sorted(git("diff", "--name-only", "HEAD~1..HEAD").split()) == sorted(ITEM_FILES)
                      and git("rev-parse", "--short", "HEAD~2").strip() == PREV)
          or (COUNT == 1 and BETWEEN == sorted(ITEM_FILES)), (COUNT, BETWEEN))
COMMITS = sorted(set(re.findall(r"`([0-9a-f]{7})`", doc)))
check("every commit the handbook names is an ancestor of HEAD", COMMITS and all(subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", c, "HEAD"], capture_output=True).returncode == 0 for c in COMMITS), COMMITS)
RESTORE = [p.name for p in E.rglob("*") if re.search(r"restore|rollback|khoi.?phuc", p.name, re.I)]
check("no restore rehearsal of the billing line stands in evidence/AD-59 (the handbook says none was recorded)", not RESTORE, RESTORE)
failed = results.count(False)
say(f"RESULT: names {len(names) - len(missing)} of {len(names)} names found; statement checks {len(results) - failed} ok, {failed} failed" + ("; MISSING NAMES" if missing else ""))
OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
sys.exit(0 if not failed and not missing else 1)
