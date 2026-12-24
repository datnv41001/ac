"""Run 113: replace the seventh line of summary-lines-113.txt (the count of dry runs comes from the files, by command)."""
import glob
import sys
from pathlib import Path

path = Path(sys.argv[1])
tmp = Path(sys.argv[2])
ran, stopped = [], []
for p in sorted(glob.glob(str(tmp / "r113-dry-*.out"))):
    (ran if "dry run complete" in Path(p).read_text(encoding="utf-8", errors="replace") else stopped).append(Path(p).name)
expected = [n for n in stopped if "the tree must be clean" in (tmp / n).read_text(encoding="utf-8", errors="replace")]
assert len(stopped) - len(expected) == 10 and len(expected) == 1, (ran, stopped)
lines = path.read_text(encoding="utf-8").split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("Công cụ ghi sổ:")]
assert len(hits) == 1
lines[hits[0]] = ("Công cụ ghi sổ: $W/tmp/r113.py, r113_b.sh. Lần chạy khô: " + str(len(ran) + len(stopped)) + " tệp xuất, " + str(len(ran)) + " chạy hết, " + str(len(stopped)) + " dừng: "
                  + str(len(stopped) - len(expected)) + " vì lỗi của công cụ (duyệt chuỗi theo ký tự, khóa sai, mỏ neo cũ, lỗi thụt lề sau một lần thay thế tự động) và 1 dừng đúng lúc cây còn bẩn vì nhánh hành trình đang ghi thư mục; "
                  "lần chạy khô cuối cùng còn ba lỗi của công cụ nữa được sửa tại chỗ trước khi chạy hết (mẫu dòng tổng kết thiếu subtest, so sánh nối chuỗi, thiếu giải nén bộ). "
                  "Hai lần chạy r113_b.sh dừng ở bước kiểm trước khi ghi vì hai phép so sánh sai của công cụ kiểm (danh sách rỗng có một phần tử trống; thứ tự thời gian của tệp); "
                  "lần thứ ba ghi được sổ và qua guard rồi dừng ở công cụ viết thông điệp commit (khóa pg_new): commit ghi sổ, sao lưu và nhả khóa chạy tiếp bằng các lệnh còn lại của kịch bản, theo đúng thứ tự.")
path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("line 7 rewritten from", len(ran) + len(stopped), "dry-run outputs")
