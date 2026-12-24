"""Run 92: prove the checks catch seeded corruptions on a copy of the preview. Every occurrence is replaced, so a check that
counts exactly cannot be satisfied by a copy left elsewhere. A seed is caught when the checker named for it returns non-zero.
Usage: r92_seed.py <preview file> <phrase check script> <field check script>"""
import subprocess
import sys
import tempfile
from pathlib import Path

preview = Path(sys.argv[1]).read_text(encoding="utf-8")
PHRASES, FIELDS = Path(sys.argv[2]), Path(sys.argv[3])
CAPS = ["700", "500"]  # review caps of fields 10 and 11, passed to the field checker
# (name, checker, old, new)
SEEDS = [
    ("sheet heading missing", PHRASES, "### AD-60 · MKT-14 ngoài tín hiệu nghiệm thu trong sandbox", "### AD-60x · MKT-14 ngoài tín hiệu nghiệm thu trong sandbox"),
    ("second table of part one dropped", PHRASES, "(`influence_prospects`, `influence_prospect_decisions`", "(`influence_prospects`"),
    ("forward migration renamed", PHRASES, "`002_execution.sql`", "`001_briefs.sql`"),
    ("module document dropped", PHRASES, "`docs/INFLUENCE-OPERATIONS.md`", "`docs/INFLUENCE.md`"),
    ("AI capability claimed", PHRASES, "Hạng mục này không thêm năng lực AI", "Hạng mục này thêm năng lực AI"),
    ("corrupt counter 92", PHRASES, "| Lượt đã lấy khóa, tính dồn | 92 |", "| Lượt đã lấy khóa, tính dồn | 91 |"),
    ("corrupt counter since review 8", PHRASES, "| Lượt có tiến triển từ review 8 gần nhất | 2 |", "| Lượt có tiến triển từ review 8 gần nhất | 1 |"),
    ("item not opened", PHRASES, "DONE 23, OPEN 35, IN_PROGRESS 1, BLOCKED 3", "DONE 23, OPEN 36, IN_PROGRESS 0, BLOCKED 3"),
    ("corrupt schedule pair", PHRASES, "ở đầu lượt 91 và lượt 92", "ở đầu lượt 90 và lượt 92"),
    ("corrupt schedule check", PHRASES, "`automation_check.py` ở đầu lượt 93", "`automation_check.py` ở đầu lượt 92"),
    ("corrupt next work", PHRASES, "Việc kế: viết mã phần một của `AD-60`", "Việc kế: viết mã phần hai của `AD-60`"),
    ("corrupt floor commit", PHRASES, "`9f537d1`", "`0000000`"),
    ("corrupt floor numbers", PHRASES, "1189 thu thập, 737 đạt, 452 bỏ qua, 43 subtest", "1182 thu thập, 734 đạt, 448 bỏ qua, 43 subtest"),
    ("corrupt tree of the inventory", PHRASES, "b7aa6ab1ebfa89a746468a75ff35da73c60cb33c", "0000000000000000000000000000000000000000"),
    ("corrupt ledger read count", PHRASES, "(373 dòng không trống)", "(372 dòng không trống)"),
    ("a decision removed", PHRASES, "| Vòng tự động |", "| Vòng thủ công |"),
    ("corrupt next run in the journal", PHRASES, "Lượt 93: lấy khóa bằng mã `AD-60` và viết mã phần một", "Lượt 94: lấy khóa bằng mã `AD-60` và viết mã phần một"),
    ("decision count written as five", PHRASES, "Chung: ruff đạt", "Chung (sáu quyết định): ruff đạt"),
    ("journeys pointer dropped from field 10", PHRASES, "hành trình đầy đủ ở lưu trữ phần B", "hành trình đầy đủ ở lưu trữ phần D"),
    ("journey decision cut short", PHRASES, "chép vào trường 10 của phiếu ở lượt làm phần đó", "chép vào trường 11 của phiếu ở lượt làm phần đó"),
    ("field 10 grown past the cap", FIELDS, "Phần một: chuỗi đóng trên SQLite", "Phần một: chuỗi nghiệm thu đóng trên SQLite"),
    ("field 11 grown past the cap", FIELDS, "Dữ liệu thử gồm ít nhất ba ngành.", "Dữ liệu thử gồm ít nhất ba ngành khác nhau (fixture đa ngành, không chỉ một ngành, theo ghi chú của các lượt trước)."),
    ("a sheet field removed", FIELDS, "| 12. Security requirements |", "| Bỏ trường 12 |"),
]
caught = 0
with tempfile.TemporaryDirectory() as td:
    for name, checker, old, new in SEEDS:
        assert old in preview, name
        p = Path(td) / "seed.txt"
        p.write_text(preview.replace(old, new), encoding="utf-8")
        run = subprocess.run([sys.executable, "-X", "utf8", str(checker), str(p)] + (CAPS if checker == FIELDS else []), capture_output=True, text=True, encoding="utf-8")
        crashed = run.returncode != 0 and "Traceback" in run.stderr
        ok = run.returncode != 0 and not crashed
        caught += ok
        last = (run.stdout.strip().split("\n") or [""])[-1][:80]
        print(f"{'CAUGHT' if ok else 'MISSED' if not crashed else 'CRASH'} | {checker.name:16s} | {name} | rc={run.returncode} | {last}")
print(f"SEED PROOF: {caught}/{len(SEEDS)} caught")
sys.exit(0 if caught == len(SEEDS) else 1)
