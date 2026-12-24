"""Run 73, first write: AD-19 (threat model for the four new modules of stage 3) is opened while the full PostgreSQL suite runs in
the background. The 15-field sheet goes into ledger section 8 and the item row becomes IN_PROGRESS BEFORE any code is written; this
commit holds the ledger alone. The records of the run (the suite's numbers, the stage report) are written by r73.py. Numbers come
from the inventory counted by r73_inventory.py (recounted here from the same JSON), from Git and from the ledger rows.
Usage: r73_brief.py <repo> <W> <inventory json> [--dry]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing  # noqa: E402

DRY = "--dry" in sys.argv[4:]
c = Closing(repo, W, DRY, "r73b")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))
HEAD = c.fact(head=subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip())
# --- the inventory of the four modules, compared with the JSON of r73_inventory.py ------------------------------------------------
inv = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
M = inv["modules"]
for name, module in M.items():
    text = next((repo / "migrations" / name).glob("*.sql")).read_text(encoding="utf-8")
    app = (repo / "app" / f"{name}.py").read_text(encoding="utf-8")
    test = (repo / "tests" / f"test_{name}.py").read_text(encoding="utf-8")
    assert (module["tables_n"], module["policies_n"], module["triggers_n"], module["routes_n"], module["events_n"], len(module["tests"])) == (
        len([t for t in re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(?:\w+\.)?(\w+)", text) if not t.endswith("_versions")]), len(re.findall(r"CREATE POLICY", text)),
        len(re.findall(r"CREATE TRIGGER", text)), len(re.findall(r"@router\.(?:get|post|put|patch|delete)\(", app)), len(set(re.findall(r'"(' + ("support" if name == "support_desk" else name) + r'\.[a-z_]+)"', app))),
        len(re.findall(r"^def test_", test, re.M))), (name, module)
T = c.fact(tables=sum(m["tables_n"] for m in M.values()), policies=sum(m["policies_n"] for m in M.values()), triggers=sum(m["triggers_n"] for m in M.values()),
           routes=sum(m["routes_n"] for m in M.values()), events=sum(m["events_n"] for m in M.values()), tests=sum(len(m["tests"]) for m in M.values()),
           docs=len(inv["threat_model"]["docs_naming_it"]), tests_naming=len(inv["threat_model"]["tests_naming_it"]), app_naming=inv["threat_model"]["app_naming_it"],
           matrix_lines=len(inv["matrix"]["lines_naming_a_test_of_the_four_modules"]), fields=15, hours=2, priority=5, run=73)
assert (T["tables"], T["policies"], T["triggers"], T["routes"], T["events"], T["tests"]) == (14, 33, 15, 26, 16, 20), T
assert (T["docs"], T["tests_naming"], T["app_naming"], T["matrix_lines"]) == (8, 0, 0, 0), T
blockers = (repo / "docs" / "SECURITY_AND_GA_BLOCKERS.md").read_text(encoding="utf-8")
section = blockers.split("## Mandatory negative tests to add")[1].split("\n## ")[0]
MANDATORY = c.fact(mandatory=len(re.findall(r"^\d+\. ", section, re.M)))["mandatory"]
assert MANDATORY == 8, MANDATORY
assert (repo / "docs" / "PR16-ONBOARDING.md").read_text(encoding="utf-8").count("## Threat model and operational boundaries") == 1
assert not (repo / "docs" / "AMC-THREAT-MODEL-STAGE3.md").exists() and not (repo / "tests" / "test_threat_model_stage3.py").exists()
rows = c.rows
floor = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`", next(line for line in rows if line.startswith("| Sàn test |")))
pg = re.search(r"chạy ở lượt \d\d:\d\d đến \d\d:\d\d ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`", next(line for line in rows if line.startswith("| Bộ đầy đủ có PostgreSQL |")))
c.fact(floor_at=floor.group(1), floor_day=floor.group(2), floor_code=floor.group(3), pg_day=pg.group(1), pg_code=pg.group(2))
# --- section 7 and the dashboard ------------------------------------------------------------------------------------------------
c.swap("| AD-19 |", "| Tài liệu có trust boundary và phép thử | OPEN |",
       f"| Tài liệu có trust boundary và phép thử; mở ở lượt {AT} ngày {DAY['day']} (phiếu ở mục 8, khóa lượt lấy bằng mã `AD-19`); lượt mở cũng là lượt kết thúc giai đoạn bốn module | IN_PROGRESS |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in items:
    tally[r.rstrip().split("|")[-2].strip()] = tally.get(r.rstrip().split("|")[-2].strip(), 0) + 1
assert (len(items), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (58, 19, 35, 1, 3), tally
c.items(len(items), tally["DONE"])
c.fact(open_items=tally["OPEN"], active=tally["IN_PROGRESS"], blocked=tally["BLOCKED-OWNER"])
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {tally['DONE']}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-19` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY['day']}: phiếu lập ở mục 8 trước khi viết mã. Lượt này trước hết kết thúc giai đoạn bốn module trong sandbox (bộ mặc định có nhánh PostgreSQL đầy đủ chạy lại trên lab ở nền, báo cáo giai đoạn ở lưu trữ phần A); "
          f"AD-06 đến AD-09 đã đóng ở mức L3 trong lab. Việc của AD-19 (tài liệu threat model cho bốn module, phép thử đọc tài liệu, dòng ma trận) ở các lượt sau. Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
# --- the sheet --------------------------------------------------------------------------------------------------------------------
INTRO1 = f"Phiếu mở lúc {AT} ngày {DAY['day']}, trước khi viết mã. Khóa lượt lấy với mã `AD-19`."
INTRO2 = (f"Ưu tiên bậc {T['priority']}, khối bảo mật và bàn giao sau giai đoạn bốn module trong sandbox. Phụ thuộc: AD-06 đến AD-09 (đã đóng ở mức L3 trong lab) và ma trận phép thử âm của M3 (AD-04, AD-05). "
          "Rủi ro: threat model thành một văn bản liệt kê mà không dẫn tới phép thử nào chạy được; một phép thử được dẫn nhưng chỉ chứng minh fixture; đọc «có threat model» thành «đã có đánh giá bảo mật độc lập».")
SHEET = [
    "### AD-19 · Threat model cho bốn module mới của giai đoạn 3: hỗ trợ sự cố, thương mại, thanh toán, PR & Influence",
    "",
    INTRO1,
    "",
    INTRO2,
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    f"| 1. Task ID | AD-19. Mỗi lượt của hạng mục lấy khóa với mã `AD-19`; nhãn `AD-19a`, `AD-19b` chỉ dùng trong tên log và bằng chứng. Lượt {T['run']} (`AD-19a`) còn mang việc kết thúc giai đoạn bốn module: bộ mặc định có nhánh PostgreSQL đầy đủ và báo cáo giai đoạn. |",
    f"| 2. Background | `docs/SECURITY_AND_GA_BLOCKERS.md` còn ô «Independent security review, threat model, load test and resilience exercises» chưa đánh dấu và ghi «Audit events are app-managed, not immutable or cryptographically sealed»; mục «Mandatory negative tests to add» có {MANDATORY} dòng. "
    f"`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (AD-04, AD-05) đối chiếu {MANDATORY} dòng đó với phép thử có lúc lập, và chưa có dòng nào dẫn tới phép thử của bốn module mới. Báo cáo đóng M3 (lưu trữ phần A) ghi «Chưa có threat model (AD-19)». "
    f"Repo đã có một threat model cho một phần: mục «Threat model and operational boundaries» của `docs/PR16-ONBOARDING.md` (văn xuôi về ranh giới, bảng phép thử và bằng chứng chạy được, việc kế). "
    f"Kiểm kê lúc mở phiếu, đếm bằng script: bốn module có {T['tables']} bảng, {T['policies']} chính sách dòng, {T['triggers']} trigger trên PostgreSQL, {T['routes']} thao tác API, {T['events']} sự kiện audit và {T['tests']} hàm phép thử; "
    f"{T['docs']} tài liệu dưới `docs/` nhắc «threat model» hoặc «trust boundary», {T['tests_naming']} tệp dưới `tests/` và {T['app_naming']} tệp dưới `app/` nhắc. Số bảng của cả lược đồ và số bảng có RLS phải đo bằng catalog của lab, không suy từ regex. |",
    "| 3. Business objective | Người vận hành, người tiếp quản và người phản biện bảo mật đọc một tài liệu và biết: tài sản của bốn module là gì; ai (vai nào, ở đâu) được chạm vào; ranh giới tin cậy nằm ở đâu; mỗi lối vào có lớp nào giữ; lớp đó do phép thử nào chứng minh; chỗ nào chưa có lớp hoặc chưa có phép thử. "
    "Mỗi lớp được nêu phải dẫn tới một phép thử có thật trong repo, đạt trên SQLite và trên PostgreSQL lab. Chỗ thiếu có hạng mục hoặc dòng rủi ro kèm mức độ. Tài liệu không tự nhận là đánh giá độc lập. |",
    "| 4. Canonical references | `docs/SECURITY_AND_GA_BLOCKERS.md` (checklist «Tenant isolation»; ô «Independent security review, threat model…»; mục «Mandatory negative tests to add»); `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (AD-04, AD-05); `docs/PR16-ONBOARDING.md` (mục «Threat model and operational boundaries»: mẫu); "
    "Master Instructions phần E (cô lập tenant, RBAC, đặc quyền tối thiểu, audit trail, kiểm soát truy cập API; hai phép kiểm bắt buộc: doanh nghiệp A không đọc hay sửa được dữ liệu doanh nghiệp B, agency không cho khách này đọc dữ liệu khách khác trong cùng tenant) và đoạn «Marketing có trách nhiệm»; "
    "mục 3, mục 4, mục 5, mục 9 và mục 10 của sổ; bốn phiếu đã đóng ở lưu trữ phần E (AD-06 đến AD-09) kèm «Kết quả» và «Thách thức dành cho người phản biện»; mã và migration của bốn module (`app/support_desk.py`, `app/commercial.py`, `app/billing.py`, `app/influence.py` và `migrations/<module>/`). |",
    f"| 5. Current baseline commit | `main` tại `{HEAD['head']}` (đầu lượt); sàn bộ mặc định đo trên cây `{floor.group(3)}`, bộ đầy đủ có PostgreSQL đo lần cuối trên cây `{pg.group(2)}` và chạy lại ở lượt này (số đo ghi ở dòng «Bộ đầy đủ có PostgreSQL»). |",
    f"| 6. Scope | (1) Một tài liệu `docs/AMC-THREAT-MODEL-STAGE3.md` cho bốn module: tài sản; chủ thể (người của tenant theo vai, người liên hệ của khách, người của tenant khác, tiến trình chạy và vai cơ sở dữ liệu của nó); ranh giới tin cậy (trình duyệt với API, API với cơ sở dữ liệu có chính sách dòng, tiến trình nền, tệp và nhật ký); "
    f"từng điểm cuối của bốn module ({T['routes']} thao tác) với lớp giữ ở ứng dụng và ở cơ sở dữ liệu; dạng đe dọa lấy từ {MANDATORY} dòng bắt buộc (đọc và ghi chéo tenant, chéo khách trong cùng tenant, mã định danh trong thân yêu cầu, gửi lại và ghi trùng, lệnh đã thu hồi hoặc hết hạn, rò bí mật và dữ liệu qua phản hồi lỗi và nhật ký) cộng dạng riêng của từng module (sửa nội dung sau khi được duyệt, bàn giao khi chưa đủ điều kiện, đổi con trỏ bản bằng SQL thô). "
    "(2) Một phép thử đọc tài liệu: mỗi phép thử được dẫn phải tồn tại trong repo (tệp và hàm) và mọi thao tác API của bốn module phải được nhắc tới; phép thử thuộc bộ mặc định. (3) Dòng mới trong ma trận phép thử âm cho bốn module, dẫn tới phép thử có thật. (4) Danh sách chỗ thiếu, mỗi chỗ có hạng mục ở mục 7 hoặc dòng ở mục 11 kèm mức độ. |",
    "| 7. Non-scope | Không phải đánh giá bảo mật độc lập (chưa có reviewer độc lập; chủ dự án quyết). Không sửa mã của bốn module trừ khi phát hiện lỗi bảo mật nghiêm trọng (thì ưu tiên trước mọi hạng mục và ghi ở mục 11). "
    "Không làm AD-14 (audit kháng can thiệp), AD-15 (lọc bí mật trong log và phản hồi lỗi), AD-16 (hạn mức tần suất và quota), AD-17 (header bảo mật), AD-18 (SBOM). Threat model cho phần sản phẩm trước giai đoạn này chỉ đối chiếu, không viết lại. "
    "Không kiểm thử tải và phục hồi; không gọi mô hình; không sửa `docs/SECURITY_AND_GA_BLOCKERS.md` (tài liệu cổng của chủ dự án); không đổi nguồn đóng băng ở mục 6; không mở quyền triển khai production. |",
    "| 8. Functional requirements | Tài liệu có một mục cho mỗi module và một bảng chung: (a) tài sản, bảng chứa và vòng жизни (chỉ nhận thêm hay sửa được); (b) chủ thể, vai và phạm vi (tenant, khách); (c) ranh giới tin cậy nêu bằng chữ, một đoạn cho mỗi bên; "
    "(d) mỗi điểm cuối: vai được nhận, lớp thứ nhất ở ứng dụng (cổng vai, bộ lọc theo tenant và khách), lớp thứ hai ở cơ sở dữ liệu (chính sách dòng, trigger), sự kiện audit, phép thử chứng minh (tệp và hàm) và trạng thái đạt trên SQLite và trên PostgreSQL lab; (e) dạng đe dọa, lớp giữ, phép thử; (f) chỗ thiếu. "
    "`tests/test_threat_model_stage3.py` đọc tài liệu: mỗi tên phép thử được dẫn tồn tại dưới `tests/`, và mọi thao tác API của bốn module đều xuất hiện trong tài liệu; thiếu một trong hai thì đỏ. Mỗi dòng mới của ma trận dẫn tới một phép thử có thật. Script kiểm kê (sự tồn tại của phép thử, đủ điểm cuối) nằm ở `$W/tmp/` và được sao chép vào bằng chứng. |",
    "| 9. Technical constraints | Tài liệu và ma trận là tệp dưới `docs/`; phép thử mới là một tệp dưới `tests/`, không dùng fixture cơ sở dữ liệu. Không đổi tệp dưới `app/`, `migrations/` hay `catalog/`; nếu phải đổi thì theo quy trình `auto_runtime_lock.py check` rồi `append --reason`, ghi fingerprint trước khi chạy migrate của lab. "
    "Số liệu về bảng và chính sách trên lab đo bằng catalog (`pg_policies`, `pg_class`), không suy từ regex. Chỉ dùng dữ liệu thử tổng hợp; không in ENVFILE; không ghi bí mật vào tài liệu. |",
    f"| 10. Acceptance criteria | Tài liệu có đủ (a) đến (f) cho cả bốn module. Phép thử đọc tài liệu đạt trên SQLite và trên PostgreSQL lab. Mỗi lớp được nêu trong tài liệu dẫn tới ít nhất một phép thử có thật, đạt ở bộ đầy đủ có PostgreSQL mới nhất (số đo ở dòng «Bộ đầy đủ có PostgreSQL`). "
    f"Mỗi điểm cuối của bốn module ({T['routes']} thao tác) được nêu cùng vai được nhận. Mỗi chỗ thiếu có hạng mục ở mục 7 hoặc dòng ở mục 11 kèm mức độ. Ruff đạt; bộ mặc định không dưới sàn (thêm phép thử thì ghi lý do ở trường 11 và ở dòng «Sàn test»). "
    "Tài liệu ghi rõ: do một mô hình, một phiên viết; chưa có đánh giá độc lập; mức tối đa L3 trong lab. Đóng khi đủ các tiêu chí trên. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    "| 11. Test requirements | `tests/test_threat_model_stage3.py`: một hàm, không dùng fixture cơ sở dữ liệu, nên bộ mặc định thêm một phép thử thu thập và một phép thử đạt; sàn tăng một, lý do ghi ở dòng «Sàn test». Phép thử âm của bốn module đã có (tệp `tests/test_support_desk.py`, `tests/test_commercial.py`, `tests/test_billing.py`, `tests/test_influence.py`) được dẫn, không viết lại. Ruff trên bốn thư mục. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    "| 12. Security requirements | Tài liệu không chứa bí mật, DSN, token hay dữ liệu khách thật. Không vì viết tài liệu mà nới hay xóa phép thử âm. Không gọi công cụ ngoài, không tải tài liệu ngoài. Lỗi bảo mật nghiêm trọng phát hiện khi viết (ví dụ một điểm cuối không có lớp giữ ở cả hai tầng) thì ghi ngay ở mục 11, lập hạng mục và ưu tiên trước phần tài liệu. |",
    "| 13. Documentation requirements | mục 0, mục 7, mục 8 (phiếu này), mục 11, mục 12 khi áp dụng; lưu trữ phần A (dòng lượt), phần B (quyết định về cách chọn dạng đe dọa và về mức «đủ» của một lớp), phần D (số đo); `docs/AMC-THREAT-MODEL-STAGE3.md` (tài liệu mới); `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (dòng mới của bốn module). |",
    f"| 14. Required evidence | `$W/evidence/AD-19/` (`inventory.json`, `full-run.json` của lượt kết thúc giai đoạn, `closing-facts-{T['run']}.json`, `summary-lines-{T['run']}.txt`, công cụ của các lượt trong danh sách hash); `$W/logs/AD-19a-*` (không kể tệp chứa token); script `$W/tmp/r73_inventory.py` (kiểm kê), `$W/tmp/r73_brief.py` (phiếu) và `$W/tmp/r73.py` (ghi sổ). |",
    f"| 15. Stop, rollback, handoff | Dừng phần đang làm khi sắp quá {T['hours']} giờ giữ khóa: commit phần đã xanh, ghi phần dở ở trường này, để IN_PROGRESS. Hoàn nguyên bằng `git checkout`. Chờ chủ dự án, không chặn phần tài liệu: một đánh giá bảo mật độc lập (ai là reviewer, phạm vi, ngân sách); tài liệu này có được tính cho ô «threat model» của cổng phát hành hay không. "
    f"Việc dang sau lượt {T['run']}: tài liệu, phép thử đọc tài liệu và dòng ma trận chưa bắt đầu; lượt kế làm theo trường 6 và trường 8. |",
    "",
]
assert len(SHEET) == 24 and sum(line.startswith("| ") and line.endswith(" |") for line in SHEET[8:23]) == 15, len(SHEET)
assert all(line.count(" | ") == 1 for line in SHEET[8:23]), [line[:40] for line in SHEET[8:23] if line.count(" | ") != 1]
assert max(len(line) for line in SHEET[8:23]) < 1500, [len(line) for line in SHEET[8:23]]
c.add_brief(SHEET)
print(c.write())
