"""Run 51, the matrix: three table rows for the three new tests of row 8 and three paragraphs at the end of the section «Dòng thêm bởi AD-05».
Every number comes from the two test logs, the mutation log and the inventory file.
Usage: r51_matrix.py <repo> <inventory json> <commit> <at HH:MM> [--write]"""
import json
import re
import sys
from pathlib import Path

repo, inventory, code, at = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), sys.argv[3], sys.argv[4]
WRITE = "--write" in sys.argv
RUN = 51
W = Path(__file__).resolve().parent.parent
LOGS = W / "logs"


def summary(name):
    text = (LOGS / name).read_text(encoding="utf-8", errors="replace")
    line = [line for line in text.splitlines() if re.search(r"^\d+ (passed|failed)", line)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", line)}
    return {"line": line, "seconds": f"{float(re.search(r'in ([\d.]+)s', line).group(1)):.2f}".replace(".", ","), "passed": 0, "failed": 0, "skipped": 0, "error": 0, **counts}


sqlite, lab, mutation = summary("AD-05af-sqlite.log"), summary("AD-05af-postgres.log"), summary("AD-05af-mutation-validation-tuple.log")
assert (sqlite["passed"], sqlite["skipped"]) == (16, 15) and (lab["passed"], lab["skipped"]) == (31, 0) and (mutation["failed"], mutation["passed"], mutation["skipped"]) == (4, 12, 15), (sqlite, lab, mutation)
assert (inventory["routes_with_body"], inventory["routes_with_a_secret_field"], inventory["secret_routes_sanitized"], inventory["secret_routes_tested"]) == (69, 6, 6, 6), inventory
assert len(inventory["body_routes_without_session"]) == 2 and len(inventory["routers_included_outside_main"]) == 1 and inventory["routers_included_in_main"] == 22 and len(inventory["mounts"]) == 1
TEST = "tests/test_error_response_hygiene.py"
for name in ("test_secret_of_a_logged_in_route_is_not_echoed_by_an_invalid_body", "test_router_included_outside_main_answers_through_the_app_validation_handler",
             "test_static_mount_answers_a_missing_file_without_a_traceback"):
    assert f"def {name}(" in (repo / TEST).read_text(encoding="utf-8"), name
path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
L = raw.decode("utf-8").split("\r\n")
anchor = [n for n, line in enumerate(L) if line.startswith("| 26 | `8d5e936` | 9 |")]
assert len(anchor) == 1, anchor
after = anchor[0] + 1
assert L[after] == "" and not L[after + 1].startswith("|"), (L[after][:40], L[after + 1][:40])
ROWS = [
    f"| {RUN} | `{code}` | 8 | `{TEST}::test_secret_of_a_logged_in_route_is_not_echoed_by_an_invalid_body` (4 biến thể: xác minh email, xem liên kết lời mời, nhận lời mời, xác thực lại) | đạt | đạt | "
    "Bốn route có đăng nhập mà thân mang mật khẩu hoặc mã thông báo: thân sai kiểu kèm một bí mật tổng hợp ở trường lạ thì 422, mỗi lỗi chỉ còn vị trí `body` và một câu chung, bí mật và giá trị gửi không xuất hiện trong phản hồi; "
    "đối chứng: thân đúng dạng tới được route và nhận câu trả lời của chính route (400, 401 hoặc 404), không chứa bí mật |",
    f"| {RUN} | `{code}` | 8 | `{TEST}::test_router_included_outside_main_answers_through_the_app_validation_handler` | đạt | đạt | "
    "Router duy nhất xếp ngoài `app/main.py` (bàn giao Studio, xếp bởi `c3_studio_routes.py`) trả 422 dạng chuẩn qua bộ xử lý của ứng dụng, không có vết lỗi; đối chứng: không có phiên thì 401 trước khi đọc thân |",
    f"| {RUN} | `{code}` | 8 | `{TEST}::test_static_mount_answers_a_missing_file_without_a_traceback` (một phép thử chạy một lần, không phụ thuộc cơ sở dữ liệu) | đạt | đạt | "
    "Điểm gắn `/static`: tệp có thật được serve (200), tệp thiếu trả 404 trần, không có vết lỗi hay đường dẫn thư mục |",
]
I = inventory
PARAGRAPHS = [
    f"Kiểm kê phần còn lại của dòng 8 ở lượt {RUN} bằng script (`$W/evidence/AD-05/row8-rest-inventory.json`, dựng bởi `$W/tmp/r51_row8_inventory.py`): ứng dụng có {I['routes_with_body']} route nhận thân; "
    f"{I['routes_with_a_secret_field']} route có trường bí mật (kiểu `SecretStr` hoặc tên `password`, `token`, `secret`, `refresh_token`, `access_token`, `api_key`), cả {I['secret_routes_sanitized']} được bộ xử lý `RequestValidationError` của `app/main.py` nêu tên "
    f"và cả {I['secret_routes_tested']} có phép thử; chỉ {len(I['body_routes_without_session'])} route nhận thân mà không cần phiên (đăng ký, đăng nhập); đúng {len(I['routers_included_outside_main'])} router xếp ngoài `app/main.py` (`app/c3_studio_routes.py`), "
    f"{I['routers_included_in_main']} router xếp trong `app/main.py`, {len(I['mounts'])} điểm gắn (`/static`), không bộ xử lý lỗi hay middleware nào khác ngoài bộ xử lý 422. "
    "Giới hạn của kiểm kê: bí mật nằm ở trường có tên khác và không dùng `SecretStr` thì script không thấy.",
    f"Kiểm đột biến trên SQLite, đã hoàn nguyên (1 lần chạy: {mutation['failed']} phép thử đỏ đúng chỗ): bỏ bốn route có đăng nhập khỏi danh sách của bộ xử lý `RequestValidationError` trong `app/main.py` thì bốn biến thể của phép thử bí mật đỏ "
    f"({mutation['seconds']} s: câu trả lời về dạng mặc định của FastAPI, nêu tên trường và giá trị gửi vào), còn phép thử đăng ký và đăng nhập cùng hai phép thử của router lồng và điểm gắn vẫn xanh. "
    "Một lần gọi công cụ hỏng trước khi pytest chạy (mỏ neo của đặc tả là dòng trang trí thay vì dòng `def` của hàm), nên không có log; đặc tả sửa rồi chạy lại.",
    f"Dòng 8 sau lượt {RUN}: hết phần thiếu. (b) sửa và có phép thử từ lượt 01:43 ngày 12/12/2026; (c) và (a) có phép thử từ lượt {at} ngày 12/12/2026 (`{code}`).",
]
end = [n for n, line in enumerate(L) if line == "## Kiểm lại"]
assert len(end) == 1 and L[end[0] - 1] == "", end
for row in ROWS:
    assert row.count("|") == 8 and row.endswith("|") and "||" not in row, row[:60]
new = L[:after] + ROWS + L[after:end[0] - 1] + [PARAGRAPHS[0], "", PARAGRAPHS[1], "", PARAGRAPHS[2]] + L[end[0] - 1:]
assert len(new) == len(L) + 3 + 5
if WRITE:
    path.write_bytes("\r\n".join(new).encode("utf-8"))
    print("matrix written: 3 table rows after line", after, "| 3 paragraphs before «## Kiểm lại» | lines", len(new) - 1)
else:
    print("\n\n".join(ROWS + PARAGRAPHS))
    print("--- dry run: nothing written | lines now", len(L) - 1, "after", len(new) - 1)
