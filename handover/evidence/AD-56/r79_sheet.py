"""Run 79: the sheet of AD-56 learns, before any code changes, of the red the browser journey produced when it was run again and
of the fix that is about to be made inside the item (field 10). The numbers of the clock come from its log.
Usage: r79_sheet.py <repo> <W> [--write]"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

c = Closing(repo, W, "--write" not in sys.argv, "r79s")
h = c._line("### AD-56 · ")
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
# The numbers the sheet already carries were checked by the runs that wrote them; the whole row is linted again once it changes.
c.trusted.update(m.group(0).replace(" ", "") for row in c.rows[h:e] for m in NUMBER.finditer(row))
clock = (W / "logs" / "AD-56d-clock.log").read_text(encoding="utf-8")
c.fact(label="AD-56d-clock.log")
found = re.search(r"calls (\d+) distinct (\d+) in ([\d.]+) s", clock)
steps = re.search(r"smallest ([\d.]+) median ([\d.]+) largest ([\d.]+)", clock)
assert found and steps and "python 3.12.16 | platform win32" in clock, clock[:400]
F = c.fact(run=79, calls=int(found.group(1)), distinct=int(found.group(2)), window=float(found.group(3)), smallest_ms=float(steps.group(1)) * 1000,
           median_ms=float(steps.group(2)) * 1000, largest_ms=float(steps.group(3)) * 1000)
journey = c.log("AD-56d-browser.log")
RED = c.fact(red=[int(hit) for hit in re.findall(r"(\d+) (?:failed|passed)", [line for line in journey.splitlines() if re.search(r"^\d+ (?:failed|passed)", line)][-1])])["red"]
assert RED == [1, 1] and "pytest exit=1" in journey and "tree b2528be uncommitted=1" in journey.split("\n")[0], RED


def d1(value):
    return f"{value:.1f}".replace(".", ",")


BRIEF = (
    f"Lượt {F['run']} (00:10 ngày 14/12/2026), ghi trước khi sửa mã: hành trình Chromium chạy lại trên cây `b2528be` thì đỏ một hàm, đạt một hàm, "
    "ở phép so thứ tự sự kiện (hai sự kiện kề nhau đổi chỗ). "
    f"Gốc đo được (`$W/logs/AD-56d-clock.log`): đồng hồ `utcnow()` mà bộ nhận đọc trên máy chạy này chỉ cho {F['distinct']} giá trị khác nhau trong {F['calls']} lần gọi "
    f"trong {d1(F['window'])} s (bước nhỏ nhất {d1(F['smallest_ms'])} ms, trung vị {d1(F['median_ms'])} ms, lớn nhất {d1(F['largest_ms'])} ms), nên hai lần gửi liên tiếp có thể cùng dấu giờ; "
    "API sắp xếp sự kiện theo dấu giờ rồi theo `id` ngẫu nhiên, trang đảo danh sách để mới nhất trước, nên thứ tự của một cặp cùng dấu giờ do mã ngẫu nhiên quyết định. "
    "Cách sửa trong phạm vi hạng mục: bộ nhận đóng dấu mỗi sự kiện ngay sau sự kiện mới nhất đã có của điểm nhận đó (dấu giờ tăng dần theo điểm nhận; bộ nhận được đọc sự kiện của điểm nhận đó "
    "theo chính sách `event_receiver_read`), phép thử hồi quy ghim đồng hồ và mã rồi chạy đỏ trước, xanh sau trên SQLite và PostgreSQL lab, hành trình Chromium chạy lại sau khi sửa và ghi cả lần đỏ."
)
c.brief("### AD-56 · ", "10. Acceptance criteria", BRIEF)
print(c.write())
