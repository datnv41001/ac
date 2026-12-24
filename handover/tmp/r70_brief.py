"""Run 70, first write: AD-09 (MKT-14 PR & Influence in the sandbox) is opened. The 15-field sheet goes into ledger section 8
and the item row becomes IN_PROGRESS BEFORE any code is written; this commit holds the ledger alone. The records of the run
are written by r70.py. Numbers come from the inventory of the repository (recounted here and compared with the JSON line of
r70_inventory.py), from Git, from the ledger rows and from the design constants, which r70.py checks against the code.
Usage: r70_brief.py <repo> <W> <inventory counts json> [--dry]"""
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
c = Closing(repo, W, DRY, "r70b")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))
HEAD = c.fact(head=subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip())
# --- the inventory, recounted here and compared with the report of r70_inventory.py --------------------------------------------------
groups = {folder: [p for p in (repo / folder).rglob("*") if p.is_file() and p.suffix in (".py", ".sql", ".json", ".js", ".html", ".css")] for folder in ("app", "migrations", "tests", "catalog")}
new = re.compile(r"\bKOL\b|\bKOC\b|influenc|\bPR[ /]|press release|media list|outreach|báo chí", re.I)
recount = {"files": {folder: len(group) for folder, group in groups.items()}, "pr_words": {"app": sum(bool(new.search(p.read_text(encoding="utf-8", errors="replace"))) for p in groups["app"]),
                                                                                             "migrations": sum(bool(new.search(p.read_text(encoding="utf-8", errors="replace"))) for p in groups["migrations"]),
                                                                                             "tests": sum(bool(new.search(p.read_text(encoding="utf-8", errors="replace"))) for p in groups["tests"])}}
reported = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))["counts"]
assert recount["files"] == reported["files"], (recount["files"], reported["files"])
# No file of the application or of the migrations speaks of KOL, influencers or PR; the only match under tests/ is a pull request number.
assert recount["pr_words"] == {"app": 0, "migrations": 0, "tests": reported["pr"]["tests"]} and (reported["kol"]["app"], reported["kol"]["migrations"], reported["influencer"]["app"], reported["influencer"]["migrations"], reported["pr"]["app"], reported["pr"]["migrations"]) == (0,) * 6, (recount, reported)
assert [p.relative_to(repo).as_posix() for p in groups["tests"] if new.search(p.read_text(encoding="utf-8", errors="replace"))] == ["tests/check_guide_qa_receipt_cutover.py"], "the one file under tests/"
I = c.fact(code_files={folder: reported["files"][folder] for folder in ("app", "migrations", "tests")}, catalog_files=reported["files"]["catalog"])
rows = c.rows
floor = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`", next(line for line in rows if line.startswith("| Sàn test |")))
pg = re.search(r"chạy ở lượt \d\d:\d\d đến \d\d:\d\d ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`", next(line for line in rows if line.startswith("| Bộ đầy đủ có PostgreSQL |")))
c.fact(floor_at=floor.group(1), floor_day=floor.group(2), floor_code=floor.group(3), pg_day=pg.group(1), pg_code=pg.group(2))
breakdown = (repo / "docs" / "AMC-WORK-BREAKDOWN.md").read_text(encoding="utf-8")
SIGNAL_ROW = re.search(r"\| MKT-14 \| PR & Influence \| WF-15 \| Đặc tả \| ([^.]+\.) \|", breakdown)
signal = SIGNAL_ROW.group(1)
assert signal == "Duyệt quyền hình ảnh, claim và phát ngôn KOL trước khi bàn giao.", signal
# --- the design of the sandbox module, as constants the closing script will check against the code -------------------------------------
d = {"tables": 4, "operations": 7, "policies": 10, "triggers": 4, "kinds": 3, "events": 4, "version": 1, "schema": 27, "refused": [403, 404, 409, 422, 42501],
     "hours": 2, "priority": 4, "widths": [1440, 820, 390]}
D = c.fact(design=d, codes=["WF-15", "MKT-14", "L3"], fields=15, run=70, module="MKT-14", migration="001_briefs.sql",
           table_names=["influence_briefs", "influence_items", "influence_item_revisions", "influence_approvals"], kinds=["image", "claim", "statement"], trace="PR9-TRACEABILITY.md")
assert (d["tables"], d["operations"], d["policies"], d["triggers"], d["kinds"], d["events"], d["schema"], d["refused"]) == (4, 7, 10, 4, 3, 4, 27, [403, 404, 409, 422, 42501]), d
ITEM_OLD = "| Duyệt quyền hình ảnh, claim, phát ngôn KOL trước khi bàn giao | OPEN |"
c.swap("| AD-09 |", ITEM_OLD, f"| Duyệt quyền hình ảnh, claim, phát ngôn KOL trước khi bàn giao; mở ở lượt {AT} ngày {DAY['day']} (phiếu ở mục 8, khóa lượt lấy bằng mã `AD-09`) | IN_PROGRESS |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in items:
    tally[r.rstrip().split("|")[-2].strip()] = tally.get(r.rstrip().split("|")[-2].strip(), 0) + 1
assert (len(items), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (58, 18, 36, 1, 3), tally
c.items(len(items), tally["DONE"])
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {tally['DONE']}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-09` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY['day']}: phiếu lập ở mục 8 trước khi viết mã; phần dữ liệu và API của MKT-14 (brief truyền thông: quyền hình ảnh, claim, phát ngôn KOL, duyệt theo bản trước khi bàn giao) theo tín hiệu nghiệm thu "
          f"«{signal}»; giao diện và phần đóng ở lượt sau. Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
INTRO1 = f"Phiếu mở lúc {AT} ngày {DAY['day']}, trước khi viết mã. Khóa lượt lấy với mã `AD-09`."
INTRO2 = (f"Ưu tiên bậc {d['priority']}, giai đoạn bốn module trong sandbox (sau M3), module cuối cùng của giai đoạn. Phụ thuộc: không; dùng khách, thương hiệu, thành viên với vai nội bộ và vai khách, sự kiện audit, chính sách dòng với `member_role` và `client_scope`, và mẫu một module có người liên hệ của khách ký theo bản (thương mại). "
          "Rủi ro: «bàn giao» của brief bị đọc thành đường bàn giao bản giao thật của sản phẩm trong khi nó mới là một lượt chuyển trạng thái của module; khách duyệt một bản rồi nhân viên sửa nội dung mà lần duyệt cũ vẫn còn tính; giữ khóa quá hai giờ khi vừa viết migration vừa viết phép thử.")
SHEET = [
    "### AD-09 · MKT-14 PR & Influence trong sandbox: brief truyền thông, duyệt quyền hình ảnh, claim và phát ngôn KOL trước khi bàn giao",
    "",
    INTRO1,
    "",
    INTRO2,
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-09. Mỗi lượt của hạng mục lấy khóa với mã `AD-09`; nhãn `AD-09a`, `AD-09b` chỉ dùng trong tên log và bằng chứng. |",
    f"| 2. Background | Module MKT-14 ở `docs/AMC-WORK-BREAKDOWN.md` còn «Đặc tả» với tín hiệu nghiệm thu «{signal}»; WF-15 PR/Influencer/Events có điểm khởi phát «communications brief», các bước «research → shortlist → outreach draft → brief/contract checklist → logistics → measurement», "
    f"ghi chú «Brief sự kiện/KOL. Phát ngôn từ một mẫu giữ đúng phạm vi.» và điều kiện «KOL/giá/thỏa thuận cần người phê duyệt»; vai `ai-pr-influencer-event-coordinator` ghi «Chốt quyền hình ảnh và phát ngôn → brand duyệt brief KOL/sự kiện.»; "
    f"`docs/PRODUCT_SPEC_V1.md` liệt kê phần của module (media list, PR brief, press release draft, KOL research, outreach draft, rights/contract records, events); `docs/IMPLEMENTATION_STATUS.md` ghi «Chưa có run đủ điều kiện cho PR/Influencer/Events». "
    f"Kiểm kê lúc mở phiếu, đếm bằng script trên {I['code_files']['app']} tệp dưới `app/`, {I['code_files']['migrations']} tệp dưới `migrations/` và {I['code_files']['tests']} tệp dưới `tests/`: không tệp nào dưới `app/` và `migrations/` nói về KOL, influencer hay PR (dưới `tests/` chỉ có một số pull request); không bảng nào về quyền hình ảnh, phát ngôn hay brief truyền thông; "
    "chữ «statement» chỉ có ở module thương mại (bản phạm vi công việc) và ở khối tri thức, dữ kiện. Đã có để dùng lại: khách, thương hiệu, thành viên với vai nội bộ và vai khách, sự kiện audit, các hàm của chính sách dòng (`member_role`, `client_scope`), khóa chống gửi trùng và mẫu một module của giai đoạn này (thương mại, hỗ trợ sự cố). |",
    "| 3. Business objective | Một brief truyền thông (PR, KOL, sự kiện) của agency cho một khách gắn ba loại mục: quyền hình ảnh, claim về sản phẩm và phát ngôn KOL. Nhân viên viết brief và các mục; mỗi mục có các bản đánh số. "
    "Người liên hệ của khách (phía thương hiệu) duyệt từng mục theo số bản và digest của bản đó; chỉ bản hiện tại được duyệt, nên một thay đổi làm mọi lần duyệt trước đó hết hiệu lực. "
    "Agency chỉ bàn giao brief khi mọi mục đều đã được duyệt ở bản hiện tại; sau khi bàn giao brief không đổi nữa. Người liên hệ của khách khác không đọc và không duyệt được. |",
    "| 4. Canonical references | `docs/AMC-WORK-BREAKDOWN.md` (dòng MKT-14, WF-15, vai AI PR/Influencer/Event Coordinator); `docs/PRODUCT_SPEC_V1.md` (dòng MKT-14, WF-15); Master Instructions phần E (cô lập tenant, RBAC, dấu vết audit; đoạn «Marketing có trách nhiệm»: bản quyền và phê duyệt nội dung có rủi ro) và phần F (dòng «PR, đối tác, sự kiện, offline»); "
    "mục 3, mục 4 và mục 5 của sổ; mục 10 của sổ (giới hạn của hạng mục); `migrations/commercial/001_sow.sql` và `app/commercial.py` (mẫu một module có người liên hệ của khách ký theo bản); `migrations/support_desk/001_incidents.sql` và `app/support_desk.py` (mẫu mục thuộc khách và thương hiệu). |",
    f"| 5. Current baseline commit | `main` tại `{HEAD['head']}` (đầu lượt); sàn bộ mặc định đo trên cây `{floor.group(3)}`, bộ đầy đủ có PostgreSQL đo trên cây `{pg.group(2)}`. |",
    f"| 6. Scope | (1) Dữ liệu: {d['tables']} bảng (`influence_briefs`, `influence_items`, `influence_item_revisions`, `influence_approvals`, đều thuộc tenant) trong một dòng migration riêng của module (`migrations/influence/`), có RLS trên PostgreSQL; bản của mục và lần duyệt chỉ nhận thêm, bước của con trỏ bản và lượt bàn giao được trigger giữ ở cả hai nhánh. "
    f"(2) API dưới `/api/tenants/<tenant_id>/influence/briefs`, {d['operations']} thao tác: đọc danh sách; lập brief; đọc một brief; thêm một mục (kèm bản {d['version']}); sửa một mục (bản kế tiếp); duyệt một mục (người liên hệ của khách, theo số bản và digest); bàn giao. "
    "(3) Phép thử: chuỗi nghiệm thu, cô lập tenant, khách và thương hiệu ở API và ở SQL thô, sự kiện audit, cổng khởi động. (4) Giao diện cho đúng người nhận (lượt sau). (5) Tài liệu của module. Phần làm của từng lượt ghi ở trường 10 và trường 15. |",
    "| 7. Non-scope | Nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và kiểm «giữ đúng phạm vi», hợp đồng, giá và thù lao KOL, hậu cần sự kiện, đo lường: các bước còn lại của WF-15, cần hạng mục riêng; mẫu phát ngôn bằng mô hình cần ngân sách mô hình. "
    "Nối lượt «bàn giao» của brief vào đường bàn giao bản giao (`app/delivery.py`) hay đường điều phối thật: thuộc hạng mục riêng. Kiểm pháp lý về quyền hình ảnh theo thị trường. Một bước duyệt nội bộ của agency trước khi thương hiệu duyệt. Không gửi thư, không liên hệ KOL, không gọi mô hình, không đổi số lược đồ, không đụng nguồn đóng băng ở mục 6. |",
    f"| 8. Functional requirements | Một brief thuộc một tenant, một khách và (tuỳ chọn) một thương hiệu của khách đó; nhân viên từ vai editor lập brief, thêm mục và sửa mục; người liên hệ của khách của brief đọc và duyệt; người liên hệ của khách khác nhận {d['refused'][1]} như một mã không tồn tại. "
    f"Mỗi mục có một loại (`image` là quyền hình ảnh, `claim`, `statement` là phát ngôn KOL) và các bản đánh số từ {d['version']}; sửa một mục ghi bản kế tiếp với digest của nội dung bản đó và chỉ nhận khi mang số bản đã đọc; nội dung không đổi thì trả {d['refused'][3]}. "
    f"Duyệt: người liên hệ của khách gửi số bản và digest; chỉ bản hiện tại được duyệt, lệch thì trả {d['refused'][2]}; một bản nhiều nhất một lần duyệt; gửi lại cùng nội dung trả lại cùng bản ghi; nhân viên không tự duyệt được ({d['refused'][0]}). "
    f"Bàn giao: chỉ khi brief còn nháp, có ít nhất một mục và mọi mục đều được duyệt ở bản hiện tại; nếu không, trả {d['refused'][2]} và không ghi gì; bàn giao ghi giờ và người bàn giao; sau đó không thêm, không sửa, không duyệt bản mới ({d['refused'][2]}). "
    "Trạng thái «đã duyệt» và «sẵn sàng bàn giao» tính lúc đọc, không lưu. Giờ theo đồng hồ của máy chủ. |",
    f"| 9. Technical constraints | Dòng migration riêng có bảng phiên bản `amc_acl.influence_versions` (hiện {d['version']} mức), cài bởi `migrations/apply.py` và kiểm ở cổng khởi động (`migrations/influence_contract.py`); số lược đồ {d['schema']} giữ nguyên. "
    f"{d['policies']} chính sách dòng và {d['triggers']} trigger trên PostgreSQL; nhánh SQLite nhận các trigger tương ứng lúc dựng bảng. Route lập brief nhận `client_id` và `brand_id` trong thân nên được ghim ở bảng kiểm kê mã định danh (`tests/test_body_identifier_inventory.py`) kèm phép quét. "
    "Đổi tệp dưới `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` và ghi fingerprint trước khi chạy migrate của lab. Chỉ dùng dữ liệu thử tổng hợp; không in ENVFILE. Chạy nhánh PostgreSQL lab của tệp phép thử mới; bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn. |",
    f"| 10. Acceptance criteria | Một phép thử đi hết tín hiệu nghiệm thu, đạt trên SQLite và PostgreSQL lab: lập brief với {d['kinds']} mục (quyền hình ảnh, claim, phát ngôn KOL) → bàn giao bị từ chối, không ghi gì → khách duyệt quyền hình ảnh → bàn giao vẫn bị từ chối → nhân viên sửa claim (bản kế tiếp) → khách duyệt claim bằng bản cũ bị từ chối, bằng digest sai bị từ chối, bằng bản hiện tại được nhận → khách duyệt phát ngôn → nhân viên sửa quyền hình ảnh nên lần duyệt trước hết hiệu lực, bàn giao bị từ chối → khách duyệt quyền hình ảnh bản hiện tại → bàn giao được nhận → sau đó thêm mục, sửa mục, duyệt bản mới đều bị từ chối; khách đọc lại thấy {d['kinds']} mục đều được duyệt ở bản hiện tại. "
    f"Phép thử âm: người của tenant khác, người liên hệ của khách khác trong cùng tenant, thương hiệu của khách khác trong thân yêu cầu: không đọc, lập, thêm, sửa, duyệt hay bàn giao được (gửi hai lần, không ghi gì, có đối chứng), ở API và ở SQL thô trên PostgreSQL; nhân viên không tự duyệt được. "
    f"Mỗi thao tác ghi của nhân viên có một sự kiện audit, lần duyệt của khách không để lại sự kiện (có phép thử). Cổng khởi động từ chối dòng migration cài dở (có phép thử). Giao diện cho đúng người nhận đạt ở {d['widths'][0]} px, {d['widths'][1]} px và {d['widths'][2]} px, sáng và tối, đi hết bằng bàn phím (lượt sau). "
    "Ruff đạt; bộ mặc định không dưới sàn; fingerprint mới được ghi. Tài liệu ghi mức L đã đạt và phần chưa làm. Đóng khi đủ các tiêu chí trên; mức tối đa L3 trong lab. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    "| 11. Test requirements | `tests/test_influence.py`: phép thử dùng fixture `api` có hai nhánh, nhánh PostgreSQL lab bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, nên số bỏ qua của bộ mặc định tăng thêm một cho mỗi hàm phép thử dùng fixture này; đo riêng trên lab. Phép thử kiểm kê mã định danh trong thân yêu cầu chạy riêng sau khi thêm route. Ruff trên bốn thư mục. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    f"| 12. Security requirements | Cô lập tenant ở cả ứng dụng và chính sách dòng; người của tenant khác và người liên hệ của khách khác nhận {d['refused'][1]} như một mã không tồn tại; thương hiệu trong thân lập brief phải thuộc tenant và thuộc khách đó, không thì trả {d['refused'][1]} và không ghi gì; nhân viên từ vai editor ghi brief và mục, người liên hệ của khách chỉ ghi lần duyệt của mình; "
    f"lần duyệt và bản của mục chỉ nhận thêm, con trỏ bản đi từng bước một và lượt bàn giao do trigger giữ ({d['refused'][4]} khi vi phạm ở PostgreSQL); người viết không tự duyệt được vì chỉ người liên hệ của khách ghi được lần duyệt; mỗi thao tác ghi của nhân viên có một sự kiện audit; không trường nào nhận bí mật; không ghi bí mật vào log. |",
    "| 13. Documentation requirements | mục 0, mục 7, mục 8 (phiếu này), mục 11, mục 12 khi áp dụng; lưu trữ phần A (dòng lượt), phần B (quyết định về người duyệt, về bản đánh số của mục và về lượt bàn giao), phần D (số đo và fingerprint); khi đóng: dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`. |",
    "| 14. Required evidence | `$W/evidence/AD-09/`; `$W/logs/AD-09a-*` (không kể tệp chứa token); script `$W/tmp/r70_sources.py` (nguồn), `$W/tmp/r70_inventory.py` (kiểm kê), `$W/tmp/r70_brief.py` (phiếu) và `$W/tmp/r70.py` (ghi sổ). |",
    f"| 15. Stop, rollback, handoff | Dừng phần đang làm khi sắp quá {d['hours']} giờ giữ khóa: commit phần đã xanh, ghi phần dở ở trường này, để IN_PROGRESS. Hoàn nguyên bằng `git checkout`. Quyết định chờ chủ dự án, không chặn phần sandbox: ai duyệt ở tenant không có người liên hệ của khách (in-house) và agency có cần một bước duyệt nội bộ trước khi thương hiệu duyệt không; mẫu phát ngôn và «giữ đúng phạm vi» do ai duyệt, kiểm bằng người hay bằng mô hình; biểu mẫu đồng ý quyền hình ảnh theo thị trường. "
    "Việc ngoài tín hiệu nghiệm thu của module (ghi ở trường 7) lập hạng mục riêng khi bắt đầu. Lab cần cài dòng migration này trước khi chạy nhánh PostgreSQL lab. |",
    "",
]
assert len(SHEET) == 24 and sum(line.startswith("| ") and line.endswith(" |") for line in SHEET[8:23]) == 15, len(SHEET)
assert all(line.count(" | ") == 1 for line in SHEET[8:23]), [line[:40] for line in SHEET[8:23] if line.count(" | ") != 1]
assert max(len(line) for line in SHEET[8:23]) < 1500, [len(line) for line in SHEET[8:23]]
c.add_brief(SHEET)
print(c.write())
