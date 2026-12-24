import re, subprocess, sys
from pathlib import Path
repo, lock = Path(sys.argv[1]), Path(sys.argv[2])
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
for key in ("| Lượt đã lấy khóa, tính dồn |", "| Lượt không có khóa |", "| Lượt có tiến triển kể từ review 8 |", "| Hạng mục của vòng tự động |", "| Hạng mục đang làm |", "| Kiểm tra lượt này |", "| Lượt cuối |"):
    row = next((l for l in ledger.splitlines() if l.startswith(key)), None)
    print((row or key + " (no such row)")[:420])
i = ledger.index("Sau M2: M3")
print("SECTION 9:", ledger[i:i+1500])
print("lock file exists:", lock.exists())
print("head:", subprocess.run(["git", "-C", str(repo), "log", "--oneline", "-1"], capture_output=True, text=True, encoding="utf-8").stdout.strip()[:70])
print("dirty:", len(subprocess.run(["git", "-C", str(repo), "status", "--short"], capture_output=True, text=True).stdout.splitlines()))
