"""Run 116, step one (under the lock, before any code): the sheet of AD-59 in ledger section 8 gains what part one needs and the
sheet of the opening did not name — the two routes of the tax rate — in field 8, and field 15 says so (as run 110 wrote the
requirement of its button into the sheet before the code). Nothing else changes; no counter moves (the records of the run come
after the code).
Usage: r116_sheet.py <repo> <W> [--dry]"""
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import NUMBER, Closing, git  # noqa: E402


def trust_text(*lines):
    """The numbers already written in the rows this script edits stay allowed (they were checked when they were written)."""
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


PREV, ITEM = "462654e", "AD-59"
c = Closing(repo, W, DRY, "r116s")
AT = c.clock()["at"]
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the sheet is amended"
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
RUN = c.fact(run=116, limits=[0, 1000], routes=2)["run"]
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
assert c._line("| Lượt đã lấy khóa, tính dồn |") and int(c.rows[c._line("| Lượt đã lấy khóa, tính dồn |")].split("|")[2]) == RUN - 1
assert c.rows[c._line(f"| {ITEM} |")].rstrip().endswith("| IN_PROGRESS |")
before8 = next(c.rows[i] for i in range(start, end) if c.rows[i].startswith("| 8. Functional requirements |"))
trust_text(*(c.rows[i] for i in range(start, end)))
c.fact(prices=[199000, 799000, 2990000], migration="002_invoicing.sql")
c.brief(HEADING, "8. Functional requirements",
        f"Bổ sung ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã: phần một cần đường nhập tỷ lệ thuế mà phiếu mở chưa nêu. `GET /tax-rates` (người đọc được) và "
        f"`POST /tax-rates` (chủ tenant; `request_key`; gửi lại cùng khóa không tính hai lần, cùng khóa khác nội dung trả 409; tên rỗng, tỷ lệ ngoài 0 đến 1000 phần nghìn hoặc mốc hiệu lực không đọc được trả 422).")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN} trước khi viết mã: trường 8 có đủ đường của phần một (thêm hai đường của tỷ lệ thuế); tên các bảng, hàm và tệp phép thử chốt ở trường 11 và trường 15 sau khi mã của phần một chạy xanh.")
after8 = next(c.rows[i] for i in range(start, end) if c.rows[i].startswith("| 8. Functional requirements |"))
assert after8.startswith(before8.rstrip()[:-2].rstrip()) and len(after8) > len(before8) and "{" not in after8, (before8[-60:], after8[len(before8) - 60:len(before8) + 80])
print(c.write())
