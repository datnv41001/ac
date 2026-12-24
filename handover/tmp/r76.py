"""Run 76: open AD-56 (the first webhook receiver in the sandbox) with its sheet of fifteen fields in ledger section 8 BEFORE any code,
write the design decisions to archive part B, the sources to part C, and record the run.
No file under app/, migrations/ or tests/ is touched, so the default suite is not run again (its floor stays the one of tree c483d65).
Usage: r76.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, one  # noqa: E402

PREFIX, PREV, CODE = "AD-56a", "e7d32d0", "AD-56"
EVIDENCE = W / "evidence" / "AD-56"
c = Closing(repo, W, DRY, "r76")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FLOOR_CODE = c.fact(floor_code="c483d65", full_pg_tree="3f627c5", code=CODE, fields=15, hmac="HMAC-SHA256")["floor_code"]
NAMES = c.fact(migration_names=["migrations/webhooks/001_receiver.sql", "migrations/025_c3_writer_protocol.sql", "migrations/026_campaign_sandbox_writer.sql"],
               items_named=["AD-06", "AD-09", "AD-19", "AD-58", "AD-57", "AD-60", "AD-59", "AD-61"], modules=["AIO-11"])["migration_names"]
for name in NAMES[1:]:
    assert (repo / name).exists(), name


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=check).stdout.strip()


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


# --- facts: Git, the lock, the model, the automation, the inventory of the repository ------------------------------------------------
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
c.commits(PREV, {})
HEADFULL = c.fact(head_full=git("rev-parse", "HEAD"))["head_full"]
assert len(HEADFULL) == 40 and HEADFULL.startswith(PREV)
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-19c-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
counted = {}
for folder in ("app", "migrations", "tests", "scripts", "docs"):
    found = git("grep", "-l", "-i", "webhook", "--", folder, check=False).split("\n")  # git grep exits with 1 when nothing matches
    counted[folder] = len([name for name in found if name])
v1 = git("grep", "-n", "-E", '"/v1/', "--", "app", check=False)
INV = c.fact(webhook_files=counted, v1_routes=len(v1.split("\n")) if v1 else 0)
assert counted == {"app": 0, "migrations": 0, "tests": 0, "scripts": 0, "docs": 10} and INV["v1_routes"] == 0, (counted, INV)
spec = (repo / "docs" / "PRODUCT_SPEC_V1.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
DOCS = c.fact(spec_lines=[143, 207, 265, 299, 335], schema=27, widths=[1440, 820, 390], window=5, hours=2, http=404, signal=4, mi_lines=[95, 99],
              ga_lines=[65, 91])
GA, LINES, MI = DOCS["ga_lines"], DOCS["spec_lines"], DOCS["mi_lines"]
assert "webhook" in spec[142].lower() and "webhook_signature" in spec[206] and "POST /v1/webhooks/{provider}" in spec[264] and "webhook signatures" in spec[298] and "do not duplicate posts" in spec[334], "the charter moved"
ga = (repo / "docs" / "SECURITY_AND_GA_BLOCKERS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert "webhook signature checks" in ga[64] and "Failed/replayed webhooks cannot duplicate ad spend, postings, emails or invoices" in ga[90], "the gate document moved"
mi = (repo / "docs" / "AMC-MASTER-INSTRUCTIONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert "Chỉ triển khai một thành phần hạ tầng khi có nhu cầu thật" in mi[94] and "quản lý secret an toàn" in mi[98] and "xác minh webhook" in mi[98], "the Master Instructions moved"
access = (repo / "app" / "access.py").read_text(encoding="utf-8")
assert all(name in access for name in ("amc.sandbox_protocol", "amc.delivery_protocol", "amc.product_guide_protocol"))
frozen = (repo / "scripts" / "auto_runtime_lock.py").read_text(encoding="utf-8")
for name in ("app/main.py", "app/database.py", "migrations/apply.py", "app/access.py", "tests/test_body_identifier_inventory.py"):
    assert f'"{name}"' not in frozen, f"{name} must not be frozen"
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [75, 74, 1, 12, 1, 9], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(8)) == ("9", "10", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), next_review_run=int(sched.group(5)),
           next_r32=int(sched.group(8)), r32_at=sched.group(6), r32_day=sched.group(7), since8=values[4], counters=values)
assert (N["next_review_run"], N["next_r32"]) == (82, 97), N
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 20, 39, 0, 3), (len(items), tally)
WRAPPED = c.fact(wrapped_lines=len((W / "tmp" / "r76-ledger-wrapped.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")))["wrapped_lines"]
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
c.fact(enabled=EN, paused_runs=[RUN - 2, RUN - 1, RUN])
assert any(line.startswith("| Bật lại lịch tự động trên trang Automations |") for line in c.rows), "section 10 must still hold the owner's row about the schedule"
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
MODEL_OLD = "`$W/tmp/r75.py` cho lượt đóng hạng mục tài liệu (phiếu sang lưu trữ phần E),"
MODEL_NEW = f"`$W/tmp/r76.py` cho lượt mở một hạng mục bằng phiếu và quyết định thiết kế mà chưa viết mã, {MODEL_OLD}"

# --- the sheet of AD-56 (ledger section 8), written before any code ---------------------------------------------------------------------
assert not any(line.startswith(f"### {CODE} ") for line in c.rows), "AD-56 already has a sheet"
assert any(line.startswith("### AD-35 ") for line in c.rows), "the sheet of AD-35 must still be in section 8"
SHEET = [
    f"### {CODE} · Bộ nhận webhook đầu tiên trong sandbox, cùng phép thử âm của dòng 5",
    "",
    f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã. Khóa lượt lấy với mã `{CODE}`.",
    "",
    "Ưu tiên bậc 4, phần còn thiếu của M3 sau giai đoạn bốn module trong sandbox. Phụ thuộc: khách, thành viên với vai nội bộ, sự kiện audit, chính sách dòng; mẫu một module có mã là bốn module vừa đóng "
    "(route có mã định danh trong thân được ghim ở bảng kiểm kê, cổng khởi động kiểm bảng phiên bản). Rủi ro: chưa có nhà tích hợp thật nên bộ nhận chỉ được chứng minh với một provider thử; bí mật ký nằm trong bảng của lab nên chưa đạt yêu cầu kho bí mật của production; giữ khóa quá hai giờ khi vừa viết migration vừa viết phép thử.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    f"| 1. Task ID | {CODE}. Mỗi lượt của hạng mục lấy khóa với mã `{CODE}`; nhãn `AD-56a`, `AD-56b` chỉ dùng trong tên log và bằng chứng. Lượt {RUN} (`AD-56a`) mở hạng mục bằng phiếu này và ghi quyết định thiết kế ở lưu trữ phần B; chưa viết mã. |",
    f"| 2. Background | Điều lệ `docs/PRODUCT_SPEC_V1.md` ghi tuyến `POST /v1/webhooks/<provider>` (signature verified) ở dòng {LINES[2]}, mỗi kết nối phải khai báo `webhook_signature` và `idempotency_strategy` (dòng {LINES[1]}), và «repeated webhooks and retries do not duplicate posts, payments or budget mutations» (dòng {LINES[4]}). "
    f"`docs/SECURITY_AND_GA_BLOCKERS.md` dòng {GA[0]} và {GA[1]}: «webhook signature checks and strict event idempotency» và «Failed/replayed webhooks cannot duplicate ad spend, postings, emails or invoices». Master Instructions dòng {MI[0]} chỉ cho triển khai một thành phần hạ tầng khi có nhu cầu thật: nhu cầu ở đây là phép thử âm bắt buộc đó, còn thiếu trong ma trận. "
    f"Kiểm kê ở lượt này trên cây `{PREV}`: 0 tệp dưới `app/`, `migrations/`, `tests/`, `scripts/` nhắc webhook; 0 route dưới `/v1/` (mọi route đã làm nằm dưới `/api/tenants/<tenant_id>/`). Dòng 5 của ma trận ghi «chưa có» và chờ hạng mục này. |",
    "| 3. Business objective | Khi sản phẩm sau này đăng bài, gửi thư, chi ngân sách quảng cáo hay thu tiền qua một nhà cung cấp, nhà cung cấp báo kết quả về bằng webhook. Người vận hành agency cần biết mỗi sự kiện từ bên ngoài được ghi đúng một lần, sự kiện giả mạo bị từ chối, và sự kiện bị gửi lại không làm số tiền, số bài đăng, số thư hay số hóa đơn tăng lên hai lần. "
    "Người tiếp quản cần đọc được sự kiện nào đã nhận, của nhà cung cấp nào, lúc nào, với kết quả gì. Ở sandbox điều này được chứng minh bằng một provider thử; chưa có nhà cung cấp thật, chưa có giá trị cho người dùng thật. |",
    f"| 4. Canonical references | `docs/PRODUCT_SPEC_V1.md`: dòng {LINES[0]} (AIO-11: cron/webhook triggers), dòng {LINES[1]} (khai báo `webhook_signature`, `idempotency_strategy` của từng kết nối), dòng {LINES[2]} (tuyến `POST /v1/webhooks/<provider>`), dòng {LINES[3]} (Integration: token vault (KMS), webhook signatures, reconciliation), dòng {LINES[4]} (độ tin cậy của quy trình); "
    f"`docs/SECURITY_AND_GA_BLOCKERS.md` dòng {GA[0]} và {GA[1]}; `docs/AMC-MASTER-INSTRUCTIONS.md` dòng {MI[0]} và {MI[1]} (phần E: hạ tầng chỉ khi có nhu cầu thật; quản lý secret an toàn; xác minh webhook); `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` dòng 5; mục 9 của sổ; bốn phiếu đã đóng ở lưu trữ phần E (AD-06 đến AD-09) kèm «Kết quả» và «Thách thức dành cho người phản biện»; `docs/PR16-ONBOARDING.md` (mẫu cấu trúc tài liệu của một module). |",
    f"| 5. Current baseline commit | `main` tại `{HEADFULL}` (đầu lượt {LOCK} ngày {DAY}); sàn bộ mặc định đo trên cây `{FLOOR_CODE}`, bộ đầy đủ có PostgreSQL đo lần cuối trên cây `3f627c5` (số đo ở dòng «Bộ đầy đủ có PostgreSQL»). |",
    "| 6. Scope | (1) Dữ liệu: dòng migration riêng của module (`migrations/webhooks/`) có bảng phiên bản riêng, cài bởi `migrations/apply.py` và kiểm ở cổng khởi động: bảng điểm nhận của tenant (nhà cung cấp, dấu của bí mật ký, người lập, giờ thu hồi); bảng sự kiện nhận (chỉ nhận thêm: mã sự kiện của nhà cung cấp, loại, digest của thân, kết quả xử lý lần đầu); và một bảng sổ ghi hiệu ứng (chi tiêu quảng cáo, đăng bài, thư, hóa đơn) có khóa duy nhất theo sự kiện, để cùng một sự kiện không thể có hai dòng ở cấp cơ sở dữ liệu; RLS trên PostgreSQL. "
    "(2) Bộ nhận: một route nhận sự kiện có chữ ký của một provider thử (không nối nền tảng thật, không gọi mạng): xác minh chữ ký, từ chối chữ ký sai và dấu giờ quá hạn, gửi lại cùng sự kiện trả về kết quả của lần đầu. (3) API quản lý cho nhân viên: lập điểm nhận (bí mật ký hiện đúng một lần), đọc danh sách điểm nhận và sự kiện, thu hồi điểm nhận; mỗi thao tác ghi có một sự kiện audit. "
    "(4) Phép thử: chuỗi nghiệm thu, phép thử âm của dòng 5, cô lập tenant ở API và ở SQL thô, audit, cổng khởi động, kiểm kê mã định danh. (5) Giao diện cho đúng người nhận (lượt sau). (6) Tài liệu của module và dòng mới của ma trận. Phần làm của từng lượt ghi ở trường 10 và trường 15. |",
    "| 7. Non-scope | Không nối nhà cung cấp thật, không gọi mạng, không gọi mô hình. Không làm hàng đợi, thử lại, backoff hay DLQ của AIO-11; không phát hành adapter hay manifest mới (nguồn đóng băng ở mục 6); không làm kho bí mật hay KMS (production: chủ dự án quyết; mục 10 đã có dòng «Triển khai production: KMS, TLS, sao lưu, giám sát»). "
    "Không xử lý sự kiện thành việc của sản phẩm (ví dụ đổi trạng thái một chiến dịch hay một thuê bao): sổ ghi hiệu ứng chỉ chứng minh «không nhân đôi»; nối vào module khác lập hạng mục riêng khi có nhà cung cấp thật. Không sửa mã của bốn module đã đóng; không đổi nguồn đóng băng ở mục 6. |",
    "| 8. Functional requirements | Một điểm nhận thuộc một tenant và một nhà cung cấp; chỉ chủ agency (`owner`) lập và thu hồi; bí mật ký chỉ hiện ở lần lập, không có trong phản hồi, nhật ký hay diff. Sự kiện gửi tới route của nhà cung cấp gồm thân JSON và ba đầu đề: mã điểm nhận, dấu giờ, chữ ký HMAC-SHA256 tính trên «dấu giờ.chân JSON thô» bằng bí mật của điểm nhận. "
    "Yêu cầu thiếu đầu đề, có dấu giờ lệch quá năm phút, có chữ ký sai, gửi tới điểm nhận đã thu hồi hay điểm nhận không thuộc nhà cung cấp đó đều bị từ chối và không ghi gì, với cùng một mã trả về để không hé lộ điểm nhận nào đang tồn tại. Yêu cầu hợp lệ ghi đúng một dòng sự kiện và đúng một dòng sổ ghi cho loại của sự kiện (`spend` là chi tiêu quảng cáo, `post` là đăng bài, `mail` là thư, `invoice` là hóa đơn). "
    "Cùng mã sự kiện của nhà cung cấp gửi lại với cùng digest trả về kết quả của lần đầu và không thêm dòng; cùng mã sự kiện mà digest khác bị từ chối và không ghi gì. Thân phải có mã sự kiện, loại và các trường của loại; thiếu hoặc sai kiểu thì từ chối. Nhân viên của tenant đọc được điểm nhận và sự kiện của tenant mình; người của tenant khác và người liên hệ của khách nhận 404 như một mã không tồn tại. |",
    "| 9. Technical constraints | Dòng migration riêng có bảng phiên bản `amc_acl.webhook_versions` (mức 1), cài bởi `migrations/apply.py` và kiểm ở cổng khởi động (`migrations/webhooks_contract.py`); số lược đồ 27 giữ nguyên. Route nhận sự kiện không có phiên người dùng: quyền ghi vào bảng của module đi qua một cài đặt giao dịch riêng của module (cách đã có: `amc.sandbox_protocol`, `amc.delivery_protocol`, `amc.product_guide_protocol` trong `app/access.py`), không mượn danh một thành viên; chính sách dòng của bảng sự kiện chỉ nhận dòng đúng tenant và đúng điểm nhận của cài đặt đó. "
    "Tên cài đặt, số hiệu và số chính sách chốt ở lượt viết migration, sau khi đọc chính sách của các bảng dùng cài đặt giao dịch. Route lập điểm nhận nhận mã định danh trong thân (nếu có) thì được ghim ở bảng kiểm kê (`tests/test_body_identifier_inventory.py`). Đổi tệp dưới `app/` hay `migrations/`: chạy `auto_runtime_lock.py check` rồi `append --reason`, ghi fingerprint trước khi chạy migrate của lab; mở ghi chú vận hành về bảng mới trước khi viết mã; chạy phép thử kiểm kê riêng. Chỉ dùng dữ liệu thử tổng hợp; không in ENVFILE; không ghi bí mật vào log. |",
    "| 10. Acceptance criteria | Một phép thử đi hết tín hiệu nghiệm thu, đạt trên SQLite và PostgreSQL lab: chủ agency lập điểm nhận cho provider thử → nhà cung cấp gửi bốn sự kiện có chữ ký đúng (chi tiêu quảng cáo, đăng bài, thư, hóa đơn) → sổ ghi có đúng bốn dòng → cùng bốn sự kiện được gửi lại ba lần → vẫn đúng bốn dòng và mỗi lần trả về kết quả của lần đầu → sự kiện mới gửi với chữ ký sai, với dấu giờ quá hạn, tới điểm nhận đã thu hồi, và mã sự kiện cũ với digest khác → đều bị từ chối, sổ ghi và bảng sự kiện không đổi → sự kiện ký đúng bí mật của điểm nhận tenant này nhưng nêu mã điểm nhận của tenant khác → bị từ chối. "
    "Phép thử âm: ở cấp SQL thô, một phiên không có cài đặt giao dịch của bộ nhận không chèn được dòng sự kiện hay dòng sổ ghi; dòng sổ ghi có khóa duy nhất theo sự kiện nên chèn lần hai thất bại. Mỗi thao tác ghi của nhân viên có một sự kiện audit (có phép thử; tắt ghi audit trong bộ nhớ thì đỏ). Cổng khởi động từ chối dòng migration cài dở (có phép thử). "
    "Giao diện cho đúng người nhận đạt ở 1440 px, 820 px và 390 px, sáng và tối, đi hết bằng bàn phím (lượt sau). Dòng 5 của ma trận có phép thử mới, ghi ở ma trận. Ruff đạt; bộ mặc định không dưới sàn; fingerprint mới được ghi. Tài liệu của module ghi mức L đã đạt và phần chưa làm. Đóng khi đủ các tiêu chí trên; mức tối đa L3 trong lab. Phần làm của từng lượt ghi thêm ở cuối trường này. |",
    "| 11. Test requirements | `tests/test_webhooks.py`: phép thử dùng fixture có hai nhánh; nhánh PostgreSQL lab bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, nên số bỏ qua của bộ mặc định tăng thêm một cho mỗi hàm dùng fixture này; đo riêng trên lab với `AMC_TEST_PG=1`. Phép thử kiểm kê mã định danh chạy riêng sau khi thêm route. "
    "Trước khi sửa mã ở lượt mở: nếu HEAD hay cây sạch khác commit của sàn thì chạy bộ mặc định trước. Ruff trên bốn thư mục `app`, `tests`, `migrations`, `scripts`. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    "| 12. Security requirements | So sánh chữ ký bằng hàm so sánh thời gian không đổi; digest của thân tính trên byte thô. Bí mật ký không ra khỏi lần lập: không có trong phản hồi, nhật ký, ảnh hay diff; có phép thử soi phản hồi và nhật ký. Thân sự kiện là dữ liệu từ bên ngoài: không được điều khiển công cụ, không được đổi chính sách, role hay ngân sách; chỉ được đọc thành dữ liệu có kiểu. "
    "Yêu cầu không hợp lệ không tiết lộ điểm nhận nào đang tồn tại. Không vì viết module mà nới hay xóa phép thử âm. Lỗi bảo mật nghiêm trọng phát hiện thì ghi ngay ở mục 11, lập hạng mục và ưu tiên trước phần còn lại của hạng mục. |",
    "| 13. Documentation requirements | mục 0, mục 7, mục 8 (phiếu này), mục 11, mục 12 khi áp dụng; lưu trữ phần A (dòng lượt), phần B (quyết định thiết kế), phần C (nguồn), phần D (số đo); tài liệu của module `docs/WEBHOOK-RECEIVER.md` (viết ở lượt có mã, theo cấu trúc của `docs/PR16-ONBOARDING.md`); `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (dòng mới cho dòng 5). |",
    f"| 14. Required evidence | `$W/evidence/{CODE}/`; `$W/logs/AD-56a-*` (không kể tệp chứa token); script `$W/tmp/r76_rows.py` (nguồn nghiên cứu) và `$W/tmp/r76.py` (phiếu và ghi sổ); số đo và công cụ của các lượt sau ghi thêm ở cuối trường này. |",
    "| 15. Stop, rollback, handoff | Dừng phần đang làm khi sắp quá hai giờ giữ khóa: commit phần đã xanh, ghi phần dở ở trường này, để IN_PROGRESS. Hoàn nguyên bằng `git checkout`. Chờ chủ dự án, không chặn phần sandbox: kho bí mật (KMS, vault) cho chữ ký của nhà cung cấp thật (mục 10 đã có dòng «Triển khai production: KMS, TLS, sao lưu, giám sát»); nhà cung cấp và nhà cung cấp thanh toán thật (mục 10). "
    f"Bàn giao từ lượt mở: lượt kế lấy khóa bằng mã `{CODE}` và viết mã theo quyết định ở lưu trữ phần B: phép thử cháy trước, rồi migration, bộ nhận và API quản lý; mở ghi chú vận hành về bảng mới trước khi viết mã. |",
]
assert len(SHEET) == 23 and SHEET[6] == "| Trường | Nội dung |" and SHEET[22].startswith("| 15. Stop, rollback, handoff |"), (len(SHEET), SHEET[6], SHEET[22][:40])
assert [line[2:line.index(".")].strip() for line in SHEET[8:]] == [str(n) for n in range(1, 16)]
assert all("{" not in line and "}" not in line for line in SHEET)
c.add_brief(SHEET + [""])
h = c._line(f"### {CODE} · ")
assert c.rows[h - 1] == "" and c.rows[h + 23] == "" and c.rows[h + 24].startswith("## 9. Milestone hiện tại và tiêu chí"), (c.rows[h - 1][:40], c.rows[h + 25][:40])
assert c.rows[h - 2].startswith("| 15. Stop, rollback, handoff |"), "the new sheet must follow the sheet of AD-35"

# --- archive: journal, decisions, sources ---------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-13, {LOCK} đến {AT} | {CODE} | Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã (trước commit này không tệp nào dưới `app/`, `migrations/`, `tests/` nhắc webhook: {INV['webhook_files']['app']}, {INV['webhook_files']['migrations']}, {INV['webhook_files']['tests']} tệp; 0 route dưới `/v1/`). "
    f"Nghiên cứu: điều lệ (`docs/PRODUCT_SPEC_V1.md` dòng {LINES[0]}, {LINES[1]}, {LINES[2]}, {LINES[3]}, {LINES[4]}), tài liệu cổng (`docs/SECURITY_AND_GA_BLOCKERS.md` dòng {GA[0]} và {GA[1]}), Master Instructions dòng {MI[0]} và {MI[1]}, cách cho phép ghi không qua người dùng đã có trong `app/access.py` (các cài đặt giao dịch theo giao dịch). "
    "Sáu quyết định thiết kế ở lưu trữ phần B: route `POST /api/webhooks/<provider>` với mã điểm nhận trong đầu đề; chữ ký HMAC-SHA256 trên «dấu giờ.chân JSON thô», so sánh thời gian không đổi, dấu giờ quá năm phút bị từ chối; idempotency bằng khóa duy nhất (điểm nhận, mã sự kiện) và sổ ghi hiệu ứng có khóa duy nhất theo sự kiện; quyền ghi của bộ nhận đi qua một cài đặt giao dịch riêng, không mượn danh thành viên; bí mật ký lưu trong bảng của lab và kho bí mật cho production chờ chủ dự án (mục 10, dòng «Triển khai production: KMS, TLS, sao lưu, giám sát»); bốn loại hiệu ứng (chi tiêu quảng cáo, đăng bài, thư, hóa đơn), không đổi trạng thái module nào khác. "
    f"Ba nguồn ở lưu trữ phần C. Chưa viết mã, không chạy test (lượt này không đổi mã; sàn vẫn là số đo trên cây `{FLOOR_CODE}`). Ứng dụng vẫn báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ ba liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt trước nhả khóa). "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng có nội dung), phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt trước và đọc lại từng dòng mình sửa. | commit sổ, lưu trữ của lượt này | không chạy test trong lượt này (không đổi mã); `$W/logs/{PREFIX}-*` (không kể tệp chứa token) | Lượt {N['next_run']}: lấy khóa bằng mã `{CODE}` và viết mã theo quyết định ở phần B (phép thử cháy trước, migration, bộ nhận, API quản lý) |")
DECISIONS = [
    f"| {DAY} | Sổ ghi hiệu ứng bốn loại (`spend` là chi tiêu quảng cáo, `post` là đăng bài, `mail` là thư, `invoice` là hóa đơn) có khóa duy nhất theo sự kiện; không đổi trạng thái module nào khác | Dòng 5 nêu chi tiêu quảng cáo, đăng bài, thư, hóa đơn; chưa có nhà cung cấp thật nên chưa có gì để đổi trạng thái; sổ ghi chứng minh «không nhân đôi» bằng số dòng và tổng tiền đọc được | Nối ngay vào công việc, chiến dịch hay thuê bao (chưa có nhà cung cấp thật; mỗi nối là một quyết định nghiệp vụ riêng); không có sổ ghi, chỉ ghi sự kiện thô (không có gì để đo «không nhân đôi») | Sổ ghi chỉ chứng minh cơ chế, chưa phải giá trị cho người dùng; các loại sự kiện của nhà cung cấp thật cần mở danh mục loại | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |",
    f"| {DAY} | Bí mật ký của điểm nhận lưu trong bảng của module trong lab, chỉ hiện một lần khi lập; kho bí mật cho production chờ chủ dự án (mục 10, dòng «Triển khai production: KMS, TLS, sao lưu, giám sát») | Xác minh HMAC cần chính bí mật; điều lệ ghi token vault (KMS), chưa có ở sandbox và là chi tiêu do chủ dự án quyết; ở lab, vai cơ sở dữ liệu của ứng dụng đọc được bảng này | Lưu mã băm của bí mật (không xác minh HMAC được); mã hóa bằng một khóa trong ENVFILE (khóa vẫn ở cùng máy, không hơn gì một cột thường, và trộn bí mật vào tệp môi trường) | Ai đọc được cơ sở dữ liệu của lab đọc được bí mật; trước khi nối nhà cung cấp thật phải có kho bí mật | Vòng tự động cho sandbox; chủ dự án cho production |",
    f"| {DAY} | Quyền ghi của bộ nhận ở cơ sở dữ liệu đi qua một cài đặt giao dịch riêng của module (cách đã có: `amc.sandbox_protocol`, `amc.delivery_protocol`), không mượn danh một thành viên | Route nhận sự kiện không có phiên người dùng; chính sách dòng hiện có đòi `authenticated_actor()`; mượn danh một thành viên là giả actor và cho sự kiện từ bên ngoài mang quyền của một người | Thêm một người dùng hệ thống vào membership (một tài khoản có thể đăng nhập, phải được quản lý); bảng không RLS (né mô hình cô lập) | Tên cài đặt, số hiệu và chính sách chốt ở lượt viết migration sau khi đọc chính sách của các bảng dùng cài đặt giao dịch; một chính sách không buộc `tenant_id` bằng cài đặt sẽ cho ghi chéo tenant | Vòng tự động |",
    f"| {DAY} | Idempotency nghiêm ngặt: khóa duy nhất (điểm nhận, mã sự kiện của nhà cung cấp); lần đầu ghi một dòng sự kiện và một dòng sổ ghi; gửi lại với cùng digest trả về kết quả lần đầu; cùng mã mà digest khác bị từ chối; sổ ghi có khóa duy nhất theo sự kiện ở cấp cơ sở dữ liệu | Điều lệ: «repeated webhooks and retries do not duplicate posts, payments or budget mutations»; dòng 5 của ma trận; nhà cung cấp gửi lại sau vài phút nên chỉ chặn theo thời gian là không đủ; lớp ứng dụng có thể dừng giữa chừng nên cơ sở dữ liệu phải tự giữ | Chỉ chặn theo dấu giờ (thử lại hợp lệ bị mất); khử trùng theo digest của thân (hai sự kiện khác nhau cùng nội dung bị gộp); bảng không RLS | Sự kiện hợp lệ nhưng thân sai kiểu bị từ chối và không có hàng đợi thử lại (ngoài phạm vi); độ rộng của cột mã sự kiện phải theo giá trị dài nhất của nhà cung cấp thật khi nối | Vòng tự động |",
    f"| {DAY} | Chữ ký của sự kiện: HMAC-SHA256 trên «dấu giờ.chân JSON thô» bằng bí mật của điểm nhận; so sánh thời gian không đổi; dấu giờ lệch quá năm phút bị từ chối | Điều lệ đòi signature verified và mỗi kết nối khai báo `webhook_signature`; ở sandbox chỉ có provider thử nên một khóa đối xứng do AMC phát là đủ để chứng minh từ chối chữ ký sai, sai điểm nhận và dấu giờ quá hạn; digest tính trên byte thô để chữ ký không phụ thuộc cách đọc thân | Chữ ký bất đối xứng (cần quản lý khóa theo nhà cung cấp thật: chưa có); digest không khóa (ai cũng giả được); chỉ ghi nhận mà không kiểm chữ ký | Một khóa cho mọi tenant sẽ để tenant này giả sự kiện của tenant kia: mỗi điểm nhận một bí mật riêng; cửa sổ năm phút phải khớp độ trễ của nhà cung cấp thật khi nối | Vòng tự động |",
    f"| {DAY} | Bộ nhận webhook trong sandbox đặt tại `POST /api/webhooks/<provider>`; điểm nhận nêu trong một đầu đề, không trong đường dẫn | Điều lệ ghi `POST /v1/webhooks/<provider>` (dòng {LINES[2]}) nhưng 0 route nào của sản phẩm nằm dưới `/v1/`: mọi route đã làm nằm dưới `/api/tenants/<tenant_id>/`; giữ hình dạng của điều lệ (nhà cung cấp trong đường dẫn, không có tenant trong đường dẫn) và prefix mà mã đang dùng; mã điểm nhận trong đường dẫn sẽ nằm trong nhật ký của máy chủ | `/v1/webhooks/<provider>` đúng từng chữ (tạo họ API thứ hai trong khi cả sản phẩm còn ở họ khác); `/api/tenants/<tenant_id>/webhooks/<endpoint_id>` (hé lộ tenant và mã điểm nhận trong đường dẫn và trong nhật ký) | Khi sản phẩm chuyển sang họ `/v1/`, bộ nhận phải chuyển theo; đổi prefix là thay đổi nhỏ nhưng phải ghi ở ma trận và tài liệu của module | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |",
]
for row in DECISIONS:
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.decision(row)
SOURCES = [
    f"| {DAY} | Cách cho phép ghi không qua người dùng | `app/access.py` (`_CONTEXT`, `_WORKER`), `migrations/025_c3_writer_protocol.sql`, `migrations/026_campaign_sandbox_writer.sql` | Mã hiện có trong repo; đọc phần đầu ở lượt này | Sản phẩm đã có cài đặt giao dịch theo từng giao dịch (`amc.sandbox_protocol`, `amc.delivery_protocol`, `amc.product_guide_protocol`) mà chính sách dòng kiểm; bộ nhận dùng cùng một cách | Quyết định về quyền ghi ở phần B; chi tiết ở lượt viết migration |",
    f"| {DAY} | Kiểm kê webhook trong repo | `git grep -i webhook` trên `app`, `migrations`, `tests`, `scripts`, `docs` ở cây `{PREV}` | Đo bằng lệnh trong lượt này (script ghi số vào phiếu) | {INV['webhook_files']['app']}, {INV['webhook_files']['migrations']}, {INV['webhook_files']['tests']}, {INV['webhook_files']['scripts']} tệp mã và phép thử nhắc webhook; {INV['webhook_files']['docs']} tài liệu nhắc; 0 route dưới `/v1/` | Không có gì để tái dùng; AD-56 là một module mới |",
    f"| {DAY} | Tuyến webhook, chữ ký, idempotency, độ tin cậy của quy trình | `docs/PRODUCT_SPEC_V1.md` dòng {LINES[0]}, {LINES[1]}, {LINES[2]}, {LINES[3]}, {LINES[4]}; `docs/SECURITY_AND_GA_BLOCKERS.md` dòng {GA[0]}, {GA[1]}; `docs/AMC-MASTER-INSTRUCTIONS.md` dòng {MI[0]}, {MI[1]} | Văn bản điều lệ và tài liệu cổng trong repo, do chủ dự án giữ; đọc nguyên văn ở lượt này | Tuyến `POST /v1/webhooks/<provider>` phải xác minh chữ ký; mỗi kết nối khai báo `webhook_signature` và `idempotency_strategy`; webhook lặp lại không nhân đôi bài đăng, thanh toán hay thay đổi ngân sách; quản lý secret an toàn | Hạng mục AD-56; sáu quyết định thiết kế ở phần B |",
]
for row in SOURCES:
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.source(row)
one(c.rows, "| Triển khai production: KMS, TLS, sao lưu, giám sát |")  # the owner's row that already holds the production KMS decision

# --- the ledger: sections 7, 11, 0 --------------------------------------------------------------------------------------------------------
i = c._line(f"| {CODE} |")
row56 = c.rows[i]
assert row56.endswith("| OPEN |"), row56[-60:]
trust_text(row56)
stem = row56[:-len("| OPEN |")].rstrip()
assert "webhook" in stem and "OPEN" not in stem
c.rows[i] = stem + f". Mở bằng phiếu 15 trường ở mục 8 ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã; quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |"
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 20, 38, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
# The secret store for production is the owner's decision; section 10 already holds the row about production KMS and is kept as a whole, so the new risk row only points at it.
T06 = "| T-06 · Trong bốn module chưa có phép thử cho thân phản hồi lỗi"
assert not c.rows[c._line(T06) + 1].startswith("|"), "the T-06 row must close the risk table"
c.after(T06, [
    f"| Bộ nhận webhook ở sandbox (AD-56, mở ở lượt {AT} ngày {DAY}): bí mật ký của điểm nhận lưu trong bảng của module ở lab; điều lệ (`docs/PRODUCT_SPEC_V1.md`, mục Integration: token vault (KMS)) và Master Instructions dòng {MI[1]} («quản lý secret an toàn») đòi kho bí mật cho chữ ký của nhà cung cấp thật, là chi tiêu và quyết định của chủ dự án | Ai đọc được cơ sở dữ liệu của lab đọc được bí mật ký và giả được sự kiện của nhà cung cấp; trong lab chỉ có provider thử nên chưa có thiệt hại thật | Chủ dự án quyết kho bí mật cho production (mục 10, dòng «Triển khai production: KMS, TLS, sao lưu, giám sát»); vòng tự động quyết phần sandbox | Mở từ lượt {AT} ngày {DAY}; chặn phần nhà cung cấp thật, không chặn phần sandbox |"])
c.counters(*NEW_COUNTERS, review_note)
c.replace("| Lịch |", (
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {EN}, trạng thái `{ST}`: lịch của ứng dụng báo tạm dừng ở đầu ba lượt {RUN - 2}, {RUN - 1} và {RUN} liên tiếp trong khi cả ba lượt vẫn được kích hoạt và tới (lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {RUN - 1} nhả khóa lúc {PREV_RELEASE}); "
    f"đã báo chủ dự án ở mỗi lượt, vòng tự động không tự tạo lịch mới; mục 10 của sổ đã có dòng «Bật lại lịch tự động trên trang Automations». "
    f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(N['prev'])} lượt có tiến triển và một lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày {DAY}); {words(values[3])} lượt không có khóa; "
    f"review 8 gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)} (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở đầu lượt {N['next_review_run']} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
    f"lần rà 32 gần nhất ở đầu lượt {N['r32_at']} ngày {N['r32_day']} (lần thứ hai), lần kế ở đầu lượt {N['next_r32']} |"))
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-13, {LOCK} đến {AT}: `{CODE}` (IN_PROGRESS), không gọi mô hình. Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã: bộ nhận webhook đầu tiên trong sandbox theo điều lệ (tuyến `POST /v1/webhooks/<provider>` có xác minh chữ ký; dòng 5 của ma trận). "
    f"Kiểm kê trên cây `{PREV}`: 0 tệp mã, 0 tệp phép thử nhắc webhook, 0 route dưới `/v1/`. Sáu quyết định thiết kế ở lưu trữ phần B (route `POST /api/webhooks/<provider>`; chữ ký HMAC-SHA256 trên «dấu giờ.chân JSON thô» với cửa sổ năm phút; idempotency bằng khóa duy nhất và sổ ghi hiệu ứng có khóa duy nhất theo sự kiện; quyền ghi qua một cài đặt giao dịch riêng; bí mật ký trong bảng của lab, kho bí mật cho production chờ chủ dự án; bốn loại hiệu ứng). "
    f"Một dòng rủi ro mới ở mục 11 (kho bí mật cho production là việc của chủ dự án ở mục 10). Không viết mã, không chạy test trong lượt này (sàn vẫn là số đo trên cây `{FLOOR_CODE}`). Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ ba liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{CODE}` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY}: phiếu ở mục 8, lập trước khi viết mã; việc của hạng mục (migration, bộ nhận, API quản lý, phép thử âm của dòng 5, giao diện, tài liệu) chưa bắt đầu. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã theo phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
c.swap(VK, "`AD-56` (bộ nhận webhook đầu tiên và phép thử dòng 5) làm cùng module tích hợp có webhook; kế tiếp: mở bằng phiếu 15 trường ở mục 8 trước khi viết mã, thiết kế ghi ở lưu trữ phần B.",
      f"`AD-56` (bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5) đã mở bằng phiếu ở mục 8 ở lượt {AT} ngày {DAY}, quyết định thiết kế ở lưu trữ phần B; việc kế: lấy khóa bằng mã `AD-56` và viết mã theo phiếu (phép thử cháy trước, rồi migration, bộ nhận, API quản lý).")
c.swap(VK, MODEL_OLD, MODEL_NEW)
c.tail("| Kế tiếp |", f"mở AD-61, đóng AD-19 ở mức L3 trong lab (`{FLOOR_CODE}`)",
       f"mở AD-61, đóng AD-19 ở mức L3 trong lab (`{FLOOR_CODE}`); Lượt {RUN} ({AT}): mở AD-56 bằng phiếu 15 trường ở mục 8 trước khi viết mã, sáu quyết định thiết kế ở lưu trữ phần B, không viết mã")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
assert CP.startswith("**Checkpoint cho lượt kế (ghi lúc ") and a0 < a1
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã theo phiếu ở mục 8 và sáu quyết định ở lưu trữ phần B. Thứ tự: "
    "(1) TRƯỚC khi viết mã: mở ghi chú vận hành về bảng mới của vòng tự động (ghi chú phản hồi «bảng mới: SQLite với PostgreSQL»), vì SQLite không bắt được lỗi chỉ hiện trên lab (bề rộng varchar, khóa dòng, chính sách); "
    "(2) phép thử cháy trước: `tests/test_webhooks.py` với chuỗi nghiệm thu của trường 10 và phép thử âm của dòng 5, đỏ vì chưa có route; "
    f"(3) migration `{NAMES[0]}`, hợp đồng `migrations/webhooks_contract.py`, đăng ký ở `migrations/apply.py`, `app/database.py` và cổng khởi động ở `app/main.py`; đọc chính sách của các bảng dùng cài đặt giao dịch (`{NAMES[1]}`, `{NAMES[2]}`, `app/access.py`) rồi chốt tên cài đặt và chính sách; "
    "`auto_runtime_lock.py check` rồi `append --reason`, ghi fingerprint runtime TRƯỚC khi chạy `auto_lab.py migrate` của lab; "
    "(4) `app/webhooks.py` (route nhận sự kiện, API quản lý, audit) và `app/webhooks_models.py`; route có mã định danh trong thân thì ghim ở `tests/test_body_identifier_inventory.py` và chạy phép thử kiểm kê riêng; "
    "(5) chạy tệp phép thử trên SQLite và với `AMC_TEST_PG=1` trên lab; ruff trên bốn thư mục; bộ mặc định (sàn tăng: ghi lý do ở trường 11); (6) commit tệp của hạng mục trước guard. "
    "Không gọn trong một lượt thì dừng ở trạng thái nhất quán, ghi phần dở ở trường 15 và để IN_PROGRESS. "
    f"Sau AD-56: AD-58, AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu {CODE} ở mục 8, sáu quyết định mới nhất ở lưu trữ phần B, ba nguồn ở phần C, phiếu của AD-09 ở phần E (mẫu một module có mã). Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
OLD_NOTE = f"Lịch: ở đầu lượt {RUN - 2} và {RUN - 1} ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả hai lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {RUN} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."
assert REST.count(OLD_NOTE) == 1 and REST.count(MODEL_OLD) == 1, (REST.count(OLD_NOTE), REST.count(MODEL_OLD))
REST = REST.replace(OLD_NOTE, f"Lịch: ở đầu ba lượt {RUN - 2}, {RUN - 1} và {RUN} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả ba lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm.").replace(MODEL_OLD, MODEL_NEW)
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson("Trước khi lập đề xuất G-n cho một câu hỏi của chủ dự án, đọc đủ bảng mục 10 của sổ: lượt 76 định đề xuất một dòng về kho bí mật (KMS) cho bộ nhận webhook trong khi mục 10 đã có sẵn dòng «Triển khai production: KMS, TLS, sao lưu, giám sát» (chỉ tác tử đọc trọn sổ thấy được điều đó, còn phiên làm việc khi đó mới đọc các dòng mình sửa). Một câu hỏi đã có dòng sẵn thì chỉ cần trỏ vào dòng đó, ở phiếu, ở bảng rủi ro và ở báo cáo cuối lượt. Lượt 76.")
print(c.write())
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    facts = {"run": RUN, "at": AT, "day": DAY, "item": CODE, "code": None, "prev": PREV, "head_full": HEADFULL, "lock": LOCKFULL, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "inventory": INV, "spec_lines": LINES, "mi_lines": [95, 99],
             "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE, "floor_code": FLOOR_CODE,
             "sheet_lines": len(SHEET), "decisions": len(DECISIONS), "sources": len(SOURCES), "wrapped_lines": WRAPPED}
    (EVIDENCE / "closing-facts-76.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
