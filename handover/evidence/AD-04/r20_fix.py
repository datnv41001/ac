"""Run-20 corrections by exact context: row 2 cites the RLS test it relies on; the tenant suspension gap becomes item AD-52; wording."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r20.py"
text = open(path, encoding="utf-8", newline="").read()


text = text.replace('= [f"| Sáu dòng', '=     [f"| Sáu dòng')  # the long statements below carry four leading spaces


def swap(old, new):
    global text
    assert text.count(old) == 1, (old[:70], text.count(old))
    text = text.replace(old, new)


swap('''        ("tests/test_client_isolation.py", "test_client_reads_are_exact_and_symmetric", "cùng tệp với phép thử RLS ở dòng 1"),
        ("tests/test_client_isolation.py", "test_scope_changes_and_revocation_apply_to_existing_session", "xếp theo tên hàm"),''',
     '''        ("tests/test_client_isolation.py", "test_postgres_rls_without_api_filters", "người đọc trong cùng tenant chỉ thấy đúng phạm vi khách của mình, các bảng khác rỗng; câu khẳng định đã đọc"),
        ("tests/test_client_isolation.py", "test_client_reads_are_exact_and_symmetric", "xếp theo tên hàm"),
        ("tests/test_client_isolation.py", "test_scope_changes_and_revocation_apply_to_existing_session", "xếp theo tên hàm"),''')
swap('''     f"Đã có cho token thu hồi, ngân sách bằng không, duyệt hết hạn. Chưa có cho tenant bị tạm ngưng: {WORD['suspend']} hàm phép thử có chữ «suspend»; mã dưới `app/` nhắc tới trong {APP['suspend']} tệp."),''',
     '''     f"Đã có cho token thu hồi, ngân sách bằng không, duyệt hết hạn. Chưa có cho tenant bị tạm ngưng, và sản phẩm cũng chưa có trạng thái này: mô hình `Tenant` chỉ có các trường {', '.join('`' + f + '`' for f in TENANT['fields'])}; {WORD['suspend']} hàm phép thử có chữ «suspend»; mã dưới `app/` nhắc tới trong {APP['suspend']} tệp, dưới `migrations/` trong {TENANT['migrations']} tệp. Ghi thành hạng mục AD-52."),''')
swap('''    "Tenant bị tạm ngưng: mọi thao tác bị từ chối. Trước đó cần biết sản phẩm có trạng thái này không.",''',
     '''    "Tenant bị tạm ngưng: mọi thao tác bị từ chối. Sản phẩm chưa có trạng thái này (AD-52); cần quyết định trước, rồi mới viết được phép thử.",''')
swap("Đã đọc câu khẳng định của bốn phép thử then chốt", "Đã đọc các câu khẳng định của năm phép thử then chốt")
swap("AD-05: viết phép thử âm còn thiếu, bắt đầu bằng nhóm dòng có tiếng ồn nhỏ nhất |", "AD-05: viết phép thử âm còn thiếu, bắt đầu bằng dòng 8 và dòng 3 (không phụ thuộc connector, không phụ thuộc quyết định mới) |")
swap('''    [f"| Sáu dòng yêu cầu phép thử âm bắt buộc chưa có phép thử trực tiếp: dòng 5 (webhook) và dòng 8 (bí mật hoặc dữ liệu tenant khác trong phản hồi lỗi, vết, nhật ký) chưa có phép thử nào; bốn dòng khác chỉ phủ một phần; thiếu trường hợp tenant bị tạm ngưng (`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`) | Một lỗi cô lập hoặc rò bí mật thuộc các dạng này sẽ không bị bộ phép thử bắt | Vòng tự động (AD-05); chủ dự án nếu cần quyền mới | Mở từ lượt {at} ngày {T['today']} |"]''',
     '''    [f"| Sáu trong tám dòng yêu cầu phép thử âm bắt buộc chưa được phủ (`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`): dòng 5 (webhook) và dòng 8 (bí mật hoặc dữ liệu tenant khác trong phản hồi lỗi, vết, nhật ký) chưa có phép thử nào; bốn dòng khác chỉ phủ một phần; trường hợp tenant bị tạm ngưng của dòng 6 chưa có phép thử vì sản phẩm chưa có trạng thái này (AD-52) | Một lỗi cô lập hoặc rò bí mật thuộc các dạng này sẽ không bị bộ phép thử bắt; một tenant cần dừng hoạt động thì không có công cụ để dừng | Vòng tự động (AD-05); chủ dự án quyết AD-52 | Mở từ lượt {at} ngày {T['today']} |"]
c.after("| AD-51 |", [f"| AD-52 | 2 · Trạng thái tenant tạm ngưng: mọi thao tác bị từ chối, kèm phép thử fail closed. Yêu cầu 6 của danh sách phép thử âm bắt buộc giả định có trạng thái này, mà mã chưa có (mô hình `Tenant` chỉ có {', '.join('`' + f + '`' for f in TENANT['fields'])}) | Ghi ở lượt {at} ngày {T['today']}. Cần chủ dự án quyết: có thêm trạng thái này không, ai được đặt, thao tác nào bị từ chối. Phương án thay thế: ghi yêu cầu là «chưa áp dụng» cho tới khi có vận hành thuê | OPEN |"])
c.pipe("| Chờ chủ dự án |", f"AD-52 (ghi ở lượt {at}): sản phẩm có cần trạng thái tạm ngưng tenant không. Yêu cầu 6 của danh sách phép thử âm bắt buộc (`docs/SECURITY_AND_GA_BLOCKERS.md`) giả định có trạng thái này, mà mô hình `Tenant` hiện chỉ có {', '.join('`' + f + '`' for f in TENANT['fields'])}; nếu có thì cần quyết ai được đặt và thao tác nào bị từ chối.")''')
swap('assert I["items"] == 52 and I["done"] == 13 and I["opened"] == 36, I', 'assert I["items"] == 53 and I["done"] == 13 and I["opened"] == 37, I')
swap('{I[\'items\']} hạng mục (AD-00 đến AD-51)', '{I[\'items\']} hạng mục (AD-00 đến AD-52)')
swap('''APP = {w: sum(1 for p in (REPO / "app").rglob("*.py") if w in p.read_text(encoding="utf-8", errors="replace").lower()) for w in ("webhook", "suspend")}
c.fact(app=APP)''',
     '''APP = {w: sum(1 for p in (REPO / "app").rglob("*.py") if w in p.read_text(encoding="utf-8", errors="replace").lower()) for w in ("webhook", "suspend")}
c.fact(app=APP)
models = read("app/models.py")
tenant_block = models[models.index("class Tenant(Base):"):models.index("class ", models.index("class Tenant(Base):") + 10)]
TENANT = c.fact(fields=re.findall(r"^    (\\w+): Mapped", tenant_block, re.M), migrations=sum(1 for p in (REPO / "migrations").rglob("*") if p.is_file() and p.suffix in (".py", ".sql") and "suspend" in p.read_text(encoding="utf-8", errors="replace").lower()))
assert TENANT["fields"] == ["id", "name", "mode", "created_at"] and TENANT["migrations"] == 0 and APP["suspend"] == 0, TENANT''')
open(path, "w", encoding="utf-8", newline="").write(text)
print("patched r20.py")
