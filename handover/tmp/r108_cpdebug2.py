"""Run 108, read-only: the checkpoint check of the spot check exactly as it was written the first time (one conjunction), evaluated again.
Usage: r108_cpdebug2.py <repo> <W>"""
import json
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
R = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
F = json.loads((E / "closing-facts-108.json").read_text(encoding="utf-8"))
AT, DAY = F["at"], F["day"]
D, K, N, RG, WD = F["doc"], F["counts"], F["facts"], F["registry"], F["wording"]
hits = [r for r in R if r.startswith("**Checkpoint cho lượt kế")]
cp = hits[0]
cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt {F['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `{D['code']}`;")
whole = (cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt {F['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `{D['code']}`;")
         and "Lần review 8 kế (lần thứ 14) ở đầu lượt 115, lần rà 32 kế (lần thứ tư) ở đầu lượt 131" in cp and f"`active` ở đầu lượt {F['facts']['prev']} và lượt {F['run']} (sau chuỗi" in cp
         and "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 109, không tự tạo lịch mới." in cp and "(3) sau mã của lối rút lại (chi tiết ở trường 8 của phiếu:" in cp)
print("rows:", len(hits), "| the conjunction as first written:", whole, "| types:", type(D).__name__, type(AT).__name__, type(cp).__name__, "| AT:", AT, "| DAY:", DAY)
