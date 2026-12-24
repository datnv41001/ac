"""Two wording fixes in the ledger rows this run rebuilt. Usage: ad46_fix1.py <repo>"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import load, one, save  # noqa: E402

REPO = Path(sys.argv[1])
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"
text = load(REPO, LEDGER)
rows = text.split("\r\n") if "\r\n" in text else text.split("\n")
i = one(rows, "| Chất lượng đầu ra |")
glued = "mọi điểm chất lượng đã khóa đều do AI chấm Đo lại sau khi sửa"
assert rows[i].count(glued) == 1
rows[i] = rows[i].replace(glued, "mọi điểm chất lượng đã khóa đều do AI chấm. Đo lại sau khi sửa")
i = one(rows, "| Sàn test |")
stale = "hai lượt gần đây không chạy lại vì mã sản phẩm không đổi."
assert rows[i].count(stale) == 1
rows[i] = rows[i].replace(stale, "các lượt từ 18:57 đến 19:58 không chạy lại vì mã sản phẩm không đổi.")
for line in rows:
    assert not line.startswith("|") or line.endswith("|"), line[:90]
save(REPO, LEDGER, ("\r\n" if "\r\n" in text else "\n").join(rows))
print("fixed: one missing full stop before an appended sentence; one stale phrase in the test floor row")
