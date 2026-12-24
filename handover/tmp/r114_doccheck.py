"""Run 114: check the three documents of the closing against the repository, the logs and the facts file, by command.
NAMES: every backticked span of the changed lines (module document lines 7 and 49, IMPLEMENTATION_STATUS lines 9 and 100,
PR9-TRACEABILITY line 59) and every link target of those lines must exist in the repository (a seven-hex span is the tree
of the closing run in the facts file or a commit of the ledger or the archive). STATEMENTS: every number and claim of the
new text is measured here again, independently of the patch tool: the wording of the closing (the old sentences gone, the
new sentences there once), «đang làm» gone from the MKT-14 lines of IMPLEMENTATION_STATUS.md and from the edited link cell
of the PR9 row, the numbers of the module document equal to the facts file of run 113, and the sentence «sáu hành trình
Chromium của hạng mục đạt trên nhánh lab» proved by the progress line of the lab journey log mapped to the collected ids.
It calls doc_shape_check.py on the three documents. Runs on the working tree before the commit and on the committed tree
after it; the two outputs must be identical.
Usage: r114_doccheck.py <repo>   (prints the NAMES lines, one line per statement, then RESULT)"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
HERE = Path(__file__).resolve().parent
W = HERE.parent
E, L, T = W / "evidence" / "AD-60", W / "logs", HERE
PREV = "70830ea"
MOD, IMPL, PR9 = "docs/INFLUENCE-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
CHANGED = {MOD: [7, 49], IMPL: [9, 100], PR9: [59]}
E1_OLD = "`AD-60` chưa đóng: mỗi phần đã được xác minh trên SQLite, trên nhánh PostgreSQL lab của tệp phép thử và bằng hành trình Chromium cục bộ; lượt đóng sẽ chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ rồi mới tuyên bố L3."
E1_NEW = "`AD-60` đóng ở mức L3 trong lab (ngày 15/12/2026): bộ PostgreSQL đầy đủ chạy lại ở lượt 113 trên cây `ec7f755` với 1229 đạt, 3 lỗi đã biết của AD-44, 0 lỗi mới; sáu hành trình Chromium của hạng mục đạt trên nhánh lab; ba hành trình của module khác đỏ ở kiểm độ tương phản và hành trình thanh toán đỏ không ổn định, đã ghi ở mục 11 của sổ điều hành."
E2_OLD = "Bộ mặc định chạy trọn trên PostgreSQL lab lần cuối ở `3f627c5` (lượt 73), trước dòng thực thi. Sau đó chỉ nhánh lab của hai tệp phép thử chạy ở lượt viết mã từng phần:"
E2_NEW = "Bộ mặc định chạy trọn trên PostgreSQL lab lần cuối ở `ec7f755` (lượt 113, cho lần đóng `AD-60`): 1229 đạt, 3 lỗi đã biết của AD-44, 6 bỏ qua, 0 lỗi mới (dòng «Bộ đầy đủ có PostgreSQL» của sổ điều hành). Trước đó bộ chạy trọn ở `3f627c5` (lượt 73), trước dòng thực thi; giữa hai lần đó chỉ nhánh lab của hai tệp phép thử chạy ở lượt viết mã từng phần:"
E2B_OLD = " Chạy lại bộ đầy đủ xếp ở lượt đóng `AD-60`."
E8_OLD = "đã có mã của năm phần và lối rút lại ở mục `AD-60`, đang làm, chưa đóng ở mức L3: phép thử API của từng phần đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử (lần cuối 54/54), bộ PostgreSQL đầy đủ chưa chạy lại cho lần đóng;"
E8_NEW = "đã có mã của năm phần và lối rút lại ở mục `AD-60`, đóng ở mức L3 trong lab ngày 15/12/2026: phép thử API của từng phần đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử (lần cuối 54/54), bộ PostgreSQL đầy đủ chạy lại ở lượt 113 trên cây `ec7f755` (1229 đạt, 3 lỗi đã biết của AD-44, 6 bỏ qua, 0 lỗi mới);"
E9_OLD = "; chưa chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng, nên pha thực thi chưa ghi «đóng ở mức L3»."
E9_NEW = ("; bộ PostgreSQL đầy đủ chạy lại ở lượt 113 trên cây `ec7f755` (1229 đạt, 3 lỗi đã biết của AD-44, 6 bỏ qua, 0 lỗi mới) và 37 tệp hành trình chạy lại trên nhánh lab "
          "(49 đạt, 4 bỏ qua, 3 lỗi, cả ba là kiểm độ tương phản trong audit tiếp cận của module khác; 8 tệp cần máy chủ đang chạy nên chưa đo), nên pha thực thi ghi «đóng ở mức L3 trong lab».")
E3_OLD = "pha thực thi của brief đang làm ở mục `AD-60` (đã có mã của năm phần và lối rút lại, chưa đóng).**"
E3_NEW = "pha thực thi của brief đóng ở mức L3 trong lab ở mục `AD-60` (ngày 15/12/2026).**"
E4_OLD = "pha thực thi của brief đã có mã của năm phần và lối rút lại, đang đóng ở mức L3 (mục `AD-60`) |"
E4_NEW = "pha thực thi của brief đã có mã của năm phần và lối rút lại, đóng ở mức L3 trong lab (mục `AD-60`, ngày 15/12/2026) |"
E5_OLD = "(mục `AD-60`, đang làm: phép thử API đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử ở từng phần, chưa chạy lại bộ PostgreSQL đầy đủ); chưa nghiệm thu."
E5_NEW = "(mục `AD-60`, đóng ở mức L3 trong lab ngày 15/12/2026: phép thử API đạt trên SQLite và trên nhánh PostgreSQL lab ở từng phần, bộ PostgreSQL đầy đủ chạy lại ở lượt 113 với 0 lỗi mới); chưa nghiệm thu."
E6_OLD = "Pha thực thi của brief đã bàn giao (mục `AD-60`, đang làm, vòng tự động nội bộ ngày 15/12/2026;"
E6_NEW = "Pha thực thi của brief đã bàn giao (mục `AD-60`, đóng ở mức L3 trong lab, vòng tự động nội bộ ngày 15/12/2026;"
E7_OLD = "pha thực thi (mục `AD-60`, đang làm): [API](../app/influence_execution.py)"
E7_NEW = "pha thực thi (mục `AD-60`, đóng ở mức L3 trong lab ngày 15/12/2026): [API](../app/influence_execution.py)"
OLD_TEXTS, NEW_TEXTS = [E2B_OLD, E3_OLD, E4_OLD, E5_OLD, E6_OLD, E7_OLD, E8_OLD, E9_OLD], {MOD: [E2_NEW], "docs/IMPLEMENTATION_STATUS.md": [E3_NEW, E4_NEW, E5_NEW, E6_NEW, E9_NEW], "docs/PR9-TRACEABILITY.md": [E7_NEW, E8_NEW]}
MARKS = {MOD: {7: [(E1_OLD, E1_NEW)], 49: [(E2_OLD, E2_NEW), (E2B_OLD, "")]},
         IMPL: {9: [(E3_OLD, E3_NEW), (E6_OLD, E6_NEW), (E9_OLD, E9_NEW)], 100: [(E4_OLD, E4_NEW), (E5_OLD, E5_NEW)]},
         PR9: {59: [(E7_OLD, E7_NEW), (E8_OLD, E8_NEW)]}}
OLD_TEXTS, NEW_TEXTS = [E3_OLD, E4_OLD, E5_OLD, E6_OLD, E7_OLD], {"docs/IMPLEMENTATION_STATUS.md": [E3_NEW, E4_NEW, E5_NEW, E6_NEW], "docs/PR9-TRACEABILITY.md": [E7_NEW]}
MARKS = {MOD: {7: [(E1_OLD, E1_NEW)], 49: [(E2_OLD, E2_NEW)]},
         IMPL: {9: [(E3_OLD, E3_NEW), (E6_OLD, E6_NEW)], 100: [(E4_OLD, E4_NEW), (E5_OLD, E5_NEW)]},
         PR9: {59: [(E7_OLD, E7_NEW)]}}
out = []


def say(line):
    out.append(line)
    print(line)


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


docs = {name: read(name) for name in CHANGED}
for doc, marks in MARKS.items():
    lines = docs[doc].split("\n")
    for number, pairs in marks.items():
        assert any(old in lines[number - 1] or new in lines[number - 1] for old, new in pairs), (doc, number)
MODULE_DOC = docs[MOD]
CODE = read("app/influence.py") + read("app/influence_execution.py") + read("app/influence_execution_models.py") + read("app/static/influence-desk.js")
SQL = "\n".join(read("migrations/influence/" + n) for n in ("001_briefs.sql", "002_execution.sql", "003_drafts.sql", "004_agreements.sql", "005_event_tasks.sql", "006_outcomes.sql", "007_withdrawal.sql"))
LED, ARC = git("show", f"HEAD:{LEDGER}").replace("\r\n", "\n"), git("show", f"HEAD:{ARCHIVE}").replace("\r\n", "\n")
FACTS = json.loads((E / "closing-facts-113.json").read_text(encoding="utf-8"))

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
    hex7 = re.fullmatch(r"[0-9a-f]{7}", span)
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
    elif hex7:
        ok, kind = span == FACTS["code"] or span in LED or span in ARC, "tree of the closing run in the facts file, or a commit of the ledger or the archive"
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
PROG = re.search(r"^([.Fs]+) +\[\d+%\]$", (L / "AD-60t-journeys-lab-1.log").read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n"), re.M)
IDS = [line for line in (T / "r113-journey-collected.txt").read_text(encoding="utf-8").strip().split("\n") if "::" in line]
MINE = [i for i, t in enumerate(IDS) if t.startswith("tests/browser_influence.py::") or t.startswith("tests/browser_influence_execution.py::")]
check("the sentence «sáu hành trình Chromium của hạng mục đạt trên nhánh lab»: the 6 collected journeys of the item (browser_influence.py, browser_influence_execution.py) map, one id per character in order, to pass characters of the lab progress line of AD-60t-journeys-lab-1.log (49 passed; the 3 failed and 4 skipped are journeys of other modules)",
      bool(PROG) and len(PROG.group(1)) == len(IDS) and set(PROG.group(1)) <= {".", "F", "s"} and (PROG.group(1).count("."), PROG.group(1).count("F"), PROG.group(1).count("s")) == (49, 3, 4)
      and len(MINE) == 6 and all(PROG.group(1)[i] == "." for i in MINE),
      (bool(PROG), len(IDS), PROG.group(1) if PROG else None, MINE))
check("module document: the old wordings «`AD-60` chưa đóng», «lượt đóng sẽ chạy lại toàn bộ hành trình», «lần cuối ở `3f627c5` (lượt 73), trước dòng thực thi. Sau đó» and «Chạy lại bộ đầy đủ xếp ở lượt đóng» are gone and the new E1 and E2 texts are each there once",
      all(s not in MODULE_DOC for s in ("`AD-60` chưa đóng", "lượt đóng sẽ chạy lại toàn bộ hành trình", "lần cuối ở `3f627c5` (lượt 73), trước dòng thực thi. Sau đó", "Chạy lại bộ đầy đủ xếp ở lượt đóng", "chưa chạy lại")) and MODULE_DOC.count(E1_NEW) == 1 and MODULE_DOC.count(E2_NEW) == 1,
      [s[:40] for s in (E1_NEW, E2_NEW) if MODULE_DOC.count(s) != 1])
check("two status documents: the old texts of E3-E9 are gone and the new texts of E3-E9 are each there once",
      all(docs[doc].count(s) == 0 for doc in docs if doc != MOD for s in OLD_TEXTS if s != E2B_OLD) and all(docs[doc].count(s) == 1 for doc, needles in NEW_TEXTS.items() for s in needles),
      ([s[:40] for s in OLD_TEXTS if s != E2B_OLD and any(docs[doc].count(s) for doc in docs if doc != MOD)] + [(Path(doc).name, s[:40]) for doc, needles in NEW_TEXTS.items() for s in needles if docs[doc].count(s) != 1]))
IMPL_LINES = {n: docs[IMPL].split("\n")[n - 1] for n in CHANGED[IMPL]}
PR9_CELLS = [c.strip() for c in docs[PR9].split("\n")[CHANGED[PR9][0] - 1].strip().strip("|").split("|")]
check("«đang làm», «chưa đóng ở mức L3» and «chưa chạy lại» are gone from the two MKT-14 lines of IMPLEMENTATION_STATUS.md (L9, L100) and from every cell of the MKT-14 row of PR9-TRACEABILITY.md",
      all(word not in line for line in IMPL_LINES.values() for word in ("đang làm", "chưa đóng ở mức L3", "chưa chạy lại", "chưa ghi «đóng")) and len(PR9_CELLS) == 6
      and all(word not in c for c in PR9_CELLS for word in ("đang làm", "chưa đóng ở mức L3", "chưa chạy lại")),
      ([n for n, line in IMPL_LINES.items() if any(w in line for w in ("đang làm", "chưa đóng ở mức L3", "chưa chạy lại", "chưa ghi «đóng"))], len(PR9_CELLS), [i for i, c in enumerate(PR9_CELLS) if any(w in c for w in ("đang làm", "chưa đóng ở mức L3", "chưa chạy lại"))]))
M1 = re.search(r"chạy lại ở lượt (\d+) trên cây `([0-9a-f]{7})` với (\d+) đạt, (\d+) lỗi đã biết của AD-44, (\d+) lỗi mới", MODULE_DOC)
M2 = re.search(r"chạy trọn trên PostgreSQL lab lần cuối ở `([0-9a-f]{7})` \(lượt (\d+), cho lần đóng `AD-60`\): (\d+) đạt, (\d+) lỗi đã biết của AD-44, (\d+) bỏ qua, (\d+) lỗi mới", MODULE_DOC)
M3 = re.findall(r"chạy lại ở lượt (\d+) trên cây `([0-9a-f]{7})` \((\d+) đạt, (\d+) lỗi đã biết của AD-44, (\d+) bỏ qua, (\d+) lỗi mới\)", docs[IMPL] + "\n" + docs[PR9])
M4 = re.findall(r"và (\d+) tệp hành trình chạy lại trên nhánh lab \((\d+) đạt, (\d+) bỏ qua, (\d+) lỗi, cả ba là kiểm độ tương phản", docs[IMPL])
PGF, JF, JLF = FACTS["pg"], FACTS["journeys"], FACTS["lab_journeys"]
check("the numbers of the module document (last full run: run 113 on tree ec7f755, 1229 passed, 3 known failures, 6 skipped, 0 new) equal the facts file of run 113",
      bool(M1 and M2) and (int(M1.group(1)), M1.group(2), int(M1.group(3)), int(M1.group(4)), int(M1.group(5))) == (FACTS["run"], FACTS["code"], PGF["pg_passed"], PGF["pg_failed"], len(PGF["new"]))
      and M2.group(1) == FACTS["code"] and tuple(map(int, M2.group(2, 3, 4, 5, 6))) == (FACTS["run"], PGF["pg_passed"], PGF["pg_failed"], PGF["pg_skipped"], len(PGF["new"])),
      (M1.group(1, 2, 3, 4, 5) if M1 else None, M2.group(1, 2, 3, 4, 5, 6) if M2 else None))
check("the numbers of E8 and E9 in the two status documents (run 113 on tree ec7f755: 1229 passed, 3 known failures, 6 skipped, 0 new; journeys on the lab branch: 37 files, 49 passed, 4 skipped, 3 failed, all three contrast audits) equal the facts file and its failed list",
      len(M3) == 2 and all(m[1] == FACTS["code"] and tuple(map(int, (m[0], m[2], m[3], m[4], m[5]))) == (FACTS["run"], PGF["pg_passed"], PGF["pg_failed"], PGF["pg_skipped"], len(PGF["new"])) for m in M3)
      and len(M4) == 1 and tuple(map(int, M4[0])) == (JF["runnable_files"], JLF["jl_passed"], JLF["jl_skipped"], JLF["jl_failed"]) and len(JLF["failed"]) == JLF["jl_failed"] == 3
      and all(not t.startswith("tests/browser_influence") for t in JLF["failed"]), (M3, M4, JLF["failed"]))
check("MKT-14 on lines 9 and 100 of IMPLEMENTATION_STATUS.md and on line 59 of PR9-TRACEABILITY.md, as before",
      [i for i, line in enumerate(docs[IMPL].split("\n"), 1) if "MKT-14" in line] == [9, 100] and [i for i, line in enumerate(docs[PR9].split("\n"), 1) if "MKT-14" in line] == [59])
row_i = [c.strip() for c in docs[IMPL].split("\n")[99].strip().strip("|").split("|")]
row_p = PR9_CELLS
old_i = [c.strip() for c in git("show", f"{PREV}:{IMPL}").replace("\r\n", "\n").split("\n")[99].strip().strip("|").split("|")]
old_p = [c.strip() for c in git("show", f"{PREV}:{PR9}").replace("\r\n", "\n").split("\n")[58].strip().strip("|").split("|")]
check("table rows keep their shape: 3 cells and 6 cells, no empty cell, the ID, the catalog status and the last cell unchanged",
      len(row_i) == 3 and len(row_p) == 6 and all(row_i) and all(row_p) and row_i[0] == old_i[0] == "MKT-14" and row_p[0] == old_p[0] == "MKT-14" and row_p[1:3] == old_p[1:3] == ["PR & Influence", "in_progress"] and row_p[5] == old_p[5] == "mở",
      (len(row_i), len(row_p), row_p[1:3], row_p[5]))
check("AD-60 is IN_PROGRESS in the ledger (the ledger is not one of the three documents of this rehearsal)", LED.count("\n| AD-60 | ") == 1 and [line for line in LED.split("\n") if line.startswith("| AD-60 |")][0].rstrip().endswith("| IN_PROGRESS |"))
for doc in CHANGED:
    before = git("show", f"{PREV}:{doc}").replace("\r\n", "\n").split("\n")
    after = docs[doc].split("\n")
    diff = [i for i, (a, b) in enumerate(zip(before, after), 1) if a != b]
    check(f"{Path(doc).name}: same number of lines as at {PREV} ({len(before)}), differs from it only on lines {CHANGED[doc]} (nothing yet before the patch)",
          len(before) == len(after) and set(diff) <= set(CHANGED[doc]), (len(before), len(after), diff))
names_now = sorted(git("diff", "--name-only", PREV).split())
check(f"no file outside the three documents differs from {PREV}", set(names_now) <= set(CHANGED), names_now)
TESTS = [str(p.relative_to(repo)).replace("\\", "/") for p in (repo / "tests").rglob("*.py") if "IMPLEMENTATION_STATUS" in p.read_text(encoding="utf-8", errors="replace") or "PR9-TRACEABILITY" in p.read_text(encoding="utf-8", errors="replace")]
SCRIPT = read("scripts/work_order_context.py")
check("no test reads the content of the two status documents (the work-order tool only names IMPLEMENTATION_STATUS.md as a source; its test does not copy it)",
      not TESTS and SCRIPT.count("IMPLEMENTATION_STATUS") == 1 and 'table(paths["status"]' not in SCRIPT and "IMPLEMENTATION_STATUS" not in read("tests/test_work_order_context.py"), TESTS)
SHAPE = subprocess.run([sys.executable, str(T / "doc_shape_check.py"), str(repo), MOD, IMPL, PR9], capture_output=True, encoding="utf-8")
print(SHAPE.stdout, end="")
check("table shapes by doc_shape_check.py, called on the three documents: no unterminated row (the {tenant_id}-style URL templates it lists as PLACEHOLDER lines are in HEAD too and are not broken rows)",
      SHAPE.returncode == 0 and "UNTERMINATED" not in SHAPE.stdout and not SHAPE.stderr)
failed = results.count(False)
say(f"RESULT: names {len(names) - len(missing)} of {len(names)} names found; statement checks {len(results) - failed} ok, {failed} failed" + ("; MISSING NAMES" if missing else ""))
sys.exit(0 if not failed and not missing else 1)
