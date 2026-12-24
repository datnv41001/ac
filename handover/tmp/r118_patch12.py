"""Run 118: two wording repairs after reading the rehearsal preview.
(1) The note on the variants named «each mutated line belongs to one arm» for all ten mutants; it holds for the three that run
    on both arms only (the other seven are lab-only tests). The numbers come from the lists.
(2) The lesson names where the hook sits and why (a hook on Session.execute does not see Session.scalar).
Usage: r118_patch12.py <path of tmp/r118.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
PAIRS = [
    ("""f"đỏ ở phép thử chỉ chạy trên lab: đột biến {', '.join(map(str, alone))} (mỗi dòng bị đổi nằm ở một nhánh của route, nên nhánh kia còn xanh)")""",
     """f"đỏ ở phép thử chỉ chạy trên lab: đột biến {', '.join(map(str, alone))} (đột biến {', '.join(map(str, sorted(pg + lite)))} chạy trên cả hai nhánh: mỗi dòng bị đổi nằm ở một nhánh của route, nên nhánh kia còn xanh)")"""),
    ("""bằng một cái móc vào đúng câu lệnh mà API sắp gửi: lần gọi đó chạy trước""",
     """bằng một cái móc vào đúng chỗ trình điều khiển gửi câu lệnh của API (móc vào `Session.execute` thì không thấy route đọc bằng `Session.scalar`): lần gọi đó chạy trước"""),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print(f"r118.py patched: {len(PAIRS)} wording repairs")
