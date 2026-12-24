"""Run 111: update docs/INFLUENCE-OPERATIONS.md for the withdrawal path (influence line version 7, route withdraw, the page button).
Every replacement must hit exactly once; the numbers of the last measured run are read from the evidence folder and the ledger,
the fingerprint from the registry lock; the line endings of the file are kept.
Usage: r111_patch_doc.py <repo> <W> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
WRITE = "--write" in sys.argv[3:]
path = repo / "docs" / "INFLUENCE-OPERATIONS.md"
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
doc = raw.decode("utf-8").replace("\r\n", "\n")
led = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout
floor_row = next(line for line in led.replace("\r\n", "\n").split("\n") if line.startswith("| Sàn test |"))
FLOOR = re.search(r"chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `([0-9a-f]{7})` \([^)]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", floor_row)
assert FLOOR, floor_row[:200]
last = W / "evidence" / "AD-60" / "screens-110"
obs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(last.glob("browser-observations*.json"))]
steps = [v for o in obs for v in o["steps"].values()]
ratios = [r["minimum_ratio"] for o in obs for r in o["readings"]]
browsers = sorted({o["browser"] for o in obs})
PICS = len(list(last.glob("*.png")))
assert (FLOOR.group(1, 2, 3, 4, 5)) == ("4161326", "1238", "761", "477", "43") and PICS == 90 and len(obs) == 5 and len(browsers) == 1, (FLOOR.groups(), PICS, len(obs), browsers)
MINRATIO = f"{min(ratios):.3f}".replace(".000", "") if min(ratios) == int(min(ratios)) else f"{min(ratios):.3f}"
# the registry lock maps each full runtime fingerprint to its interpreter and adapters; the current one is the key the runtime check reported
full = re.search(r"fingerprint\s*: ([0-9a-f]{64})", (W / "tmp" / "r111-fpcheck.out").read_text(encoding="utf-8")).group(1)
lock = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
assert full in lock and lock[full]["python"] == "cpython-3.12.16" and len(lock) == 216, (full[:12], lock.get(full, {}).get("python"), len(lock))
FP = full[:12]
assert FP == "eb3b1a83c3c1", FP
code = {name: (repo / name).read_text(encoding="utf-8") for name in ("app/influence_execution.py", "migrations/influence/007_withdrawal.sql", "migrations/influence_contract.py", "tests/test_influence_execution.py", "app/static/influence-desk.js")}
for needle in ("def withdraw_outcome(", '"/{brief_id}/outcomes/{outcome_id}/withdraw"', "The outcome is already withdrawn; it takes no change", "A reconciled outcome is not withdrawn; it keeps its receipt",
               "The outcome changed since it was read; read it again", '"influence.outcome_withdrawn"'):
    assert needle in code["app/influence_execution.py"], needle
assert "ADD COLUMN withdraw_reason varchar(240)" in code["migrations/influence/007_withdrawal.sql"] and "== [1, 2, 3, 4, 5, 6, 7]" in code["migrations/influence_contract.py"]
assert "def test_startup_refuses_a_partial_influence_line_at_version_7(" in code["tests/test_influence_execution.py"] and "Rút lại kết quả đo" in code["app/static/influence-desk.js"]
EDITS = [
    ("version of the line in the introduction", "bảng phiên bản `amc_acl.influence_versions` (hiện ở mức 6)", "bảng phiên bản `amc_acl.influence_versions` (hiện ở mức 7)"),
    ("AD-60 line: migrations to 7, the withdrawal path", "các migration `002_execution.sql` đến `006_outcomes.sql`, mức 2 đến 6): pha thực thi của một brief đã bàn giao, năm phần.",
     "các migration `002_execution.sql` đến `007_withdrawal.sql`, mức 2 đến 7): pha thực thi của một brief đã bàn giao, năm phần và lối rút lại."),
    ("AD-60 line: code of the withdrawal", "phần năm ở `26253da`; giao diện", "phần năm ở `26253da`, lối rút lại ở `aa8953a`; giao diện"),
    ("AD-60 line: the page button", "phần bốn ở `e7c2ee0`, phần năm ở `0a26104`.", "phần bốn ở `e7c2ee0`, phần năm ở `0a26104`, nút «Rút lại» ở `4161326`."),
    ("journey paragraph: the withdrawal", "đối soát một lần bằng mã digest của tệp biên lai; người liên hệ của khách chỉ đọc các phần này.",
     "đối soát một lần bằng mã digest của tệp biên lai. Một kết quả đo khai sai thì nhân viên rút lại đúng một lần, kèm lý do 1 đến 240 ký tự, theo phiên bản trang đã đọc: "
     "kết quả đã rút vẫn đọc được nhưng không vào hai tổng, rồi nhân viên khai lại kết quả cho cùng chủ đề; kết quả đã đối soát không rút lại được; người liên hệ của khách chỉ đọc các phần này."),
    ("status row of the outcome", "`declared` → `reconciled` (đặt `receipt_digest`, `reconciled_at`, `reconciled_by`), một lần; bài đăng",
     "`declared` → `reconciled` (đặt `receipt_digest`, `reconciled_at`, `reconciled_by`) hoặc `declared` → `withdrawn` (đặt `withdraw_reason`, `withdrawn_at`, `withdrawn_by`), mỗi đích một lần và không quay lại; "
     "kết quả đã rút không nhận biên lai, kết quả đã đối soát không rút lại được; bài đăng"),
    ("seven migrations", "Sáu migration của `migrations/influence/`, mỗi migration thêm đúng một dòng vào `amc_acl.influence_versions`:",
     "Bảy migration của `migrations/influence/`, mỗi migration thêm đúng một dòng vào `amc_acl.influence_versions`:"),
    ("migration 7 and the contract", "`006_outcomes.sql` (mức 6, `influence_outcomes`). `migrations/apply.py` áp từng migration theo mức đang cài; `migrations/influence_contract.py` chỉ cho API khởi động khi dòng đã cài đúng bằng `[1, 2, 3, 4, 5, 6]`.",
     "`006_outcomes.sql` (mức 6, `influence_outcomes`), `007_withdrawal.sql` (mức 7, không bảng mới: ba cột `withdraw_reason`, `withdrawn_at`, `withdrawn_by` của `influence_outcomes`; hai ràng buộc `influence_outcomes_status` và "
     "`influence_outcomes_receipt` đặt lại để nhận `withdrawn`; ràng buộc `influence_outcomes_withdraw_reason` mới; quyền `UPDATE` trên ba cột mới; hai hàm trigger `influence_outcome_fixed` và `influence_outcome_reconcile` thay bản). "
     "`migrations/apply.py` áp từng migration theo mức đang cài; `migrations/influence_contract.py` chỉ cho API khởi động khi dòng đã cài đúng bằng `[1, 2, 3, 4, 5, 6, 7]`."),
    ("fingerprint of the runtime", "Fingerprint runtime hiện là `259476d9cfb0`.", f"Fingerprint runtime hiện là `{FP}`."),
    ("column grants of the outcome", "trạng thái, digest biên lai, giờ và người đối soát, phiên bản của kết quả đo); các bảng lịch sử",
     "trạng thái, digest biên lai, giờ và người đối soát, lý do, giờ và người rút, phiên bản của kết quả đo); các bảng lịch sử"),
    ("what the two replaced functions keep", "`influence_outcome_reconcile`, `influence_outcome_fixed`). Hàm `influence_staff`",
     "`influence_outcome_reconcile`, `influence_outcome_fixed`). Migration 7 thay bản hai hàm đó: một kết quả đã đối soát hoặc đã rút không nhận thay đổi nào, ba cột của lối rút lại chỉ đi kèm lần rút, "
     "lần rút do nhân viên (`editor`, `admin`, `owner`) thực hiện và người rút là người đang ghi. Hàm `influence_staff`"),
    ("lab arm of the test files", "18/18, 26/26, 34/34, 42/42 và 50/50 đạt. Chạy lại bộ đầy đủ",
     "18/18, 26/26, 34/34, 42/42, 50/50 và 54/54 đạt (lần cuối là lối rút lại; ở lần chạy đầu của phần đó lab bắt một lỗi của migration — hàm trigger đọc ba cột mới thiếu `NEW.`, trả 500 thay vì 409 — đã sửa trước khi commit). Chạy lại bộ đầy đủ"),
    ("route count", "Pha thực thi (29 route, đều dưới", "Pha thực thi (30 route, đều dưới"),
    ("the withdraw route in the list", "`PUT /{brief_id}/outcomes/{outcome_id}/receipt`. Việc lập mới", "`PUT /{brief_id}/outcomes/{outcome_id}/receipt`; `PUT /{brief_id}/outcomes/{outcome_id}/withdraw`. Việc lập mới"),
    ("a permission row for the withdrawal", "409 (`The outcome is already reconciled; it takes no change`) |\n",
     "409 (`The outcome is already reconciled; it takes no change`) |\n"
     "| `editor`, `admin`, `owner` | Rút lại một kết quả đo đang khai: `reason` đã cắt khoảng trống, 1 đến 240 ký tự, và `expected_version` | 200; 422 khi lý do rỗng, dài hơn 240 ký tự hoặc thiếu, khi thiếu phiên bản và khi có trường ngoài; "
     "409 (`The outcome is already withdrawn; it takes no change`, `A reconciled outcome is not withdrawn; it keeps its receipt`, `The outcome changed since it was read; read it again`) |\n"),
    ("the page button", "Việc của sự kiện, Đo lường kết quả. Kiểm ở 1440 px",
     "Việc của sự kiện, Đo lường kết quả. Trên thẻ kết quả đang khai, nhân viên mở «Rút lại kết quả đo», ghi lý do rồi gửi kèm phiên bản trang đang thấy; sau khi rút, thẻ hiện «Đã rút lại» kèm lý do, giờ và người rút, không còn nút; "
     "thẻ đã đối soát và thẻ đã rút không có phần này. Kiểm ở 1440 px"),
    ("audit event of the withdrawal", "`influence.outcome_reconciled`); quyết định", "`influence.outcome_reconciled`, `influence.outcome_withdrawn`); quyết định"),
    ("mutations of the withdrawal", "phần bốn 5/5, phần năm 4/4 bị bắt.", "phần bốn 5/5, phần năm 4/4, lối rút lại 8/8 bị bắt."),
    ("varchar widths measured again", "(27, 21, 23, 10 và 13 cột).", "(27, 21, 23, 10 và 13 cột; 15 cột của bảng kết quả đo đo lại ở lối rút lại, gồm hai cột mới)."),
    ("the open boundary that is now closed", "một kết quả đo đã khai chưa rút lại được (đã quyết ở lưu trữ phần B của sổ: rút lại rồi khai lại, cần migration mức 7 và nút «Rút lại» của trang); một kết quả đã đối soát chưa có đường sửa.",
     "một kết quả đã đối soát chưa có đường sửa."),
    ("startup test node id", "::test_startup_refuses_a_partial_influence_line_at_version_6`", "::test_startup_refuses_a_partial_influence_line_at_version_7`"),
    ("an evidence row for the withdrawal", "::test_outcomes_are_summed_when_read_and_reconciled_only_with_a_receipt_digest` |\n",
     "::test_outcomes_are_summed_when_read_and_reconciled_only_with_a_receipt_digest` |\n"
     "| Một kết quả đã khai rút lại được đúng một lần, theo phiên bản đã đọc, với lý do; kết quả đã rút không vào hai tổng và không nhận biên lai; khai lại được | "
     "`tests/test_influence_execution.py::test_a_declared_outcome_is_withdrawn_once_with_a_reason_counts_in_no_total_and_is_declared_again` |\n"),
    ("rival row: label", "| Ghi đối thủ tới mọi lời từ chối và guard SQLite (năm phần) |", "| Ghi đối thủ tới mọi lời từ chối và guard SQLite (năm phần và lối rút lại) |"),
    ("rival row: the withdrawal test", "::test_rival_writes_reach_every_refusal_of_the_outcome_paths_and_the_sqlite_guards_hold` |",
     "::test_rival_writes_reach_every_refusal_of_the_outcome_paths_and_the_sqlite_guards_hold`, `tests/test_influence_execution.py::test_rival_writes_reach_the_refusal_of_the_withdrawal_and_the_database_keeps_its_rules` |"),
    ("what is left before the closing", "trước khi đóng ở mức L3 trong lab: mã của lối rút lại một kết quả đã khai (migration mức 7) và nút «Rút lại» của trang; cập nhật dòng MKT-14",
     "trước khi đóng ở mức L3 trong lab: cập nhật dòng MKT-14"),
]
for name, old, new in EDITS:
    assert doc.count(old) == 1, (name, doc.count(old))
    doc = doc.replace(old, new)
    print("ok  ", name)
# the last measured run: numbers read from the evidence folder of run 110 and from the floor row of the ledger
old_s = re.search(r"Sàn đã ghi: bộ mặc định trên cây `[0-9a-f]{7}` chạy [^.]*\.[^.]*\.", doc)
assert old_s and doc.count("Sàn đã ghi:") == 1, old_s
NEW_S = (f"Sàn đã ghi: bộ mặc định trên cây `{FLOOR.group(1)}` chạy {FLOOR.group(2)} collected, {FLOOR.group(3)} passed, {FLOOR.group(4)} skipped, {FLOOR.group(5)} subtests; sáu hành trình Chromium đạt ở ba bề rộng, sáng và tối, bằng bàn phím; "
         f"{PICS} ảnh chụp và {len(obs)} tệp số đo của lần chạy lấy ảnh sau cùng, tỷ lệ tương phản thấp nhất {MINRATIO}, các bước ghi mất {min(steps)} đến {max(steps)} ms (đo khi một phiên khác đang dựng video trên cùng máy; trình duyệt `{browsers[0]}`).")
print("old :", old_s.group(0))
print("new :", NEW_S)
doc = doc[:old_s.start()] + NEW_S + doc[old_s.end():]
print(f"doc lines: {len(doc.splitlines())} | eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'} | edits {len(EDITS)} + 1")
if WRITE:
    path.write_bytes(doc.replace("\n", eol).encode("utf-8"))
    print("written")
