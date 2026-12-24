"""Exploration for r114: find the AD-60 lines and check the seven anchors exist exactly once at HEAD of the clone."""
import json
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
W = Path(sys.argv[2])
MOD, IMPL, PR9 = "docs/INFLUENCE-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"


def read(name):
    return (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


E1_OLD = "`AD-60` chưa đóng: mỗi phần đã được xác minh trên SQLite, trên nhánh PostgreSQL lab của tệp phép thử và bằng hành trình Chromium cục bộ; lượt đóng sẽ chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ rồi mới tuyên bố L3."
E2_OLD = "Chạy lại bộ đầy đủ xếp ở lượt đóng `AD-60`."
E3_OLD = "pha thực thi của brief đang làm ở mục `AD-60` (đã có mã của năm phần và lối rút lại, chưa đóng).**"
E4_OLD = "pha thực thi của brief đã có mã của năm phần và lối rút lại, đang đóng ở mức L3 (mục `AD-60`) |"
E5_OLD = "(mục `AD-60`, đang làm: phép thử API đạt trên SQLite và trên nhánh PostgreSQL lab của tệp phép thử ở từng phần, chưa chạy lại bộ PostgreSQL đầy đủ); chưa nghiệm thu."
E6_OLD = "Pha thực thi của brief đã bàn giao (mục `AD-60`, đang làm, vòng tự động nội bộ ngày 15/12/2026;"
E7_OLD = "pha thực thi (mục `AD-60`, đang làm): [API](../app/influence_execution.py)"
E1_NEW = "`AD-60` đóng ở mức L3 trong lab (ngày 15/12/2026): bộ PostgreSQL đầy đủ chạy lại ở lượt 113 trên cây `ec7f755` với 1229 đạt, 3 lỗi đã biết của AD-44, 0 lỗi mới; sáu hành trình Chromium của hạng mục đạt trên nhánh lab; ba hành trình của module khác đỏ ở kiểm độ tương phản và hành trình thanh toán đỏ không ổn định, đã ghi ở mục 11 của sổ điều hành."
E2_NEW = "Bộ đầy đủ đã chạy lại ở lượt 113: 1229 đạt, 3 lỗi đã biết của AD-44, 6 bỏ qua, 0 lỗi mới (dòng «Bộ đầy đủ có PostgreSQL» của sổ điều hành)."
E3_NEW = "pha thực thi của brief đóng ở mức L3 trong lab ở mục `AD-60` (ngày 15/12/2026).**"
E4_NEW = "pha thực thi của brief đã có mã của năm phần và lối rút lại, đóng ở mức L3 trong lab (mục `AD-60`, ngày 15/12/2026) |"
E5_NEW = "(mục `AD-60`, đóng ở mức L3 trong lab ngày 15/12/2026: phép thử API đạt trên SQLite và trên nhánh PostgreSQL lab ở từng phần, bộ PostgreSQL đầy đủ chạy lại ở lượt 113 với 0 lỗi mới); chưa nghiệm thu."
E6_NEW = "Pha thực thi của brief đã bàn giao (mục `AD-60`, đóng ở mức L3 trong lab, vòng tự động nội bộ ngày 15/12/2026;"
E7_NEW = "pha thực thi (mục `AD-60`, đóng ở mức L3 trong lab ngày 15/12/2026): [API](../app/influence_execution.py)"
EDITS = [(MOD, "E1", E1_OLD, E1_NEW), (MOD, "E2", E2_OLD, E2_NEW), (IMPL, "E3", E3_OLD, E3_NEW),
         (IMPL, "E4", E4_OLD, E4_NEW), (IMPL, "E5", E5_OLD, E5_NEW), (IMPL, "E6", E6_OLD, E6_NEW), (PR9, "E7", E7_OLD, E7_NEW)]
docs = {n: read(n) for n in (MOD, IMPL, PR9)}
for name, tag, old, new in EDITS:
    print(tag, name, "old x", docs[name].count(old), "| new already:", docs[name].count(new))
for name, text in docs.items():
    where = [i for i, line in enumerate(text.split("\n"), 1) if "AD-60" in line]
    print(name, "AD-60 lines:", where)
    for i in where:
        line = text.split("\n")[i - 1]
        import re
        print(f"  L{i} len={len(line)} backticks={re.findall(r'`([^`]+)`', line)} links={re.findall(r']\(([^)#]+)\)', line)}")
facts = json.loads((W / "evidence" / "AD-60" / "closing-facts-113.json").read_text(encoding="utf-8"))
print("facts:", facts["pg"]["pg_passed"], facts["pg"]["pg_failed"], facts["pg"]["pg_skipped"], len(facts["pg"]["new"]), facts["code"])
print("eol MOD", b"\r\n" in (repo / MOD).read_bytes(), "IMPL", b"\r\n" in (repo / IMPL).read_bytes(), "PR9", b"\r\n" in (repo / PR9).read_bytes())
for name in (MOD, IMPL, PR9):
    head = git("show", f"HEAD:{name}").replace("\r\n", "\n")
    print(name, "worktree==HEAD:", head == docs[name])
