"""Run 108, read-only: each conjunct of the checkpoint check of the spot check, evaluated the same way (facts before blame).
Usage: r108_cpdebug.py <repo> <W>"""
import json
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
R = __import__("subprocess").run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
F = json.loads((E / "closing-facts-108.json").read_text(encoding="utf-8"))
AT, DAY, D = F["at"], F["day"], F["doc"]
hits = [r for r in R if r.startswith("**Checkpoint cho lượt kế")]
print("rows:", len(hits))
cp = hits[0]
parts = {
    "head": cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt {F['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `{D['code']}`;"),
    "review": "Lần review 8 kế (lần thứ 14) ở đầu lượt 115, lần rà 32 kế (lần thứ tư) ở đầu lượt 131" in cp,
    "schedule": f"`active` ở đầu lượt {F['facts']['prev']} và lượt {F['run']} (sau chuỗi" in cp,
    "check109": "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 109, không tự tạo lịch mới." in cp,
    "three": "(3) sau mã của lối rút lại (chi tiết ở trường 8 của phiếu:" in cp,
}
print(parts)
i = cp.find("(3) sau")
print("around (3):", cp[i:i + 120])
i = cp.find("tiếp tục kiểm")
print("around check:", cp[i:i + 90])
