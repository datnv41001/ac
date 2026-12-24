# r122m_labcheck_diag.py — run 122 (main session): which condition of the lab-row check of the spot check holds on the committed
# ledger of a rehearsal clone (diagnostic of rehearsal 11). Usage: r122m_labcheck_diag.py <clone> <facts json>
import json
import subprocess
import sys
from pathlib import Path

clone, facts = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
led = subprocess.run(["git", "-C", str(clone), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout
lines = led.split("\n")
row = lambda prefix: next(line for line in lines if line.startswith(prefix))  # noqa: E731
lab, prev, lich, cp = row("| Lab |"), row("| Lượt trước |"), row("| Lịch |"), row("**Checkpoint cho lượt kế ")
LB_, ST_ = facts["lab"], facts["stop"]
conds = [
    "dòng thanh toán ở mức 4" in lab, "trước khóa" in lab,
    f"Lab dựng lại từ rỗng lúc {LB_['rebuild_at']} ngày {LB_['rebuild_day']}" in lab, "`$W/logs/labrebuild-1-versions.out`" in lab,
    f"«Reset to factory defaults» lúc {ST_['reset_at']} ngày {ST_['day']}" in lab, "bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại" in lab,
    "áp lên lab ở lượt tập dượt trước khóa" in prev, "trên bản sao nháp của lab (`amc_test_r122_scratch`)" in prev,
    f"vòng lặp dừng từ {ST_['at']} ngày {ST_['day']}" in prev, f"đến {ST_['resume_at']} ngày {ST_['resume_day']}" in prev,
    f"{ST_['error_arrivals']} lượt liên tiếp cùng lỗi môi trường" in prev, f"{ST_['stop_arrivals']} lượt đến từ {ST_['first_stop_at']} đến {ST_['last_stop_at']}" in prev,
    "giả định ghi ở đây" in prev, prev.count("Bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại") == 1,
]
for n, ok in enumerate(conds, 1):
    print(("ok  " if ok else "RED ") + str(n))
print("prev_row has:", "lần gần nhất lúc" in prev, "| resume phrase:", f"{ST_['resume_at']} ngày {ST_['resume_day']}" in prev)
out = [f"lab row {len(lab)} chars | prev row {len(prev)} chars | lich {len(lich)} chars | checkpoint {len(cp)} chars"]
out.append("LAB> " + lab[:1750])
i = prev.index("Giữa lượt 121")
out.append("PREV> " + prev[i:i + 3600])
j = lich.index("Khoảng cách")
out.append("LICH> " + lich[j:j + 420])
k = cp.index("Lượt 122 bổ sung")
out.append("CP> " + cp[k:k + 640])
m = cp.index("nếu máy khởi động lại nữa")
out.append("CP> " + cp[m:m + 520])
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
