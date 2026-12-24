"""Second exploration: locate E1/E2 lines in the module doc, list their spans pre-patch; simulate patch and list spans post-patch."""
import json
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
W = Path(sys.argv[2])
MOD = "docs/INFLUENCE-OPERATIONS.md"
E1_OLD = "`AD-60` chưa đóng: mỗi phần đã được xác minh trên SQLite, trên nhánh PostgreSQL lab của tệp phép thử và bằng hành trình Chromium cục bộ; lượt đóng sẽ chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ rồi mới tuyên bố L3."
E2_OLD = "Chạy lại bộ đầy đủ xếp ở lượt đóng `AD-60`."
E1_NEW = "`AD-60` đóng ở mức L3 trong lab (ngày 15/12/2026): bộ PostgreSQL đầy đủ chạy lại ở lượt 113 trên cây `ec7f755`"
E2_NEW = "Bộ đầy đủ đã chạy lại ở lượt 113: 1229 đạt"


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


doc = read(MOD)
lines = doc.split("\n")
for i, line in enumerate(lines, 1):
    if E1_OLD in line or E2_OLD in line:
        print(f"pre  L{i}: backticks={re.findall(r'`([^`]+)`', line)} links={re.findall(r']\(([^)#]+)\)', line)}")
        print(f"      contains E1_OLD={E1_OLD in line} E2_OLD={E2_OLD in line}")
        print(f"      head: {line[:120]}")
patched = doc.replace(E1_OLD, E1_NEW + " ...").replace(E2_OLD, E2_NEW + " ...")
for i, line in enumerate(patched.split("\n"), 1):
    if E1_NEW in line or E2_NEW in line:
        print(f"post L{i}: backticks={re.findall(r'`([^`]+)`', line)}")
facts = json.loads((W / "evidence" / "AD-60" / "closing-facts-113.json").read_text(encoding="utf-8"))
print("facts code:", facts["code"], "head:", facts["head"])
# where are «Bộ đầy đủ có PostgreSQL» and mục 11 of the ledger
print("ledger has Bộ đầy đủ có PostgreSQL:", "Bộ đầy đủ có PostgreSQL" in subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8").stdout.replace("\r\n", "\n"))
print("MOD has sáu hành trình Chromium của hạng mục đạt trên nhánh lab (post):", False)
# pre-patch module doc statements from r112 to drop
print("MOD contains 'Pha thực thi (30 route,':", "Pha thực thi (30 route," in doc)
