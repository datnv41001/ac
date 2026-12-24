"""Run 129: the document check of the closing of AD-59 — docs/BILLING-OPERATIONS.md and the SAA-05 lines of the two status
documents against the repository, the logs and the facts files, by command (the interface and output shape of run 126's
check). NAMES: every backticked span of the handbook and of the three changed status lines, every link target of those
lines and every «…» span of the handbook and the changed lines must exist in the repository: a file, a test id, a route,
a commit, a status or SQLSTATE code, a word of the code, the migrations, the tests, the static page, or the ledger and
the archive of 253e07b. STATEMENTS: every count and claim the patch wrote is measured here again, independently of how
the text was written: the eight new texts D1-D8 once each, the four stale phrases gone, the closing day, run 128 of
18/12/2026 on tree b17a914 with 1319/1310/3/0/6/43 and journeys 37/60/54/2/4 from the facts file, the three pg failures
the known ones of AD-44, the five journeys of tests/browser_billing.py green, the two red journeys of other modules
(the product-guide one new since run 113), the mutation figures 10/10, 17/17, 36/36 from the three logs, and the code
statements of the model that still hold.
Runs on the working tree before the item commit and on the committed tree after it; the two outputs are identical from
line 2 on (nothing after line 1 depends on the mode). It reads the facts file, Git and the logs through the W it is
given (the real W is read-only; a rehearsal may pass a temporary W).
Usage: r129_doccheck.py <repo> <W> <out> [--day DD/MM/YYYY]   (exit 0 only when no name is missing and no statement fails)"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rest = sys.argv[4:]
DAY_ARG = None
if "--day" in rest:
    i = rest.index("--day")
    DAY_ARG = rest[i + 1]
    assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", DAY_ARG), DAY_ARG
    rest = rest[:i] + rest[i + 2:]
assert not rest, rest
DAY = DAY_ARG or f"{datetime.now():%d/%m/%Y}"
E, L = W / "evidence" / "AD-59", W / "logs"
IMPL, PR9, DOC = "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md", "docs/BILLING-OPERATIONS.md"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
PREV = "253e07b"  # the records commit of run 128: the state of the three documents before this run
STATUS_LINES = {IMPL: (7, 85), PR9: (33,)}  # the lines naming AD-59
CHANGED_LINES = {IMPL: (7, 85), PR9: (33,)}  # the lines this run changes
MEASURED = "b17a914"
out = []


def say(line):
    out.append(line)
    print(line)


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


def read_opt(path):
    try:
        return path.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")
    except OSError:
        return None


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


TEXT_SUFFIX = {".py", ".sql", ".json", ".js", ".css", ".html", ".txt", ".md", ".toml", ".yml", ".yaml"}
status = [line[3:].strip() for line in git("status", "--porcelain").splitlines() if line.strip()]
TREE = git("rev-parse", "--short", "HEAD").strip()
now = datetime.now()
say(f"tree {TREE} uncommitted={len(status)} | document check of AD-59 (the closing: the three documents patched on {PREV}), "
    f"started {now:%H:%M:%S} on {now:%Y-%m-%d}")

FACTS = json.loads((E / "closing-facts-128.json").read_text(encoding="utf-8"))
PGF, JF = FACTS["pg"], FACTS["journeys"]
assert (FACTS["run"], FACTS["day"], FACTS["head"]) == (128, "18/12/2026", MEASURED), (FACTS["run"], FACTS["day"], FACTS["head"])
assert FACTS["next_run"] == 129 and FACTS["floor_tree"] == "b850d68" and FACTS["floor"] == [1319, 798, 521, 43]
assert (PGF["collected"], PGF["passed"], PGF["failed"], PGF["skipped"], PGF["subtests"]) == (1319, 1310, 3, 6, 43)
assert PGF["new_failed"] == [] and PGF["failed_ids"] == PGF["known_failed"] and len(PGF["known_failed"]) == 3
assert (JF["files"], JF["collected"], JF["passed"], JF["failed"], JF["skipped"]) == (37, 60, 54, 2, 4)
assert JF["audit_red"] == 2
F113 = json.loads((W / "evidence" / "AD-60" / "closing-facts-113.json").read_text(encoding="utf-8"))
assert (F113["run"], F113["day"]) == (113, "15/12/2026"), (F113["run"], F113["day"])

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
JOURNEY_FILE = read("tests/browser_billing.py")
JOURNEYS = len(re.findall(TEST, JOURNEY_FILE, re.M))
check("test functions: 5 in tests/test_billing.py, 12 in tests/test_billing_invoicing.py, 11 in tests/test_billing_balance.py, 26 in tests/test_billing_payments.py; 5 Chromium journeys",
      [COUNTS[f] for f in ("", "_invoicing", "_balance", "_payments")] == [5, 12, 11, 26] and JOURNEYS == 5)
EVENTS = sorted(set(re.findall(r'"(billing\.[a-z_]+)"', "\n".join(BILL.values()))))
HAND_EVENTS = sorted(set(re.findall(r"`(billing\.[a-z_]+)`", doc)))
check("the fourteen audit events the handbook lists are exactly the billing events of the five modules", len(EVENTS) == 14 and HAND_EVENTS == EVENTS, (len(EVENTS), len(HAND_EVENTS)))
PAGE = read("app/static/billing-desk.js")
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
      "Thuê bao và mức dùng" in STATIC and "client_viewer" in PAGE)

def result_of(name):
    text = read_opt(L / name)
    if text is None:
        return None
    return re.search(r"^RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", text, re.M)


MUT = {part: result_of(name) for part, name in (("one", "AD-59d-mutate.log"), ("two", "AD-59g-mut-lab-1.log"), ("three", "AD-59k-mut-lab-1.log"))}
check("mutations measured on the lab by runs 118, 121 and 125 (AD-59d-mutate.log, AD-59g-mut-lab-1.log, AD-59k-mut-lab-1.log): part one 10 of 10, part two 17 of 17, part three 36 of 36 killed, three controls green each",
      all(MUT.values()) and [(m.group(1), m.group(2), m.group(3), m.group(4)) for m in MUT.values()] == [("10", "10", "3", "3"), ("17", "17", "3", "3"), ("36", "36", "3", "3")],
      {k: (None if v is None else v.group(1, 2, 3, 4)) for k, v in MUT.items()})
LABELS_TEXT = read_opt(W / "evidence" / "AD-59" / "labels-125.txt")
LABELS = dict(line.split("=", 1) for line in (LABELS_TEXT or "").strip().split("\n") if "=" in line)
check("the floor the handbook quotes (1319 collected, 798 passed, 521 skipped, 43 subtests on tree 13eddc9) is the floor labels-125.txt holds",
      LABELS.get("FLOOR") == "1319/798/521/43" and LABELS.get("ITEM_COMMIT") == "13eddc9" and LABELS.get("MUTATIONS") == "36/36", LABELS)
M_FLOOR = re.findall(r"trên cây `([0-9a-f]{7})` \(lượt 125, ngày 17/12/2026\): (\d+) thu thập, (\d+) đạt, (\d+) bỏ qua, (\d+) subtest", doc)
check("the floor numbers of the «Sàn PostgreSQL» paragraph (1319 collected, 798 passed, 521 skipped, 43 subtests) are the floor of the facts file of run 128",
      len(M_FLOOR) == 1 and tuple(map(int, M_FLOOR[0][1:])) == tuple(FACTS["floor"]), (M_FLOOR, FACTS["floor"]))
SV = re.search(r"^(\d+) passed, (\d+) skipped in [\d.]+s", read_opt(L / "AD-59k-sqlite-1.log") or "", re.M)
LV = re.search(r"^(\d+) passed in [\d.]+s", read_opt(L / "AD-59k-lab-1.log") or "", re.M)
check("the targeted numbers the handbook quotes (run 125): SQLite 42 passed 48 skipped, PostgreSQL lab 90 passed",
      SV is not None and LV is not None and (SV.group(1), SV.group(2), LV.group(1)) == ("42", "48", "90"))
HEADINGS = re.findall(r"^## (.+)$", doc, re.M)
check("the handbook has the five sections of docs/PR16-ONBOARDING.md in its order and a title naming AD-08, AD-59 and SAA-05",
      HEADINGS == ["Hành trình và trạng thái", "Lưu trữ và nâng cấp", "API, giao diện và ma trận quyền", "Mô hình đe dọa và ranh giới vận hành", "Nghiệm thu và bằng chứng"]
      and doc.startswith("# Thanh toán giả định, hóa đơn, hoàn tiền và nhắc nợ trong sandbox (AD-08, AD-59; module SAA-05)\n"))
check("the handbook says what is out of scope, that the page shows the note of a decision, and that the L4 acceptance is not there yet",
      "Không gọi mạng" in doc and "trang hiện ghi chú đó" in doc and "Chưa có nghiệm thu L4" in doc and "nghiệm thu L4 chưa có" in doc)

# --- the closing: the eight new texts, the stale phrases, the facts of run 128 --------------------------------------------------------------------------------
D1_NEW = (f"`AD-59` đóng ở mức L3 trong lab (ngày {DAY}, lượt 129 của sổ điều hành): ba phần sandbox có mã, phép thử trên SQLite và trên PostgreSQL lab, giao diện kiểm ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím; "
          "đột biến nhánh `except` và nhánh từ chối đo trên lab: phần một 10 trên 10, phần hai 17 trên 17, phần ba 36 trên 36 bị bắt, mỗi lần ba phép đối chứng không đổi gì thì xanh; hành trình nghiệm thu cố định của ba phần ghi ở lưu trữ phần B của `docs/AMC-AUTO-DEV-ARCHIVE.md`; "
          f"bộ PostgreSQL đầy đủ chạy lại ở lượt 128 trên cây `{MEASURED}` với {PGF['passed']} đạt, {PGF['failed']} lỗi đã biết của AD-44, {len(PGF['new_failed'])} lỗi mới, {PGF['skipped']} bỏ qua; năm hành trình Chromium của hạng mục đạt trên nhánh lab ở lượt 128; "
          "hai hành trình của module khác đỏ ở kiểm độ tương phản (một hành trình đỏ mới kể từ lượt 113: đo lại ở lượt 129 cho thấy phép kiểm đọc màu ngay khi chuyển từ sáng sang tối, trước khi giao diện chuyển xong; chờ trang đứng yên thì đạt — lỗi thời điểm đo của phép kiểm, chưa sửa), đã ghi ở mục 11 của sổ điều hành. Chưa có nghiệm thu L4, chưa bật production.")
D2_NEW = (f"Bộ PostgreSQL đầy đủ chạy lại ở lượt 128 (ngày {FACTS['day']}) trên cây `{MEASURED}` của lab dựng lại ngày 17/12/2026: {PGF['collected']} thu thập, {PGF['passed']} đạt, {PGF['failed']} lỗi (ba phép thử đã biết của AD-44), {PGF['skipped']} bỏ qua, {PGF['subtests']} subtest đạt; "
          f"{JF['files']} tệp hành trình chạy lại ở lượt 128: {JF['collected']} phép thử thu thập, {JF['passed']} đạt, {JF['failed']} lỗi là kiểm độ tương phản của module khác, {JF['skipped']} bỏ qua (dòng «Bộ đầy đủ có PostgreSQL» của sổ điều hành).")
D3_NEW = (f"`AD-59` đóng ở mức L3 trong lab ở lượt 129 của sổ điều hành (ngày {DAY}): mức đóng đứng trên hai số đo của lượt 128 (bộ PostgreSQL đầy đủ và toàn bộ hành trình trên nhánh lab, trên cây `{MEASURED}` có mã bằng cây của lượt đóng) "
          "và trên phép đối chiếu từng tiêu chí của phiếu bằng lệnh ở lượt đóng (phiếu, kết quả và thách thức phản biện ở lưu trữ phần E của `docs/AMC-AUTO-DEV-ARCHIVE.md`). "
          "Việc còn lại chờ chủ dự án hoặc nghiệm thu: «từ chối phải có ghi chú», phạm vi bảng điều khiển `/operator/*`, nhà cung cấp thanh toán thật, hóa đơn điện tử theo luật, thuế theo thị trường; nghiệm thu L4 chưa có.")
D4_NEW = f"mục `AD-08` đóng ở mức L3 trong lab, mục `AD-59` đóng ở mức L3 trong lab (ngày {DAY}).**"
D5_NEW = f"Phần sandbox của mục `AD-59` (đóng ở mức L3 trong lab ngày {DAY}):"
D6_NEW = (f"Bộ PostgreSQL đầy đủ chạy lại ở lượt 128 trên cây `{MEASURED}` của lab dựng lại ngày 17/12/2026 ({PGF['passed']} đạt, {PGF['failed']} lỗi đã biết của AD-44, {PGF['skipped']} bỏ qua, {len(PGF['new_failed'])} lỗi mới) "
          f"và {JF['files']} tệp hành trình chạy lại trên nhánh lab ở lượt 128 ({JF['passed']} đạt, {JF['skipped']} bỏ qua, {JF['failed']} lỗi là kiểm độ tương phản của module khác), nên mục `AD-59` ghi «đóng ở mức L3 trong lab».")
D7_NEW = f"của SAA-05 ở mục `AD-59` (đóng ở mức L3 trong lab ngày {DAY}), sự cố"
D8_NEW = (f"phần sandbox còn lại ở mục `AD-59` (đóng ở mức L3 trong lab ngày {DAY}): giá giả định và hóa đơn với tỷ lệ thuế của tenant, xem trước tính tiền theo tỷ lệ, dùng thử, tín dụng, cổng thanh toán giả định với hoàn tiền và nhắc nợ "
          f"(phép thử trên SQLite và PostgreSQL lab, năm hành trình Chromium; bộ PostgreSQL đầy đủ chạy lại ở lượt 128 trên cây `{MEASURED}` với {PGF['passed']} đạt, {PGF['failed']} lỗi đã biết của AD-44, {PGF['skipped']} bỏ qua, {len(PGF['new_failed'])} lỗi mới);")
for label, text, where in (("D1", D1_NEW, doc), ("D2", D2_NEW, doc), ("D3", D3_NEW, doc), ("D4", D4_NEW, read(IMPL)), ("D5", D5_NEW, read(IMPL)),
                           ("D6", D6_NEW, read(IMPL)), ("D7", D7_NEW, read(IMPL)), ("D8", D8_NEW, read(PR9))):
    check(f"{label}: the new text of the closing is in its document exactly once", where.count(text) == 1, where.count(text))
check("no sentence of the three documents still says AD-59 is in progress or not closed: «`AD-59` đang làm», «(đang làm, chưa đóng», «Chưa làm:» and «trước khi đóng ở mức L3» occur in none of them",
      all(phrase not in text for text in (doc, read(IMPL), read(PR9)) for phrase in ("`AD-59` đang làm", "(đang làm, chưa đóng", "Chưa làm:", "trước khi đóng ở mức L3")),
      [phrase for phrase in ("`AD-59` đang làm", "(đang làm, chưa đóng", "Chưa làm:", "trước khi đóng ở mức L3")
       if any(phrase in text for text in (doc, read(IMPL), read(PR9)))])
DAY_HITS = (re.findall(r"\(ngày (\d{2}/\d{2}/\d{4}), lượt 129 của sổ điều hành\)", doc)
            + re.findall(r"ở lượt 129 của sổ điều hành \(ngày (\d{2}/\d{2}/\d{4})\)", doc)
            + re.findall(r"mục `AD-59` đóng ở mức L3 trong lab \(ngày (\d{2}/\d{2}/\d{4})\)\.\*\*", read(IMPL))
            + re.findall(r"Phần sandbox của mục `AD-59` \(đóng ở mức L3 trong lab ngày (\d{2}/\d{2}/\d{4})\):", read(IMPL))
            + re.findall(r"\(đóng ở mức L3 trong lab ngày (\d{2}/\d{2}/\d{4})\), sự cố", read(IMPL))
            + re.findall(r"\(đóng ở mức L3 trong lab ngày (\d{2}/\d{2}/\d{4})\):", read(PR9)))
check(f"the day of the closing written in D1, D3, D4, D5, D7 and D8 (six places) is {DAY} (--day or today)",
      len(DAY_HITS) == 6 and all(d == DAY for d in DAY_HITS), (len(DAY_HITS), DAY_HITS))
M_DOC1 = re.findall(r"bộ PostgreSQL đầy đủ chạy lại ở lượt (\d+) trên cây `([0-9a-f]{7})` với (\d+) đạt, (\d+) lỗi đã biết của AD-44, (\d+) lỗi mới, (\d+) bỏ qua; năm hành trình Chromium của hạng mục đạt trên nhánh lab ở lượt (\d+)", doc)
M_DOC2 = re.findall(r"Bộ PostgreSQL đầy đủ chạy lại ở lượt (\d+) \(ngày (\d{2}/\d{2}/\d{4})\) trên cây `([0-9a-f]{7})` của lab dựng lại ngày 17/12/2026: (\d+) thu thập, (\d+) đạt, (\d+) lỗi \(ba phép thử đã biết của AD-44\), (\d+) bỏ qua, (\d+) subtest đạt; (\d+) tệp hành trình chạy lại ở lượt (\d+): (\d+) phép thử thu thập, (\d+) đạt, (\d+) lỗi là kiểm độ tương phản của module khác, (\d+) bỏ qua", doc)
M_IMPL = re.findall(r"Bộ PostgreSQL đầy đủ chạy lại ở lượt (\d+) trên cây `([0-9a-f]{7})` của lab dựng lại ngày 17/12/2026 \((\d+) đạt, (\d+) lỗi đã biết của AD-44, (\d+) bỏ qua, (\d+) lỗi mới\) và (\d+) tệp hành trình chạy lại trên nhánh lab ở lượt (\d+) \((\d+) đạt, (\d+) bỏ qua, (\d+) lỗi là kiểm độ tương phản của module khác\)", read(IMPL))
M_PR9 = re.findall(r"năm hành trình Chromium; bộ PostgreSQL đầy đủ chạy lại ở lượt (\d+) trên cây `([0-9a-f]{7})` với (\d+) đạt, (\d+) lỗi đã biết của AD-44, (\d+) bỏ qua, (\d+) lỗi mới\);", read(PR9))
check("the numbers of the new texts of D1, D2, D6 and D8 (run 128 on 18/12/2026, tree b17a914: 1319 collected, 1310 passed, 3 known failed, 0 new, 6 skipped, 43 subtests; journeys 37 files, 60 collected, 54 passed, 2 failed, 4 skipped) equal the facts file",
      len(M_DOC1) == 1 and len(M_DOC2) == 1 and len(M_IMPL) == 1 and len(M_PR9) == 1
      and tuple(map(int, (M_DOC1[0][0], M_DOC1[0][2], M_DOC1[0][3], M_DOC1[0][4], M_DOC1[0][5], M_DOC1[0][6]))) == (128, PGF["passed"], PGF["failed"], len(PGF["new_failed"]), PGF["skipped"], 128)
      and M_DOC1[0][1] == MEASURED
      and tuple(map(int, (M_DOC2[0][0], M_DOC2[0][3], M_DOC2[0][4], M_DOC2[0][5], M_DOC2[0][6], M_DOC2[0][7], M_DOC2[0][8], M_DOC2[0][10], M_DOC2[0][11], M_DOC2[0][12], M_DOC2[0][13]))) == (128, PGF["collected"], PGF["passed"], PGF["failed"], PGF["skipped"], PGF["subtests"], JF["files"], JF["collected"], JF["passed"], JF["failed"], JF["skipped"])
      and M_DOC2[0][1] == FACTS["day"] and M_DOC2[0][2] == MEASURED and M_DOC2[0][9] == "128"
      and tuple(map(int, (M_IMPL[0][0], M_IMPL[0][2], M_IMPL[0][3], M_IMPL[0][4], M_IMPL[0][5], M_IMPL[0][6], M_IMPL[0][8], M_IMPL[0][9], M_IMPL[0][10]))) == (128, PGF["passed"], PGF["failed"], PGF["skipped"], len(PGF["new_failed"]), JF["files"], JF["passed"], JF["skipped"], JF["failed"])
      and M_IMPL[0][1] == MEASURED and M_IMPL[0][7] == "128"
      and tuple(map(int, (M_PR9[0][0], M_PR9[0][2], M_PR9[0][3], M_PR9[0][4], M_PR9[0][5]))) == (128, PGF["passed"], PGF["failed"], PGF["skipped"], len(PGF["new_failed"]))
      and M_PR9[0][1] == MEASURED,
      (len(M_DOC1), len(M_DOC2), len(M_IMPL), len(M_PR9), M_DOC1[0] if len(M_DOC1) == 1 else None, M_DOC2[0] if len(M_DOC2) == 1 else None, M_IMPL[0] if len(M_IMPL) == 1 else None, M_PR9[0] if len(M_PR9) == 1 else None))
check(f"the measured tree written in the new texts is the head of the facts file: `{MEASURED}` once in each status document and three times in the handbook",
      FACTS["head"] == MEASURED and doc.count(f"`{MEASURED}`") == 3 and read(IMPL).count(f"`{MEASURED}`") == 1 and read(PR9).count(f"`{MEASURED}`") == 1,
      (FACTS["head"], doc.count(f"`{MEASURED}`"), read(IMPL).count(f"`{MEASURED}`"), read(PR9).count(f"`{MEASURED}`")))
NONDOCS = subprocess.run(["git", "-C", str(repo), "diff", "--name-only", MEASURED, "HEAD", "--", ".", ":!docs"], capture_output=True, encoding="utf-8")
check("the code tree equals the measured tree: git diff --name-only b17a914 HEAD -- . ':!docs' is empty",
      NONDOCS.returncode == 0 and NONDOCS.stdout.strip() == "", (NONDOCS.returncode, NONDOCS.stdout.split()))
check("the three pg failures are exactly the known failures of AD-44 and pg.new_failed is empty (facts of run 128)",
      PGF["failed_ids"] == PGF["known_failed"] and PGF["new_failed"] == [] and len(PGF["known_failed"]) == 3 and all("postgres" in f or "production" in f for f in PGF["known_failed"]), PGF["known_failed"])
COLLECT = read_opt(W / "tmp" / "r128-journey-collected.txt")
BILL_FUNCS = re.findall(r"^def (test_\w+)", JOURNEY_FILE, re.M)
BILL_IDS = [f"tests/browser_billing.py::{f}[sqlite]" for f in BILL_FUNCS]
COLLECT_BILL = sorted(line.strip() for line in (COLLECT or "").split("\n") if line.strip().startswith("tests/browser_billing.py::"))
check("the five test functions of tests/browser_billing.py exist in the repository, are the five ids of the journeys arm of run 128, and none of them is red or skipped",
      JOURNEYS == 5 and COLLECT is not None and COLLECT_BILL == sorted(BILL_IDS)
      and not any(i in JF["failed_ids"] or i in JF["skipped_ids"] for i in BILL_IDS + [f"tests/browser_billing.py::{f}" for f in BILL_FUNCS]),
      (JOURNEYS, COLLECT_BILL, BILL_IDS))
check("the two red journeys of run 128 are exactly the product-guide and the storyboard ids, none under tests/browser_billing.py, and the four skipped are strategy journeys of other modules",
      JF["failed_ids"] == ["tests/browser_product_guide.py::test_guide_in_live_studio", "tests/browser_storyboard_workforce.py::test_staff_read_checked_content_handoff"]
      and not any(i.startswith("tests/browser_billing.py::") for i in JF["failed_ids"] + JF["skipped_ids"])
      and len(JF["skipped_ids"]) == 4 and all(s.startswith("tests/browser_strategy_") for s in JF["skipped_ids"]), (JF["failed_ids"], JF["skipped_ids"]))
JL113 = F113.get("lab_journeys", {}).get("failed", [])
check("«một hành trình đỏ mới kể từ lượt 113»: the product-guide id is absent from lab_journeys.failed of run 113 while the storyboard id is present there",
      "tests/browser_product_guide.py::test_guide_in_live_studio" not in JL113 and "tests/browser_storyboard_workforce.py::test_staff_read_checked_content_handoff" in JL113, JL113)
PROBE_TEXTS = [read_opt(W / "tmp" / f"r129m-probe-seq-{n}.json") for n in (1, 2, 3)]
PROBE_RUNS = []
for probe_text in PROBE_TEXTS:
    if probe_text is not None:
        try:
            PROBE_RUNS.extend(json.loads(probe_text).get("runs", []))
        except ValueError:
            pass
PROBE_SENTENCE = "phép kiểm đọc màu ngay khi chuyển từ sáng sang tối, trước khi giao diện chuyển xong; chờ trang đứng yên thì đạt — lỗi thời điểm đo của phép kiểm, chưa sửa"
check("timing probe (r129m-probe-seq-1.json … r129m-probe-seq-3.json of W/tmp): 18 captures; «immediate.failed» non-empty in exactly 6 of them and «after_1_5_s.failed» in exactly 0; every capture's «immediate.checked» is 20; the handbook names this measurement in D1 once",
      len(PROBE_TEXTS) == 3 and all(t is not None for t in PROBE_TEXTS) and len(PROBE_RUNS) == 18
      and sum(1 for cap in PROBE_RUNS if cap.get("immediate", {}).get("failed")) == 6
      and sum(1 for cap in PROBE_RUNS if cap.get("after_1_5_s", {}).get("failed")) == 0
      and all(cap.get("immediate", {}).get("checked") == 20 for cap in PROBE_RUNS)
      and doc.count(PROBE_SENTENCE) == 1,
      (len(PROBE_TEXTS), sum(t is not None for t in PROBE_TEXTS), len(PROBE_RUNS),
       sum(1 for cap in PROBE_RUNS if cap.get("immediate", {}).get("failed")),
       sum(1 for cap in PROBE_RUNS if cap.get("after_1_5_s", {}).get("failed")),
       all(cap.get("immediate", {}).get("checked") == 20 for cap in PROBE_RUNS), doc.count(PROBE_SENTENCE)))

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
              len(cells_now) == len(cells_before) and all(cells_now) and cells_now[0] == cells_before[0],
              (len(cells_now), len(cells_before), cells_now[0] if cells_now else None))
ROW9 = [c.strip() for c in doc_lines[PR9][32].strip().strip("|").split("|")]
check("PR9-TRACEABILITY.md L33: the status cell `in_progress` and the last cell «mở» stay (the business acceptance L4 is not reached)",
      len(ROW9) == 6 and ROW9[2] == "in_progress" and ROW9[5] == "mở", (len(ROW9), ROW9[2] if len(ROW9) > 2 else None, ROW9[5] if len(ROW9) > 5 else None))
READERS = [name for name in TRACKED if name.startswith("tests/") and name.endswith(".py")
           and any(k in (repo / name).read_text(encoding="utf-8", errors="replace") for k in ("BILLING-OPERATIONS", "IMPLEMENTATION_STATUS", "PR9-TRACEABILITY"))]
check("no test reads the content of the three documents", not READERS, READERS)
TREE_TEXT = "the three documents are the whole change of this run (uncommitted on the working tree; when committed the only change on 253e07b, or a pristine clone before the patch)"
if status:
    check(TREE_TEXT, sorted(status) == sorted([IMPL, PR9, DOC]), status)
else:
    BETWEEN = sorted(git("diff", "--name-only", f"{PREV}..HEAD").split())
    COUNT = git("rev-list", f"{PREV}..HEAD").count("\n")
    check(TREE_TEXT, (COUNT == 1 and BETWEEN == sorted([IMPL, PR9, DOC])) or (COUNT == 0 and not BETWEEN), (COUNT, BETWEEN))
COMMITS = sorted(set(re.findall(r"`([0-9a-f]{7})`", doc)))
check("every commit the handbook names is an ancestor of HEAD", COMMITS and all(subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", c, "HEAD"], capture_output=True).returncode == 0 for c in COMMITS), COMMITS)
RESTORE = [p.name for p in E.rglob("*") if re.search(r"restore|rollback|khoi.?phuc", p.name, re.I)]
check("no restore rehearsal of the billing line stands in evidence/AD-59 (the handbook says none was recorded)", not RESTORE, RESTORE)
failed = results.count(False)
say(f"RESULT: names {len(names) - len(missing)} of {len(names)} names found; statement checks {len(results) - failed} ok, {failed} failed" + ("; MISSING NAMES" if missing else ""))
OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
sys.exit(0 if not failed and not missing else 1)
