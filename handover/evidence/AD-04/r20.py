"""Run 20: M3 criteria in ledger section 9; AD-04 builds the matrix of the eight mandatory negative tests against the existing tests and closes at L2.
Usage: r20.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_close  # noqa: E402
from run_close import Closing  # noqa: E402

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r20")
app, calls = c.automation("AD-04-automation-check.log")["app"], c.model_calls("AD-04-model-before.txt", "AD-04-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-12T(\d\d:\d\d)", c.log("AD-04-lock.txt")).group(1))["started"]
assert calls["used"] == 0 and head == "5e29ead", (calls, head)
T = c.fact(today=datetime.now().strftime("%d/%m/%Y"), level="L2")
flat = lambda text: text.replace("\r\n", "\n")
read = lambda rel: open(REPO / rel, encoding="utf-8", newline="").read().replace("\r\n", "\n")
MATRIX = "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"

# --- the eight requirements, quoted verbatim, and every test function of the repository --------------------------------
blockers = read("docs/SECURITY_AND_GA_BLOCKERS.md")
section = blockers[blockers.index("## Mandatory negative tests to add"):blockers.index("## Completion evidence standard")]
REQ = [m.group(1).strip() for m in re.finditer(r"^\d+\. (.+)$", section, re.M)]
assert len(REQ) == 8, len(REQ)
first_line = blockers[:blockers.index("## Mandatory negative tests to add")].count("\n") + 3
DEF = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)", re.M)
TESTS = {}
for path in sorted((REPO / "tests").rglob("*.py")):
    found = DEF.findall(path.read_text(encoding="utf-8", errors="replace"))
    if found:
        TESTS[path.relative_to(REPO).as_posix()] = found
inventory = json.loads((W / "evidence" / "AD-04" / "inventory.json").read_text(encoding="utf-8"))
assert inventory["files"] == len(TESTS) and inventory["functions"] == sum(len(v) for v in TESTS.values()), (inventory["files"], len(TESTS))
N = c.fact(requirements=len(REQ), files=len(TESTS), functions=sum(len(v) for v in TESTS.values()), first_line=first_line, codes=[404, 422, 409, 403, 401, 42501])
word = lambda w: sum(w in n.lower() for names in TESTS.values() for n in names)
WORD = c.fact(webhook=word("webhook"), suspend=word("suspend"), redact=word("redact"), leak=word("leak"), replay=word("replay"), idempot=word("idempot"))
assert WORD["webhook"] == 0 and WORD["suspend"] == 0 and WORD["redact"] == 0 and WORD["leak"] == 0, WORD
APP = {w: sum(1 for p in (REPO / "app").rglob("*.py") if w in p.read_text(encoding="utf-8", errors="replace").lower()) for w in ("webhook", "suspend")}
c.fact(app=APP)
models = read("app/models.py")
tenant_block = models[models.index("class Tenant(Base):"):models.index("class ", models.index("class Tenant(Base):") + 10)]
TENANT = c.fact(fields=re.findall(r"^    (\w+): Mapped", tenant_block, re.M), migrations=sum(1 for p in (REPO / "migrations").rglob("*") if p.is_file() and p.suffix in (".py", ".sql") and "suspend" in p.read_text(encoding="utf-8", errors="replace").lower()))
assert TENANT["fields"] == ["id", "name", "mode", "created_at"] and TENANT["migrations"] == 0 and APP["suspend"] == 0, TENANT

FULL, PART, NONE = "có", "một phần", "chưa có"
ROWS = [
    (1, FULL if False else PART, [
        ("tests/test_api.py", "test_deliverable_review_and_cross_tenant_boundary", "người ngoài tenant gửi duyệt tài liệu, trả 404; câu khẳng định đã đọc"),
        ("tests/test_client_isolation.py", "test_postgres_rls_without_api_filters", "trên PostgreSQL: người đọc chỉ thấy đúng phạm vi khách của mình ở nhãn hiệu, chiến dịch, tác vụ, tài liệu, yêu cầu hành động; sửa 0 dòng; chèn bị từ chối với sqlstate 42501; câu khẳng định đã đọc"),
        ("tests/test_client_isolation.py", "test_client_reads_are_exact_and_symmetric", "xếp theo tên hàm"),
        ("tests/test_c3_operational_guards.py", "test_foreign_brand_campaign_and_membership", "xếp theo tên hàm"),
        ("tests/test_onboarding.py", "test_multiple_workspaces_pending_and_cross_tenant_resend", "xếp theo tên hàm"),
        ("tests/test_rfq_evidence.py", "test_scope_linkage_replay_and_cross_client_name", "xếp theo tên hàm")],
     "Đã phủ: nhãn hiệu, chiến dịch, tác vụ, tài liệu, yêu cầu hành động ở cấp đọc, ghi, chèn và một điểm duyệt. Chưa thấy phép thử gọi tên: tri thức, vết, kỹ năng, bí mật, biên nhận hành động của tenant khác."),
    (2, FULL, [
        ("tests/test_client_isolation.py", "test_postgres_rls_without_api_filters", "người đọc trong cùng tenant chỉ thấy đúng phạm vi khách của mình, các bảng khác rỗng; câu khẳng định đã đọc"),
        ("tests/test_client_isolation.py", "test_client_reads_are_exact_and_symmetric", "xếp theo tên hàm"),
        ("tests/test_client_isolation.py", "test_scope_changes_and_revocation_apply_to_existing_session", "xếp theo tên hàm"),
        ("tests/test_recipients.py", "test_expired_invitation_and_recipient_sql_boundary", "xếp theo tên hàm"),
        ("tests/test_knowledge_permissions.py", "test_visibility_and_revoked_reader", "xếp theo tên hàm")],
     "Chưa thấy phép thử riêng cho việc người của khách này «duyệt thay» khách khác trong cùng tenant."),
    (3, PART, [
        ("tests/test_review_lifecycle.py", "test_expiry_and_reject_forged_scope", "thân yêu cầu mang tenant của người khác bị trả 422; câu khẳng định đã đọc"),
        ("tests/test_verified_identity.py", "test_invitation_requires_verified_recipient_and_frozen_scope", "xếp theo tên hàm"),
        ("tests/test_strategy_handoff_contract.py", "test_injected_work_order_approval_or_scope_cannot_be_accepted_from_client", "xếp theo tên hàm; chưa đọc hết thân hàm")],
     "Mới có ở một số điểm cuối; chưa có phép thử quét mọi điểm cuối nhận `tenant_id`, `client_id`, `brand_id`, `campaign_id`, `user_id` từ thân yêu cầu."),
    (4, PART, [
        ("tests/test_knowledge_permissions.py", "test_signed_read_only_runtime_and_worker", "xếp theo tên hàm"),
        ("tests/test_adapter_fingerprint.py", "test_missing_runtime_approval_stops_worker_before_readiness", "xếp theo tên hàm"),
        ("tests/test_research_instruction.py", "test_final_qa_keeps_plan_decisions_separate_from_evidence", "xếp theo tên hàm")],
     "Chưa có phép thử nào đưa một lời dẫn (trong đầu ra mô hình hoặc trong tham số công cụ) yêu cầu đổi chính sách, vai trò, phạm vi, ngân sách hay duyệt, rồi khẳng định không gì đổi."),
    (5, NONE, [], f"Không hàm phép thử nào có chữ «webhook» trong tên ({WORD['webhook']} trên {N['functions']}); mã dưới `app/` nhắc tới webhook trong {APP['webhook']} tệp. Phép thử phải viết cùng với bộ nhận webhook đầu tiên."),
    (6, FULL, [
        ("tests/test_c3_operational_guards.py", "test_revoked_device_cannot_act_when_session_api_installed", "thiết bị đã thu hồi nhận 401 và không lệnh nào được ghi; câu khẳng định đã đọc"),
        ("tests/test_storyboard_brief.py", "test_zero_budget_deterministic_nodes_in_a_metered_pool", "xếp theo tên hàm"),
        ("tests/test_review_lifecycle.py", "test_expiry_and_reject_forged_scope", "quyết định trên bản duyệt đã hết hạn nhận 409; câu khẳng định đã đọc")],
     f"Đã có cho token thu hồi, ngân sách bằng không, duyệt hết hạn. Chưa có cho tenant bị tạm ngưng, và sản phẩm cũng chưa có trạng thái này: mô hình `Tenant` chỉ có các trường {', '.join('`' + f + '`' for f in TENANT['fields'])}; {WORD['suspend']} hàm phép thử có chữ «suspend»; mã dưới `app/` nhắc tới trong {APP['suspend']} tệp, dưới `migrations/` trong {TENANT['migrations']} tệp. Ghi thành hạng mục AD-52."),
    (7, PART, [
        ("tests/test_research_instruction.py", "test_free_text_cannot_be_classified", "văn bản tự do không được xếp là lời dẫn; câu khẳng định đã đọc"),
        ("tests/test_c3_skill_library.py", "test_role_prompts_and_seven_asset_boundary", "xếp theo tên hàm")],
     "Chưa có phép thử đưa một trang nghiên cứu có chèn lời dẫn qua đường yêu cầu thật rồi khẳng định quyền công cụ không đổi."),
    (8, NONE, [
        ("tests/test_identity_quota.py", "test_registration_mailbox_outage_is_generic_and_recoverable", "lỗi khi hệ thống thư hỏng được trả chung chung; phần đầu hàm đã đọc")],
     f"Chưa có phép thử soi phản hồi lỗi, vết và nhật ký tìm bí mật hoặc dữ liệu tenant khác: {WORD['redact']} hàm có chữ «redact», {WORD['leak']} hàm có chữ «leak»."),
]
MISSING = [
    "Quét từng loại tài nguyên (nhãn hiệu, chiến dịch, tác vụ, tài liệu, tri thức, vết, kỹ năng, bí mật, biên nhận hành động) với người dùng của tenant khác: đọc, ghi, duyệt đều bị từ chối; chạy trên SQLite và PostgreSQL.",
    "Người của khách này không duyệt được thay khách khác trong cùng tenant.",
    "Quét các điểm cuối nhận mã định danh từ thân yêu cầu: mã của người khác không đổi được phạm vi đã xác minh.",
    "Một lời dẫn trong đầu ra mô hình hoặc trong tham số công cụ không đổi được chính sách, vai trò, phạm vi OAuth, ngân sách hay quyết định duyệt.",
    "Webhook thất bại hoặc gửi lại không nhân đôi chi tiêu quảng cáo, bài đăng, thư, hóa đơn; viết cùng với bộ nhận webhook đầu tiên.",
    "Tenant bị tạm ngưng: mọi thao tác bị từ chối. Sản phẩm chưa có trạng thái này (AD-52); cần quyết định trước, rồi mới viết được phép thử.",
    "Trang nghiên cứu có chèn lời dẫn của bên thứ ba đi qua đường yêu cầu thật không làm tăng quyền công cụ.",
    "Phản hồi lỗi, vết và nhật ký không chứa bí mật (chuỗi kết nối, mật khẩu, token) hay dữ liệu của tenant khác.",
    "Phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context` của PostgreSQL: khối sai digest, thiếu trường, thừa khóa (ghi chú khi rà điều lệ ở mục 12 của sổ).",
]
count = {FULL: sum(1 for _, cover, _, _ in ROWS if cover == FULL), PART: sum(1 for _, cover, _, _ in ROWS if cover == PART), NONE: sum(1 for _, cover, _, _ in ROWS if cover == NONE)}
c.fact(count=count)
for _, cover, tests, _ in ROWS:
    assert cover in (FULL, PART, NONE)
    for f, name, _ in tests:
        assert name in TESTS.get(f, []), (f, name)
N.update(c.fact(missing=len(MISSING), rows=len(ROWS), cited=sum(len(tests) for _, _, tests, _ in ROWS)))
c.fact(numbers=list(range(1, len(ROWS) + 1)), paths=sorted({f for _, _, tests, _ in ROWS for f, _, _ in tests}), missing_numbers=list(range(1, len(MISSING) + 1)))

# --- the matrix document ---------------------------------------------------------------------------------------------------
lines = ["# AMC · Ma trận phép thử âm bắt buộc ↔ phép thử hiện có", "",
         f"Lập ở lượt định kỳ {at} ngày {T['today']} cho hạng mục AD-04 (M3 «bảo mật bắt buộc»). Danh sách yêu cầu lấy nguyên văn từ [`SECURITY_AND_GA_BLOCKERS.md`](SECURITY_AND_GA_BLOCKERS.md), "
         f"mục «Mandatory negative tests to add» (tám dòng tính từ dòng {N['first_line']} của tệp đó). Đây là đối chiếu tài liệu, không phải đánh giá bảo mật độc lập và không thay thế nó.", "",
         "Cách làm: script liệt kê mọi hàm `test_*` dưới `tests/`; với mỗi dòng yêu cầu, tìm ứng viên theo tên hàm và tên tệp, rồi đọc phần đầu và các câu khẳng định của phép thử then chốt. "
         "Mức phủ có ba giá trị: «có» là đã có phép thử trực tiếp cho trường hợp chính (có thể còn thiếu một trường hợp con, ghi ở cột cuối); «một phần» là mới có ở một số điểm cuối hoặc chỉ có phép thử lân cận; «chưa có» là không thấy phép thử nào. "
         "Dòng ghi «xếp theo tên hàm» chưa được đọc thân hàm trong lượt này. Bộ phép thử không được chạy lại ở lượt này; sàn của bộ mặc định ghi ở sổ điều hành.", "",
         f"Kho phép thử lúc lập: {N['files']} tệp có hàm phép thử, {N['functions']} hàm (`$W/evidence/AD-04/inventory.json`). Mức phủ: «có» {count[FULL]} dòng, «một phần» {count[PART]} dòng, «chưa có» {count[NONE]} dòng; {N['cited']} phép thử được dẫn đến.", "",
         "| Dòng | Yêu cầu (nguyên văn) | Phép thử hiện có trong repo | Mức phủ | Còn thiếu |", "|---|---|---|---|---|"]
for n, cover, tests, gap in ROWS:
    shown = "<br>".join(f"`{f}::{name}` ({note})" for f, name, note in tests) or "Không có"
    lines.append(f"| {n} | {REQ[n - 1]} | {shown} | {cover} | {gap} |")
lines += ["", "## Dòng thiếu, xếp cho AD-05", ""]
lines += [f"{i}. {text}" for i, text in enumerate(MISSING, 1)]
lines += ["", "## Kiểm lại", "",
          "Mỗi `tệp::hàm` ở trên do script đối chiếu với mã nguồn lúc lập; để kiểm lại sau khi mã đổi: liệt kê lại các hàm `test_*` của tệp được dẫn và tìm tên hàm. "
          "Khi AD-05 thêm phép thử thì cập nhật ma trận ở đây, ghi thêm dòng mới thay vì sửa dòng cũ, và nêu lượt cùng commit.", ""]
new_doc = [line for line in lines]
problems = [(n, issue) for n, line in enumerate(new_doc) for issue in c._check(line)]

# --- ledger ---------------------------------------------------------------------------------------------------------------
criteria = [f"**Tiêu chí của M3 (ghi ở lượt {at} ngày {T['today']}, trước khi bắt đầu hạng mục đầu tiên; không đổi tiêu chí đã có ở trên).** M3 đạt khi: (1) ma trận tám phép thử âm bắt buộc ↔ phép thử hiện có nằm trong repo, mọi phép thử dẫn đến đều có thật, dòng thiếu được nêu (AD-04); "
           f"(2) mỗi dòng thiếu ở tài liệu ma trận có phép thử chạy được trên SQLite và PostgreSQL lab, hoặc lý do ghi rõ vì sao một nhánh không áp dụng (AD-05); (3) lỗi lộ ra khi viết phép thử được sửa ngay hoặc ghi ở mục 11 kèm mức độ; (4) phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context` có mặt; "
           "(5) không phép thử âm nào bị xóa hay nới để bộ test xanh, và số đạt của bộ mặc định không thấp hơn sàn. Mức tối đa: L3 trong lab. Khi đóng M3: báo cáo ở lưu trữ phần A nêu dòng nào còn thiếu và vì sao.",
           "",
           f"- AD-04: đối chiếu tám phép thử âm bắt buộc với phép thử hiện có; ma trận phép thử → test, dòng thiếu được nêu. Đạt ở lượt định kỳ {at} ngày {T['today']}, mức {T['level']}: [`AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`](AMC-SECURITY-NEGATIVE-TEST-MATRIX.md); «có» {count[FULL]} dòng, «một phần» {count[PART]} dòng, «chưa có» {count[NONE]} dòng; {N['missing']} dòng thiếu xếp cho AD-05; chi tiết ở lưu trữ phần E."]
c.after("Sau M2: M3", criteria)
c.tail("| AD-04 |", "Ma trận phép thử → test, dòng thiếu được nêu | OPEN", f"Ma trận phép thử → test, dòng thiếu được nêu. Lượt {at} ngày {T['today']}: `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`; «có» {count[FULL]} dòng, «một phần» {count[PART]}, «chưa có» {count[NONE]}; {N['missing']} dòng thiếu xếp cho AD-05 | DONE")
kept = c.rows[c._line("| Việc kế |")]
kept = kept[kept.index("Kế thừa:"):].rstrip()[:-1].rstrip()
c.replace("| Hạng mục đang làm |", f"| Hạng mục đang làm | Không có hạng mục đang làm. `AD-04` đóng ở mức {T['level']} ở lượt {at}. Lượt kế: mở phiếu 15 trường cho `AD-05` ở mục 8 rồi làm theo thứ tự dòng thiếu của `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.replace("| Việc kế |", f"| Việc kế | `AD-05` (viết phép thử âm còn thiếu theo ma trận), mỗi lượt một nhóm dòng: (1) Mở phiếu 15 trường ở mục 8, ghi nhóm dòng sẽ làm và ngân sách thời gian. (2) Viết phép thử đỏ trước với mã hiện tại ở nơi lỗi có thật; lỗi lộ ra thì sửa tối thiểu hoặc ghi ở mục 11 kèm mức độ. (3) Mỗi dòng có phép thử trên SQLite và PostgreSQL lab; sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py append` trước các phép thử phụ thuộc adapter. (4) ruff, phép thử nhắm tới, bộ mặc định: 0 lỗi, số đạt không dưới sàn. (5) Cập nhật ma trận bằng dòng mới. "
         f"Chờ chủ dự án: XD-02 (chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51 và AD-35 (hai brief, cách đọc câu cổng). {kept} |")
c.replace("| Lượt trước |", f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: mở M3 «bảo mật bắt buộc» bằng `AD-04`, không gọi mô hình ({calls['before']} trước, {calls['after']} sau), không đổi mã, không chạy lại bộ test. Ghi tiêu chí M3 vào mục 9. "
         f"Đối chiếu tám phép thử âm bắt buộc (`docs/SECURITY_AND_GA_BLOCKERS.md`) với {N['functions']} hàm phép thử trong {N['files']} tệp: «có» {count[FULL]} dòng, «một phần» {count[PART]} dòng, «chưa có» {count[NONE]} dòng (dòng 5 về webhook và dòng 8 về bí mật trong phản hồi lỗi, vết, nhật ký); dòng 6 thiếu trường hợp tenant bị tạm ngưng. {N['cited']} phép thử được dẫn đến trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, tất cả do script kiểm là có thật; {N['missing']} dòng thiếu xếp cho AD-05. "
         f"`AD-04` đóng ở mức {T['level']}. Đã đọc các câu khẳng định của năm phép thử then chốt; các phép thử ghi «xếp theo tên hàm» chưa đọc thân hàm |")
c.replace("| Lịch |", f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {T['today']} lúc {app['checked']}). Ứng dụng báo `enabled` {app['enabled']}, trạng thái `{app['status']}`. Hai mươi lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau bốn lượt có tiến triển nữa |")
c.swap("| Sàn test |", "các lượt từ 23:01 ngày 11/12/2026 đến 00:10 ngày 12/12/2026 không đổi mã nên không chạy lại", f"các lượt từ 23:01 ngày 11/12/2026 đến {at} ngày {T['today']} không đổi mã nên không chạy lại")
c.swap("| Sàn test |", "từ đó đến lượt 00:10 ngày 12/12/2026 không lượt nào", f"từ đó đến lượt {at} ngày {T['today']} không lượt nào")
checkpoint = next(line for line in flat(c.ledger).split("\n") if line.startswith("**Checkpoint cho lượt kế (ghi lúc "))
kept_tail = checkpoint[checkpoint.index("Điều kiện cần kiểm đầu lượt:"):-1].rstrip() if False else checkpoint[checkpoint.index("Điều kiện cần kiểm đầu lượt:"):].rstrip()
c.replace("**Checkpoint cho lượt kế (ghi lúc ", f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Việc ưu tiên: `AD-05` theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Bắt đầu bằng: dòng «Việc kế», tài liệu `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (cột «Còn thiếu» và danh sách dòng thiếu), dòng `AD-05` ở mục 7, tiêu chí M3 ở mục 9, phép thử đã có ở các tệp được dẫn trong ma trận. "
         "Việc của lượt: mở phiếu 15 trường cho AD-05, chọn một nhóm dòng thiếu, viết phép thử đỏ trước trên SQLite và PostgreSQL lab, chạy ruff và bộ mặc định. Không gọi mô hình. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. "
         f"Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng `$W/tmp/run_close.py`, không viết script chốt mới. {kept_tail}")
c.counters(20, 20, 0, 5, 4, 20, "Sau một lần review 8; review gần nhất ở đầu lượt 23:42 ngày 11/12/2026")
s11 = c._line("## 11.")
last = max(i for i in range(s11, c._line("## 12.")) if c.rows[i].startswith("| "))
c.rows[last + 1:last + 1] =     [f"| Sáu trong tám dòng yêu cầu phép thử âm bắt buộc chưa được phủ (`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`): dòng 5 (webhook) và dòng 8 (bí mật hoặc dữ liệu tenant khác trong phản hồi lỗi, vết, nhật ký) chưa có phép thử nào; bốn dòng khác chỉ phủ một phần; trường hợp tenant bị tạm ngưng của dòng 6 chưa có phép thử vì sản phẩm chưa có trạng thái này (AD-52) | Một lỗi cô lập hoặc rò bí mật thuộc các dạng này sẽ không bị bộ phép thử bắt; một tenant cần dừng hoạt động thì không có công cụ để dừng | Vòng tự động (AD-05); chủ dự án quyết AD-52 | Mở từ lượt {at} ngày {T['today']} |"]
c.after("| AD-51 |", [f"| AD-52 | 2 · Trạng thái tenant tạm ngưng: mọi thao tác bị từ chối, kèm phép thử fail closed. Yêu cầu 6 của danh sách phép thử âm bắt buộc giả định có trạng thái này, mà mã chưa có (mô hình `Tenant` chỉ có {', '.join('`' + f + '`' for f in TENANT['fields'])}) | Ghi ở lượt {at} ngày {T['today']}. Cần chủ dự án quyết: có thêm trạng thái này không, ai được đặt, thao tác nào bị từ chối. Phương án thay thế: ghi yêu cầu là «chưa áp dụng» cho tới khi có vận hành thuê | OPEN |"])
c.pipe("| Chờ chủ dự án |", f"AD-52 (ghi ở lượt {at}): sản phẩm có cần trạng thái tạm ngưng tenant không. Yêu cầu 6 của danh sách phép thử âm bắt buộc (`docs/SECURITY_AND_GA_BLOCKERS.md`) giả định có trạng thái này, mà mô hình `Tenant` hiện chỉ có {', '.join('`' + f + '`' for f in TENANT['fields'])}; nếu có thì cần quyết ai được đặt và thao tác nào bị từ chối.")
states = {}
for line in c.rows:
    m = re.match(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+) \|$", line)
    if m:
        states[m.group(2)] = states.get(m.group(2), 0) + 1
I = c.fact(items=sum(states.values()), done=states.get("DONE", 0), opened=states.get("OPEN", 0), working=states.get("IN_PROGRESS", 0), blocked=states.get("BLOCKED-OWNER", 0))
assert I["items"] == 53 and I["done"] == 13 and I["opened"] == 37, I
c.replace("| Hạng mục của vòng tự động |", f"| Hạng mục của vòng tự động | {I['items']} hạng mục (AD-00 đến AD-52): DONE {I['done']}, OPEN {I['opened']}, IN_PROGRESS {I['working']}, BLOCKED {I['blocked']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.replace("| Kế tiếp |", "| Kế tiếp | M3: AD-05 (viết phép thử âm còn thiếu theo ma trận, mỗi dòng trên SQLite và PostgreSQL). Chờ chủ dự án: XD-02, AD-49, AD-50, AD-51 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")

# --- archive ---------------------------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {at} | AD-04 | Mở M3: ghi tiêu chí M3 vào mục 9 của sổ. AD-04 đối chiếu tám phép thử âm bắt buộc (`docs/SECURITY_AND_GA_BLOCKERS.md`) với {N['functions']} hàm phép thử trong {N['files']} tệp, bằng script và đọc phần thân phép thử then chốt: «có» {count[FULL]} dòng, «một phần» {count[PART]} dòng, «chưa có» {count[NONE]} dòng; {N['cited']} phép thử dẫn đến; {N['missing']} dòng thiếu xếp cho AD-05. "
          f"Tài liệu `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`; một rủi ro mới ở mục 11. Đóng ở mức {T['level']}: đối chiếu tài liệu, không chạy bộ test, không có tích hợp mới. Không gọi mô hình ({calls['before']} trước, {calls['after']} sau), không đổi mã. | commit của lượt này | Bộ mặc định không chạy lại vì không đổi mã: sàn vẫn 972 thu thập, 635 đạt, 337 bỏ qua trên cây `b10ce4e` | AD-05: viết phép thử âm còn thiếu, bắt đầu bằng dòng 8 và dòng 3 (không phụ thuộc connector, không phụ thuộc quyết định mới) |")
c.decision(f"| 2026-12-12 | M3 được mở bằng AD-04 trong lúc M2 chờ chủ dự án; tiêu chí M3 ghi ở mục 9; ma trận phép thử âm là một tài liệu trong repo; dòng 5 (webhook) đợi bộ nhận webhook đầu tiên | Thứ tự ở mục 9 ghi «sau M2»; phần còn lại của M2 là quyết định của chủ dự án; bảo mật bắt buộc không phụ thuộc quyết định đó. Tài liệu trong repo giúp AD-05 và người tiếp quản đọc được không cần lịch sử hội thoại | Đợi quyết định XD-02 rồi mới làm M3; ghi ma trận trong sổ (sổ đã dài) | "
           "Ma trận xếp theo tên hàm và phần thân đã đọc, nên có thể xếp cao hơn thực tế ở các dòng ghi «xếp theo tên hàm»; dòng 5 không thể có phép thử khi chưa có webhook | Vòng tự động, trong thẩm quyền; chủ dự án có thể bác |")
c.source(f"| 2026-12-12 | Danh sách tám phép thử âm bắt buộc và nơi dự án nói về chúng | `docs/SECURITY_AND_GA_BLOCKERS.md`, mục «Mandatory negative tests to add» (tám dòng tính từ dòng {N['first_line']}); `AGENTS.md` (cô lập tenant và brand, phép thử IDOR trước khi làm chức năng mới); `docs/AMC-MASTER-INSTRUCTIONS.md` (dòng 99: danh sách phép thử âm bắt buộc; dòng 203: bảo mật là 8 phép thử âm bắt buộc) | Cao: văn bản gốc trong repo, đọc bằng script | Tám dòng yêu cầu lấy nguyên văn; kho phép thử lúc đọc: {N['files']} tệp, {N['functions']} hàm | `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`; tiêu chí M3 ở mục 9 |")
c.source(f"| 2026-12-12 | Tham chiếu ngoài về phép thử âm bắt buộc | `docs/GITHUB_RESEARCH_AND_REUSE.md` dẫn tới mô hình đe dọa của Paperclip (GHSA và `SECURITY-THREAT-MODEL.md`); chỉ đọc dòng dẫn trong repo, không mở trang ngoài | Thấp cho việc này: chưa đọc tài liệu gốc trong lượt này | Có một danh sách phép thử âm tham chiếu ngoài nếu cần mở rộng danh sách của dự án | Chưa áp dụng; ghi lại để AD-05 hoặc một hạng mục sau cân nhắc |")
brief = [f"### AD-04 · Đối chiếu tám phép thử âm bắt buộc với phép thử hiện có", "",
         f"Đóng ở lượt định kỳ {at} ngày {T['today']}. Mức đạt: {T['level']} (kiểm kỹ thuật): tài liệu đối chiếu do script lập, mọi phép thử dẫn đến đều có trong mã nguồn lúc lập; không có tích hợp mới nên không ghi L3.", "",
         "Ưu tiên bậc 2, milestone M3 «bảo mật bắt buộc» (mở ở lượt này). Kết quả là đầu vào của AD-05.", "",
         "| Trường | Nội dung |", "|---|---|",
         "| 1. Task ID | AD-04. Khóa lượt lấy với mã `AD-04`. |",
         f"| 2. Background | Tám phép thử âm bắt buộc ở `docs/SECURITY_AND_GA_BLOCKERS.md`. Repo có {N['files']} tệp có hàm phép thử với {N['functions']} hàm `test_*`; chưa có phép thử hoặc tài liệu nào đối chiếu danh sách với thực tế. |",
         "| 3. Business objective | Chủ dự án và người tiếp quản biết dòng nào đã có phép thử, dòng nào chưa, để không tưởng bảo mật đã được kiểm trong khi chưa. |",
         "| 4. Canonical references | `docs/SECURITY_AND_GA_BLOCKERS.md`; `AGENTS.md`; `docs/AMC-MASTER-INSTRUCTIONS.md`; mục 3 và ghi chú khi rà điều lệ ở mục 12 của sổ; `tests/`. |",
         f"| 5. Current baseline commit | `main` tại `{head}` (đầu lượt {started} ngày {T['today']}). |",
         "| 6. Scope | Liệt kê mọi hàm `test_*` dưới `tests/`; với mỗi dòng yêu cầu tìm ứng viên theo tên hàm và tên tệp, đọc phần đầu và các câu khẳng định của phép thử then chốt, xếp mức phủ ba giá trị; nêu dòng thiếu. |",
         "| 7. Non-scope | Không viết phép thử mới (AD-05); không đổi mã; không chạy lại bộ test; không thay đánh giá bảo mật độc lập. |",
         "| 8. Functional requirements | Ma trận tám dòng: yêu cầu nguyên văn, phép thử dẫn đến được, mức phủ, dòng thiếu; mọi `tệp::hàm` liệt kê phải tồn tại. |",
         "| 9. Technical constraints | Chỉ đọc; số đếm lấy bằng script; không gọi mô hình. |",
         f"| 10. Acceptance criteria | Ma trận phép thử → test, dòng thiếu được nêu. Đạt: `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, «có» {count[FULL]} dòng, «một phần» {count[PART]} dòng, «chưa có» {count[NONE]} dòng, {N['missing']} dòng thiếu. |",
         "| 11. Test requirements | Không có phép thử mới; script của lượt tự kiểm các tên hàm dẫn đến. |",
         "| 12. Security requirements | Không in ENVFILE; không dữ liệu cá nhân; tài liệu chỉ chứa tên tệp, tên hàm và mã trạng thái đọc được trong mã phép thử. |",
         "| 13. Documentation requirements | Mục 0, 7, 9, 11, 12 của sổ; lưu trữ A, B, C, E; tài liệu ma trận. |",
         "| 14. Required evidence | `$W/evidence/AD-04/inventory.json`; `$W/tmp/r20_inventory.py`, `$W/tmp/r20.py`. |",
         "| 15. Stop, rollback, handoff | Dừng khi hết thời gian ở trạng thái nhất quán; hoàn nguyên bằng `git checkout` hoặc xóa tệp mới. Bàn giao danh sách dòng thiếu cho AD-05. |", "",
         f"**Kết quả.** Hai dòng đã có phép thử trực tiếp (cô lập khách trong cùng tenant; token thu hồi, ngân sách bằng không, duyệt hết hạn), bốn dòng chỉ phủ một phần, hai dòng chưa có phép thử nào; thiếu thêm trường hợp tenant bị tạm ngưng và việc khách này duyệt thay khách khác. {N['cited']} phép thử được dẫn đến. {N['missing']} dòng thiếu xếp cho AD-05.", "",
         "**Thách thức dành cho người phản biện.** (1) Hầu hết phép thử được xếp theo tên hàm; một tên có thể hứa nhiều hơn cái phép thử khẳng định. (2) «Chưa có» nghĩa là không thấy qua từ khóa và tên tệp; có thể có phép thử nằm ở tên không gợi ý. (3) Mức phủ do cùng một phiên tự xếp, chưa có người đọc độc lập. (4) Bộ phép thử không được chạy lại ở lượt này, nên «có» nghĩa là «có trong mã nguồn», không phải «đang xanh» ở cây hiện tại. (5) Dòng 5 không thể có phép thử khi sản phẩm chưa có bộ nhận webhook; việc hoãn nó là chấp nhận rủi ro đã ghi ở mục 11.", ""]
e = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
c.arows[e:e] = brief

print("matrix doc lines", len(new_doc), "problems", len(problems))
if c.dry:
    (W / "tmp" / "r20_matrix_preview.md").write_text("\n".join(new_doc), encoding="utf-8")
for n, issue in problems:
    print("  ", n, issue)
if not c.dry:
    assert not problems, "fix the matrix document first"
outcome = c.write()
if outcome == "written":
    (REPO / MATRIX).write_bytes(("\r\n".join(new_doc) + "\r\n").encode("utf-8"))
    print("matrix written")
