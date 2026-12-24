"""Run 112: check the MKT-14 line of the two status documents against the repository and the logs, by command.
NAMES: every backticked span of the changed lines (the lines that name AD-60) and every link target of those lines must exist in the
repository. STATEMENTS: every number and claim of the new text is measured here again, independently of the patch tool.
Runs on the working tree before the commit and on the committed tree after it; the two outputs must be identical.
Usage: r112_doccheck.py <repo> <W> <out>   (prints the NAMES lines, one line per statement, then RESULT)"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

repo, W, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E, L = W / "evidence" / "AD-60", W / "logs"
PREV = "9e87ea2"
IMPL, PR9 = "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
out = []


def say(line):
    out.append(line)
    print(line)


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


docs = {IMPL: read(IMPL), PR9: read(PR9)}
CHANGED = {IMPL: [9, 100], PR9: [59]}
where = {n: [i for i, line in enumerate(t.split("\n"), 1) if "AD-60" in line] for n, t in docs.items()}
assert where == CHANGED, where
CODE = read("app/influence.py") + read("app/influence_execution.py") + read("app/influence_execution_models.py") + read("app/static/influence-desk.js")
SQL = "\n".join(read("migrations/influence/" + n) for n in ("001_briefs.sql", "002_execution.sql", "003_drafts.sql", "004_agreements.sql", "005_event_tasks.sql", "006_outcomes.sql", "007_withdrawal.sql"))
MODULE_DOC = read("docs/INFLUENCE-OPERATIONS.md")
LED, ARC = git("show", f"HEAD:{LEDGER}").replace("\r\n", "\n"), git("show", f"HEAD:{ARCHIVE}").replace("\r\n", "\n")

# --- names ---------------------------------------------------------------------------------------------------------------------------------------------
names, missing = [], []
for doc, numbers in CHANGED.items():
    for number in numbers:
        line = docs[doc].split("\n")[number - 1]
        for span in re.findall(r"`([^`]+)`", line):
            names.append((doc, number, span))
        for target in re.findall(r"\]\(([^)#]+)\)", line):
            if not target.startswith("http"):
                names.append((doc, number, "link:" + target))
for doc, number, span in names:
    if span == "#/influence":
        ok, kind = '"#/influence"' in read("tests/browser_influence.py"), "route of the page in the journey test"
    elif span == "main":
        ok, kind = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", "main"], capture_output=True).returncode == 0, "branch of the repository"
    elif span.startswith("link:"):
        target = span[5:]
        ok, kind = (repo / "docs" / target).exists(), "link target from docs/"
    elif "/" in span or span.endswith((".py", ".md", ".sql", ".json")):
        ok, kind = (repo / span).exists() or (repo / "docs" / span).exists(), "file of the repository"
    elif re.fullmatch(r"(?:AD|XD|MKT)-\d+[a-z]?", span):
        ok, kind = (f"| {span} |" in LED or f"| {span} |" in ARC or f"| {span} " in LED), "item or module code of the ledger or the archive"
    else:
        ok, kind = (f"'{span}'" in CODE or f'"{span}"' in CODE or span in SQL or span in CODE), "word of the influence code or its migrations"
    if not ok:
        missing.append((doc, number, span, kind))
    say(f"ok   | {Path(doc).name} L{number}: `{span[:60]}` | {kind}")
for doc, number, span, kind in missing:
    say(f"MISSING | {doc} L{number}: `{span}` | {kind}")
say(f"NAMES: RESULT: names {len(names) - len(missing)} of {len(names)} names found")
assert names, "no names collected"

# --- statements ----------------------------------------------------------------------------------------------------------------------------------------
results = []


def check(text, ok, detail=""):
    results.append(bool(ok))
    say(("ok   " if ok else "FAIL ") + "| " + text + (f" | {detail}" if detail and not ok else ""))


ROUTE = r"@router\.(?:get|post|put|delete)\("
TEST = r"^def (test_\w+)"
check("7 routes of the brief and 30 of the execution phase", (len(re.findall(ROUTE, read("app/influence.py"))), len(re.findall(ROUTE, read("app/influence_execution.py")))) == (7, 30))
check("14 tables with ROW LEVEL SECURITY, 35 policies, 23 triggers in the seven migrations", (len(re.findall(r"ENABLE ROW LEVEL SECURITY", SQL)), len(re.findall(r"CREATE POLICY (\w+)", SQL)), len(re.findall(r"CREATE TRIGGER (\w+)", SQL))) == (14, 35, 23))
JOURNEY = read("tests/browser_influence_execution.py")
T_J = len(re.findall(TEST, JOURNEY, re.M))
check("24 API test functions of the execution phase and 5 journeys", len(re.findall(TEST, read("tests/test_influence_execution.py"), re.M)) == 24 and T_J == 5)


def passed(name):
    hits = re.findall(r"(\d+) passed in [\d.]+s", (L / name).read_bytes().decode("utf-8", errors="replace"))
    assert hits, name
    return int(hits[-1])


LAB = [passed(n) for n in ("AD-60b-lab-4.log", "AD-60c-lab-final.log", "AD-60d-lab-final.log", "AD-60e-lab-final.log", "AD-60f-lab-final.log", "AD-60p-lab-2.log")]
check("lab counts per part 18, 26, 34, 42, 50, 54 are the last lines of the lab logs", LAB == [18, 26, 34, 42, 50, 54], LAB)


def muts(name):
    rows = []
    for line in (L / name).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n").split("\n"):
        m = re.match(r"mutation \d+ \(def (\w+)\(.*\| (KILLED|SURVIVED OR NOT REVERTED)$", line)
        if m:
            rows.append((m.group(1), m.group(2) == "KILLED"))
    return rows


killed = lambda rows: sum(1 for _, k in rows if k)
prospect, draft_first, run95, task, outcome, withdraw = (muts(n) for n in ("AD-60b-mutate.log", "AD-60c-mutate.log", "AD-60d-mutate.log", "AD-60e-mutations.log", "AD-60f-mutations.log", "AD-60p-mutations.log"))
AGREEMENT = {"add_agreement", "approve_agreement", "record_contract", "revise_agreement"}
agreement = [x for x in run95 if x[0] in AGREEMENT]
draft_again = [x for x in run95 if x[0] not in AGREEMENT]
task_again = re.search(r"mutation (\d+) against the overdue test: .* \| (KILLED|SURVIVED OR NOT REVERTED)$", (L / "AD-60e-mutations-b.log").read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n"), re.M)
table = (killed(prospect), len(prospect), killed(draft_first) + len(draft_again), len(draft_first), killed(agreement), len(agreement), killed(task) + 1, len(task), killed(outcome), len(outcome), killed(withdraw), len(withdraw))
check("last mutation run of each part kills all: prospect 5/5, draft 6/6 (first run 4/6), agreement 4/4, task 5/5 (mutant 5 in the second run), outcome 4/4, withdrawal 8/8",
      table == (5, 5, 6, 6, 4, 4, 5, 5, 4, 4, 8, 8) and killed(draft_first) == 4 and [f for f, k in draft_first if not k] == ["revise_draft", "check_draft"] and len(draft_again) == 2 and all(k for _, k in draft_again)
      and task_again and task_again.group(1) == "5" and task_again.group(2) == "KILLED" and [i for i, (_, k) in enumerate(task, 1) if not k] == [5], table)
SEGMENTS = re.split(r"(?m)^def test_\w+", JOURNEY)[1:]
LABELS = dict(line.split("=", 1) for line in (E / "labels-110.txt").read_text(encoding="utf-8").strip().split("\n"))
check("journeys: one loop over three sizes and two colour schemes in the shared helper, every journey calls its audit, 5 passed in the last run of 2026-12-15",
      JOURNEY.count("for width, height in ((1440, 900), (820, 1000), (390, 844)):") == 1 and JOURNEY.count('for mode in ("light", "dark"):') == 1 and len(SEGMENTS) == 5
      and all(re.search(r"(?m)^ +audit\(\w+, ", s) for s in SEGMENTS) and passed("AD-60q-journeys-all-1.log") == 5 and LABELS["DAY"] == "2026-12-15")
MK = {doc: "\n".join(docs[doc].split("\n")[n - 1] for n in CHANGED[doc]) for doc in CHANGED}  # the MKT-14 lines only: other modules use the same phrases
check("the sentences that listed the five parts as not done are gone from the MKT-14 lines of both documents",
      "Phần chưa làm, cần hạng mục riêng: nghiên cứu và chọn KOL" not in MK[IMPL] and "mới có phần trong sandbox" not in MK[IMPL]
      and "đo lường và nối lượt bàn giao của brief vào đường bàn giao thật còn mở ở hạng mục riêng" not in MK[PR9])
NEW = {IMPL: ["pha thực thi của brief đang làm ở mục `AD-60` (đã có mã của năm phần và lối rút lại, chưa đóng)", "vòng tự động nội bộ ngày 15/12/2026; mô tả đầy đủ ở [tài liệu module](INFLUENCE-OPERATIONS.md)",
              "30 thao tác API của pha thực thi bên cạnh 7 thao tác của brief", "cả dòng influence có 14 bảng bật RLS, 35 chính sách dòng, 23 trigger", "pha thực thi có 24 hàm phép thử API và 5 hành trình Chromium",
              "18, 26, 34, 42, 50 rồi 54", "ứng viên 5/5, bản thảo 6/6 sau 4/6 ở lần đầu, thỏa thuận 4/4, việc của sự kiện 5/5, kết quả đo 4/4, lối rút lại 8/8",
              "chưa chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng, nên pha thực thi chưa ghi «đóng ở mức L3»", "đang đóng ở mức L3 (mục `AD-60`)"],
      PR9: ["pha thực thi (mục `AD-60`, đang làm)", "[tài liệu module](INFLUENCE-OPERATIONS.md)", "đang làm, chưa đóng ở mức L3:", "(lần cuối 54/54), bộ PostgreSQL đầy đủ chưa chạy lại cho lần đóng"]}
for doc, needles in NEW.items():
    check(f"{Path(doc).name}: the {len(needles)} new statements are each there once", all(docs[doc].count(s) == 1 for s in needles), [s[:40] for s in needles if docs[doc].count(s) != 1])
check("MKT-14 on lines 9 and 100 of IMPLEMENTATION_STATUS.md and on line 59 of PR9-TRACEABILITY.md, as before",
      [i for i, line in enumerate(docs[IMPL].split("\n"), 1) if "MKT-14" in line] == [9, 100] and [i for i, line in enumerate(docs[PR9].split("\n"), 1) if "MKT-14" in line] == [59])
row_i = [c.strip() for c in docs[IMPL].split("\n")[99].strip().strip("|").split("|")]
row_p = [c.strip() for c in docs[PR9].split("\n")[58].strip().strip("|").split("|")]
old_i = [c.strip() for c in git("show", f"{PREV}:{IMPL}").replace("\r\n", "\n").split("\n")[99].strip().strip("|").split("|")]
old_p = [c.strip() for c in git("show", f"{PREV}:{PR9}").replace("\r\n", "\n").split("\n")[58].strip().strip("|").split("|")]
check("table rows keep their shape: 3 cells and 6 cells, no empty cell, the ID, the catalog status and the last cell unchanged",
      len(row_i) == 3 and len(row_p) == 6 and all(row_i) and all(row_p) and row_i[0] == old_i[0] == "MKT-14" and row_p[0] == old_p[0] == "MKT-14" and row_p[1:3] == old_p[1:3] == ["PR & Influence", "in_progress"] and row_p[5] == old_p[5] == "mở",
      (len(row_i), len(row_p), row_p[1:3], row_p[5]))
check("AD-60 is IN_PROGRESS in the ledger (no closing run has happened)", LED.count("\n| AD-60 | ") == 1 and [line for line in LED.split("\n") if line.startswith("| AD-60 |")][0].rstrip().endswith("| IN_PROGRESS |"))
for doc in CHANGED:
    before = git("show", f"{PREV}:{doc}").replace("\r\n", "\n").split("\n")
    after = docs[doc].split("\n")
    diff = [i for i, (a, b) in enumerate(zip(before, after), 1) if a != b]
    check(f"{Path(doc).name}: same number of lines as at {PREV} ({len(before)}), only lines {CHANGED[doc]} differ", len(before) == len(after) and diff == CHANGED[doc], (len(before), len(after), diff))
names_now = sorted(git("diff", "--name-only", PREV).split())
check(f"only the two status documents differ from {PREV}", names_now == sorted(CHANGED), names_now)
TESTS = [str(p.relative_to(repo)).replace("\\", "/") for p in (repo / "tests").rglob("*.py") if "IMPLEMENTATION_STATUS" in p.read_text(encoding="utf-8", errors="replace") or "PR9-TRACEABILITY" in p.read_text(encoding="utf-8", errors="replace")]
SCRIPT = read("scripts/work_order_context.py")
check("no test reads the content of the two documents (the work-order tool only names IMPLEMENTATION_STATUS.md as a source; its test does not copy it)",
      not TESTS and SCRIPT.count("IMPLEMENTATION_STATUS") == 1 and 'table(paths["status"]' not in SCRIPT and "IMPLEMENTATION_STATUS" not in read("tests/test_work_order_context.py"), TESTS)
check("the module document says the same: AD-60 not closed, the closing run reruns every journey and the full PostgreSQL suite",
      "`AD-60` chưa đóng" in MODULE_DOC and "lượt đóng sẽ chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ" in MODULE_DOC and "Pha thực thi (30 route," in MODULE_DOC)
failed = results.count(False)
say(f"RESULT: names {len(names) - len(missing)} of {len(names)} names found; statement checks {len(results) - failed} ok, {failed} failed" + ("; MISSING NAMES" if missing else ""))
OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
sys.exit(0 if not failed and not missing else 1)
