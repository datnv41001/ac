"""Report tracked files outside pytest's default names without importing test code."""
import argparse
import ast
from fnmatch import fnmatchcase
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "docs/AMC-TEST-DISCOVERY.md"
CUTOVER = "tests/check_studio_cutover.py"
EDITION = "tests/check_edition_actions.py"


def inspect_source(path):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    nodes = list(tree.body)
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            nodes.extend(node.body)
    count = sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name.startswith("test") for node in nodes)
    script = any(isinstance(node, ast.If) and "__main__" in ast.unparse(node.test)
                 for node in tree.body)
    return count, script


def inventory(root):
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "tests/*.py"], cwd=root
    ).decode("utf-8").split("\0")
    ci = (root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    ci = "\n".join(line.split(" #", 1)[0] for line in ci.splitlines()
                   if not line.lstrip().startswith("#")).replace("\\\n", " ")
    direct = set(re.findall(r"""(?<![\w./-])tests/[\w./-]+\.py(?=::|[\s'")]|$)""", ci))
    for name in sorted(filter(None, paths)):
        if any(fnmatchcase(Path(name).name, pat) for pat in ("test_*.py", "*_test.py")):
            continue
        count, script = inspect_source(root / name)
        status = "Trực tiếp" if name in direct else "Chưa thấy" if count else "—"
        command = f"python -m pytest -q -rs {name}" if count else ""
        if not count and (script or name in direct):
            command = f"python {name}"
        if name == EDITION:
            # The old_api fixture is supplied by PredecessorClient, not conftest.
            command = f"python {CUTOVER} --from-version 3"
            if (name not in direct and command in ci
                    and name in (root / CUTOVER).read_text(encoding="utf-8")):
                status = "Gián tiếp"
        yield name, count, status, command


def render(rows):
    rows = list(rows)
    tests = [row for row in rows if row[1]]
    lines = [
        "# AD-38 · Tệp ngoài mẫu mặc định của pytest", "",
        f"Trong {len(rows)} tệp Python ngoài hai mẫu `test_*.py` và `*_test.py`, "
        f"{len(tests)} tệp khai báo {sum(row[1] for row in tests)} hàm kiểm thử.", "",
        "| Đối chiếu [ci.yml](../.github/workflows/ci.yml) | Tệp có phép thử | Hàm |",
        "|---|---:|---:|",
    ]
    for status in ("Chưa thấy", "Trực tiếp", "Gián tiếp"):
        counts = [row[1] for row in tests if row[2] == status]
        lines.append(f"| {status} | {len(counts)} | {sum(counts)} |")
    lines.extend([
        "", "Đếm khai báo bằng AST ở cấp mô-đun và lớp `Test*`, chưa nhân theo tham số. "
        "Trực tiếp nghĩa là CI ghi đường dẫn tệp. Bộ lọc và điều kiện chạy có thể giới hạn số ca. "
        "Đã đối chiếu riêng lời gọi gián tiếp từ Studio v3. Các lời gọi động khác có thể chưa được nhận diện.",
        "", "Lệnh chạy từ gốc kho. Với trình duyệt cần Chromium và môi trường thử tương ứng. "
        "Xem cấu hình `compose-browser` và `api-tests` trong CI. Chỉ dùng PostgreSQL lab đã migration. "
        "`browser_research_instruction.py` gọi PostgreSQL kể cả khi chưa bật `AMC_TEST_PG`. "
        "Kiểm tra `AMC_TEST_PG`, `AMC_BROWSER_TEST_URL`, `AMC_BROWSER_MAILBOX_PROJECT` và quyền trước khi chạy. "
        "Nhóm chiến lược dùng mô hình cần phê duyệt tài nguyên, `AMC_LOCAL_MODEL_URL` và đường dẫn bằng chứng phù hợp. "
        "Với script, bảng chỉ ghi điểm vào. Xem đối số và biến môi trường trước khi chạy trong lab cách ly. "
        "Chỉ dùng cơ sở dữ liệu thử dùng một lần cho chuyển đổi. Dấu — biểu thị không có tham chiếu trực tiếp hoặc tệp hỗ trợ.",
        "", "Tạo lại bằng `python scripts/test_discovery_inventory.py --write`. "
        "Dùng `--check` để phát hiện thay đổi sau khi đưa tệp mới vào Git.",
    ])
    for title, group in (
        ("Chưa thấy cổng CI, ưu tiên theo số hàm",
         sorted((r for r in tests if r[2] == "Chưa thấy"), key=lambda r: (-r[1], r[0]))),
        ("Đã thấy cổng CI", [r for r in tests if r[2] != "Chưa thấy"]),
        ("Script và tệp hỗ trợ", [r for r in rows if not r[1]]),
    ):
        lines.extend(["", "## " + title, "", "| Tệp | Hàm | CI | Lệnh cục bộ hoặc điểm vào |",
                      "|---|---:|---|---|"])
        for name, count, status, command in group:
            entry = f"`{command}`" if command else "—"
            lines.append(f"| `{name}` | {count} | {status} | {entry} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = render(inventory(ROOT))
    if args.write:
        REPORT.write_text(report, encoding="utf-8", newline="\n")
    elif args.check:
        if not REPORT.exists() or REPORT.read_text(encoding="utf-8") != report:
            sys.exit("Cần cập nhật docs/AMC-TEST-DISCOVERY.md bằng --write.")
    else:
        sys.stdout.buffer.write(report.encode("utf-8"))


if __name__ == "__main__":
    main()
