"""Run 112: update the MKT-14 line in the two status documents at the true level. Three places, six replacements:
the opening paragraph of MKT-14 in docs/IMPLEMENTATION_STATUS.md (its head, its «what is left» sentence, its link list), the
`| MKT-14 |` row of that file, and the `| MKT-14 | PR & Influence |` row of docs/PR9-TRACEABILITY.md (its link cell and its text cell).
Every replacement must hit exactly once. Every number in the new text is read by command from the repository and from the logs of
the runs that measured it; the line endings of each file are kept. The statement stays at the truth: the execution phase has the
code of five parts and the withdrawal path, each part verified on its own, and is NOT closed at L3 (the closing run has not rerun
all the journeys and the full PostgreSQL suite); nothing is accepted.
Usage: r112_patch_status.py <repo> <W> [--write]"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
WRITE = "--write" in sys.argv[3:]
E, L = W / "evidence" / "AD-60", W / "logs"


def read(path):
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


# --- facts by command -------------------------------------------------------------------------------------------------------------------------------
MIGRATIONS = ("001_briefs.sql", "002_execution.sql", "003_drafts.sql", "004_agreements.sql", "005_event_tasks.sql", "006_outcomes.sql", "007_withdrawal.sql")
SQL = "\n".join(read(repo / "migrations" / "influence" / n) for n in MIGRATIONS)
RLS = len(re.findall(r"ENABLE ROW LEVEL SECURITY", SQL))
POL = len(re.findall(r"CREATE POLICY (\w+)", SQL))
TRG = len(re.findall(r"CREATE TRIGGER (\w+)", SQL))
ROUTE = r"@router\.(?:get|post|put|delete)\("
R_BRIEF = len(re.findall(ROUTE, read(repo / "app" / "influence.py")))
R_EXEC = len(re.findall(ROUTE, read(repo / "app" / "influence_execution.py")))
TEST = r"^def (test_\w+)"
T_API = len(re.findall(TEST, read(repo / "tests" / "test_influence_execution.py"), re.M))
JOURNEY = read(repo / "tests" / "browser_influence_execution.py")
T_J = len(re.findall(TEST, JOURNEY, re.M))
assert "== [1, 2, 3, 4, 5, 6, 7]" in read(repo / "migrations" / "influence_contract.py")
assert (R_BRIEF, R_EXEC, RLS, POL, TRG, T_API, T_J) == (7, 30, 14, 35, 23, 24, 5), (R_BRIEF, R_EXEC, RLS, POL, TRG, T_API, T_J)


def passed(name):
    hits = re.findall(r"(\d+) passed in [\d.]+s", read(L / name))
    assert hits, name
    return int(hits[-1])


LAB = [passed(n) for n in ("AD-60b-lab-4.log", "AD-60c-lab-final.log", "AD-60d-lab-final.log", "AD-60e-lab-final.log", "AD-60f-lab-final.log", "AD-60p-lab-2.log")]
assert LAB == [18, 26, 34, 42, 50, 54], LAB


def muts(name):
    """(function, killed) of every mutation line of a log."""
    out = []
    for line in read(L / name).split("\n"):
        m = re.match(r"mutation \d+ \(def (\w+)\(.*\| (KILLED|SURVIVED OR NOT REVERTED)$", line)
        if m:
            out.append((m.group(1), m.group(2) == "KILLED"))
    result = re.search(r"RESULT: (\d+) of (\d+)", read(L / name))
    assert result and (int(result.group(2)), int(result.group(1))) == (len(out), sum(1 for _, k in out if k)), (name, result.group(1, 2) if result else None, len(out))
    return out


OWN = {"prospect": {"add_prospect", "decide", "edit_prospect", "record_outcome", "set_status"}, "draft": {"add_draft", "check_draft", "mark_draft", "revise_draft"},
       "agreement": {"add_agreement", "approve_agreement", "record_contract", "revise_agreement"}, "task": {"add_task", "assignee_of", "finish_task", "reassign_task"},
       "outcome": {"add_outcome", "reconcile_outcome", "totals"}, "withdraw": {"outcome_view", "withdraw_outcome"}}  # the withdrawal log also mutates reconcile_outcome and totals again
LOGS = {"AD-60b-mutate.log": {"prospect"}, "AD-60c-mutate.log": {"draft"}, "AD-60d-mutate.log": {"draft", "agreement"}, "AD-60e-mutations.log": {"task"},
        "AD-60f-mutations.log": {"outcome"}, "AD-60p-mutations.log": set(OWN) | {"withdraw"}}
M = {name: muts(name) for name in LOGS}
for name, parts in LOGS.items():
    for func, _ in M[name]:
        assert any(func in OWN[p] for p in parts), (name, func)  # the part every mutated function belongs to, by its name
prospect = M["AD-60b-mutate.log"]
draft_first, draft_again = M["AD-60c-mutate.log"], [x for x in M["AD-60d-mutate.log"] if x[0] in OWN["draft"]]
agreement = [x for x in M["AD-60d-mutate.log"] if x[0] in OWN["agreement"]]
task, task_again = M["AD-60e-mutations.log"], read(L / "AD-60e-mutations-b.log")
outcome = M["AD-60f-mutations.log"]
withdraw = M["AD-60p-mutations.log"]
survivors = [i for i, (_, k) in enumerate(task, 1) if not k]
again = re.search(r"mutation (\d+) against the overdue test: .* \| (KILLED|SURVIVED OR NOT REVERTED)$", task_again, re.M)
assert survivors == [5] and again and int(again.group(1)) == survivors[0] and again.group(2) == "KILLED", (survivors, again)
assert {x[0] for x in draft_first} == OWN["draft"] and len(draft_first) == 6 and {x[0] for x in draft_again} == {"check_draft", "revise_draft"} and all(x[1] for x in draft_again)
DRAFT_SURVIVORS = [f for f, k in draft_first if not k]  # the two rival-writes mutants of the first run: one of revise_draft, one of check_draft
assert DRAFT_SURVIVORS == ["revise_draft", "check_draft"] and sum(1 for _, k in draft_first if k) == 4, DRAFT_SURVIVORS
KILLED = {"prospect": (sum(k for _, k in prospect), len(prospect)), "draft": (sum(k for _, k in draft_first) + len(draft_again), len(draft_first)),
          "agreement": (sum(k for _, k in agreement), len(agreement)), "task": (sum(k for _, k in task) + 1, len(task)),
          "outcome": (sum(k for _, k in outcome), len(outcome)), "withdraw": (sum(k for _, k in withdraw), len(withdraw))}
FIRST_DRAFT = (sum(k for _, k in draft_first), len(draft_first))
assert (KILLED, FIRST_DRAFT) == ({"prospect": (5, 5), "draft": (6, 6), "agreement": (4, 4), "task": (5, 5), "outcome": (4, 4), "withdraw": (8, 8)}, (4, 6)), (KILLED, FIRST_DRAFT)
# the shared helper tools() of the five journeys holds one loop over the three sizes and the two colour schemes (its audit opens every history from the keyboard);
# every journey calls that audit
SIZES = re.findall(r"for width, height in \(\(1440, 900\), \(820, 1000\), \(390, 844\)\):", JOURNEY)
THEMES = re.findall(r'for mode in \("light", "dark"\):', JOURNEY)
AUDIT_CALLS = re.findall(r"(?m)^ +audit\(\w+, ", JOURNEY)  # the first argument is the page of the actor (worker, reader, second)
SEGMENTS = re.split(r"(?m)^def test_\w+", JOURNEY)[1:]
LABELS = dict(line.split("=", 1) for line in read(E / "labels-110.txt").strip().split("\n"))
assert (len(SIZES), len(THEMES), len(SEGMENTS)) == (1, 1, T_J) and all("audit(" in s for s in SEGMENTS) and "from the keyboard" in JOURNEY and LABELS["DAY"] == "2026-12-15", (len(SIZES), len(THEMES), len(SEGMENTS), [s.count("audit(") for s in SEGMENTS], LABELS)
LAST_DAY = f"{LABELS['DAY'][8:10]}/{LABELS['DAY'][5:7]}/{LABELS['DAY'][:4]}"
for needle in ("def withdraw_outcome(", "def reconcile_outcome(", '"influence.outcome_withdrawn"', "within_scope", "sent_outside"):
    assert needle in read(repo / "app" / "influence_execution.py") + SQL, needle
assert "Rút lại kết quả đo" in read(repo / "app" / "static" / "influence-desk.js")
lab = ", ".join(str(n) for n in LAB[:-1]) + f" rồi {LAB[-1]}"
PARTS = (("ứng viên", "prospect"), ("bản thảo", "draft"), ("thỏa thuận", "agreement"), ("việc của sự kiện", "task"), ("kết quả đo", "outcome"), ("lối rút lại", "withdraw"))
MUT_ITEMS = []
for label, part in PARTS:
    k, t = KILLED[part]
    MUT_ITEMS.append(f"{label} {k}/{t}" + (f" sau {FIRST_DRAFT[0]}/{FIRST_DRAFT[1]} ở lần đầu" if part == "draft" else ""))
mut = ", ".join(MUT_ITEMS)

# --- the six replacements ---------------------------------------------------------------------------------------------------------------------------
IMPL, PR9 = repo / "docs" / "IMPLEMENTATION_STATUS.md", repo / "docs" / "PR9-TRACEABILITY.md"
OLD_HEAD = "**Brief truyền thông và quyền duyệt (MKT-14) · sandbox, vòng tự động nội bộ ngày 13/12/2026; mục `AD-09` đóng ở mức L3 trong lab.**"
NEW_HEAD = ("**Brief truyền thông và quyền duyệt (MKT-14) · sandbox, vòng tự động nội bộ ngày 13/12/2026; mục `AD-09` đóng ở mức L3 trong lab; "
            "pha thực thi của brief đang làm ở mục `AD-60` (đã có mã của năm phần và lối rút lại, chưa đóng).**")
OLD_LEFT = ("Phần chưa làm, cần hạng mục riêng: nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và kiểm «giữ đúng phạm vi», "
            "hợp đồng, giá và thù lao KOL, hậu cần sự kiện, đo lường; nối lượt «bàn giao» của brief vào đường bàn giao bản giao hay đường điều phối thật.")
NEW_LEFT = (
    "Pha thực thi của brief đã bàn giao (mục `AD-60`, đang làm, vòng tự động nội bộ ngày 15/12/2026; mô tả đầy đủ ở [tài liệu module](INFLUENCE-OPERATIONS.md)): "
    "nhân viên ghi ứng viên (KOL, KOC, hãng truyền thông) vào danh sách nghiên cứu rồi danh sách chọn, người liên hệ của khách chấp thuận hoặc từ chối một ứng viên theo phiên bản và digest; "
    "nhân viên soạn bản thảo (thư liên hệ, thông cáo báo chí, mẫu phát ngôn) với một lần kiểm bằng quy tắc «giữ đúng phạm vi» đối chiếu trích dẫn và số liệu với chữ trong phát ngôn khách đã duyệt; "
    "dòng thỏa thuận với mẫu đồng ý và mức phí, hợp đồng đi `drafted`, `sent_outside`, `signed`, bước cuối chỉ sau lần duyệt của khách; "
    "việc của sự kiện có hạn và người phụ trách, quá hạn tính lúc đọc; "
    "kết quả đo kèm nguồn số liệu, đối soát một lần bằng digest của tệp biên lai, khai sai thì rút lại đúng một lần kèm lý do rồi khai lại (kết quả đã đối soát không rút lại được); "
    f"tất cả trên cùng trang `#/influence`. Đã có mã: {R_EXEC} thao tác API của pha thực thi bên cạnh {R_BRIEF} thao tác của brief; cả dòng influence có {RLS} bảng bật RLS, {POL} chính sách dòng, {TRG} trigger; "
    f"pha thực thi có {T_API} hàm phép thử API và {T_J} hành trình Chromium. "
    "Bằng chứng đến nay của pha thực thi (tích hợp đã xác minh trong lab, chưa nghiệm thu nghiệp vụ): phép thử API của dòng influence đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử ở từng phần "
    f"(số phép thử đạt trên lab theo từng phần: {lab}), phép thử đột biến bị bắt ở lần chạy cuối của từng phần ({mut}), hành trình Chromium của pha thực thi đạt (các bước mở bằng bàn phím; thẻ và khối được kiểm ở 1440 px, 820 px và 390 px, sáng và tối; lần cuối ngày {LAST_DAY}); "
    "chưa chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng, nên pha thực thi chưa ghi «đóng ở mức L3». "
    "Phần chưa làm: nối lượt «bàn giao» của brief vào đường bàn giao bản giao hay đường điều phối thật; vai điều phối trong danh mục vai vẫn là đặc tả (pha thực thi chưa có năng lực AI: bản thảo do người viết)."
)
OLD_LINKS = "[Hành trình Chromium](../tests/browser_influence.py)"
NEW_LINKS = (OLD_LINKS + " · [API pha thực thi](../app/influence_execution.py) · [Phép thử API pha thực thi](../tests/test_influence_execution.py)"
             " · [Hành trình Chromium pha thực thi](../tests/browser_influence_execution.py)")
OLD_ROW = ("| MKT-14 | Đặc tả; phần trong sandbox ở mức L3 trong lab | Chưa có run đủ điều kiện cho PR/Influencer/Events; mới có phần trong sandbox "
           "(brief truyền thông với quyền hình ảnh, claim và phát ngôn KOL được người liên hệ của khách duyệt trước khi bàn giao ở mục `AD-09`), chưa nghiệm thu. [Đối chiếu từng module][mkt] |")
NEW_ROW = ("| MKT-14 | Đặc tả; phần brief truyền thông trong sandbox ở mức L3 trong lab; pha thực thi của brief đã có mã của năm phần và lối rút lại, đang đóng ở mức L3 (mục `AD-60`) | "
           "Chưa có run đủ điều kiện cho PR/Influencer/Events; đã có phần trong sandbox: brief truyền thông với quyền hình ảnh, claim và phát ngôn KOL được người liên hệ của khách duyệt trước khi bàn giao "
           "(mục `AD-09`, đóng ở mức L3 trong lab ngày 13/12/2026), và pha thực thi của brief đã bàn giao: ứng viên và danh sách chọn, bản thảo với kiểm «giữ đúng phạm vi», dòng thỏa thuận và hợp đồng, "
           "việc của sự kiện, kết quả đo và rút lại (mục `AD-60`, đang làm: phép thử API đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử ở từng phần, chưa chạy lại bộ PostgreSQL đầy đủ); "
           "chưa nghiệm thu. [Đối chiếu từng module][mkt] |")
OLD_PR_LINKS = "[hành trình Chromium](../tests/browser_influence.py); chạy cục bộ trên `main` nội bộ ngày 13/12/2026, chưa có URL CI |"
NEW_PR_LINKS = ("[hành trình Chromium](../tests/browser_influence.py); pha thực thi (mục `AD-60`, đang làm): [API](../app/influence_execution.py) · [phép thử API](../tests/test_influence_execution.py)"
                " · [hành trình Chromium](../tests/browser_influence_execution.py) · [tài liệu module](INFLUENCE-OPERATIONS.md); chạy cục bộ trên `main` nội bộ ngày 13/12/2026 và 15/12/2026, chưa có URL CI |")
OLD_PR_TEXT = ("; chưa nghiệm thu; nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và «giữ đúng phạm vi», hợp đồng, giá và thù lao KOL, hậu cần sự kiện, đo lường "
               "và nối lượt bàn giao của brief vào đường bàn giao thật còn mở ở hạng mục riêng; chờ chủ dự án:")
NEW_PR_TEXT = ("; chưa nghiệm thu; pha thực thi của brief đã bàn giao (ứng viên và danh sách chọn, bản thảo với kiểm «giữ đúng phạm vi», dòng thỏa thuận và hợp đồng, việc của sự kiện, kết quả đo và rút lại) "
               "đã có mã của năm phần và lối rút lại ở mục `AD-60`, đang làm, chưa đóng ở mức L3: phép thử API của từng phần đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử "
               f"(lần cuối {LAB[-1]}/{LAB[-1]}), bộ PostgreSQL đầy đủ chưa chạy lại cho lần đóng; nối lượt bàn giao của brief vào đường bàn giao thật còn mở ở hạng mục riêng; chờ chủ dự án:")
EDITS = {
    IMPL: (("head of the MKT-14 paragraph", OLD_HEAD, NEW_HEAD), ("what is left -> the execution phase at its true level", OLD_LEFT, NEW_LEFT), ("link list", OLD_LINKS, NEW_LINKS), ("table row", OLD_ROW, NEW_ROW)),
    PR9: (("link cell", OLD_PR_LINKS, NEW_PR_LINKS), ("text cell", OLD_PR_TEXT, NEW_PR_TEXT)),
}
for name in ("app/influence_execution.py", "tests/test_influence_execution.py", "tests/browser_influence_execution.py", "docs/INFLUENCE-OPERATIONS.md"):
    assert (repo / name).exists(), name
total = 0
for path, edits in EDITS.items():
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    doc = raw.decode("utf-8").replace("\r\n", "\n")
    for label, old, new in edits:
        count = doc.count(old)
        assert count == 1, (path.name, label, count)
        assert new not in doc, (path.name, label, "already there")
        doc = doc.replace(old, new)
        total += 1
        print(f"ok   {path.name}: {label} ({len(old)} -> {len(new)} chars)")
    if WRITE:
        path.write_bytes(doc.replace("\n", eol).encode("utf-8"))
        print(f"     written {path.name} | eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'} | lines {len(doc.split(chr(10))) - 1}")
print(f"RESULT: {total} edits{' written' if WRITE else ' checked (dry; nothing written)'}")
