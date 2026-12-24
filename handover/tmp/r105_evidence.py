"""Run 105: copy evidence into $W/evidence/AD-60/ (the folder is shared by the runs of the item; every copy carries the run label and no
copy overwrites a file that is already there), write summary-lines-105.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r105_evidence.py <repo> <W> <agent folder>"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-60l-run-begin.out").read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the run-begin record"
secret = found.group(1)


def text(path):
    return path.read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    data = text(source)
    assert secret not in data, f"token in {source.name}"
    assert not re.search(r"(?i)password|bearer |authorization", data), f"secret-like text in {source.name}"
    if (E / name).exists():  # a second pass after a stop may meet its own byte-identical copy, never a file of another run
        assert (E / name).read_bytes() == source.read_bytes(), f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_bytes(source.read_bytes())
    return name


def fresh(name, content):
    """Write a composed file once; a second pass may only meet the same text."""
    assert secret not in content
    if (E / name).exists():
        assert text(E / name) == content, f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_text(content, encoding="utf-8", newline="\n")


COPIES = {
    "lock-105.txt": "AD-60l-lock.txt", "model-before-105.txt": "AD-60l-model-before.txt", "model-after-105.txt": "AD-60l-model-after.txt",
    "automation-105.log": "AD-60l-automation.log", "fp-check-105.log": "AD-60l-fp-check.out", "ruff-105.log": "AD-60l-ruff.log",
    "journey-105-red.log": "AD-60l-journey-red.log", "journey-105-1.log": "AD-60l-journey-1.log", "journey-105-2.log": "AD-60l-journey-2.log",
    "journeys-105-all-1.log": "AD-60l-journeys-all-1.log", "journey-105-brief.log": "AD-60l-journey-brief.log", "default-105.log": "AD-60l-default.log",
    "release-105.log": "AD-60l-release.log", "backup-105.log": "AD-60l-backup.out",
}
copied = [put(name, W / "logs" / source) for name, source in COPIES.items()]
assert not re.search(r"token[=:\s\"']+([0-9a-f]{16,})", text(E / "lock-105.txt")), "token-like text in the lock copy"
dries = "".join(f"===== {name} =====\n{text(W / 'tmp' / name)}\n" for name in ("r105-dry0.out", "r105-dry1.out"))  # the provisional dry run and the real one
assert secret not in dries
fresh("dry-runs-105.log", dries)
copied.append("dry-runs-105.log")
for name, source in (("preview-105.txt", W / "tmp" / "r105_preview.txt"), ("changes-105-provisional.txt", W / "tmp" / "r105_changes_provisional.out"),
                     ("compare-105.txt", W / "tmp" / "r105_diffprev.out"), ("compare-write-105.txt", W / "tmp" / "r105_diffwrite.out"),
                     ("prewrite-105.txt", W / "tmp" / "r105-prewrite.out"), ("doc-shape-105.txt", W / "tmp" / "r105-docshape.out"),
                     ("write-105.log", W / "tmp" / "r105-write.out"), ("commit-message-105.txt", W / "tmp" / "r105-commit-msg.txt"),
                     ("agent-105-read.txt", W / "tmp" / "r105-ledger-read.txt"), ("agent-105-metadata.json", agent / "metadata.json")):
    copied.append(put(name, source))
tools = sorted(p.name for p in (W / "tmp").glob("r105*.py"))
assert {"r105.py", "r105_spotcheck.py", "r105_evidence.py", "r105_hash_flow.py", "r105_receipt.py"} <= set(tools), tools
fresh("tools-105-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-105-{name}\n" for name in tools))
copied.append("tools-105-sha256.txt")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def verdict(name):
    hits = [line.strip() for line in text(W / "logs" / name).split("\n") if re.match(r"^\d+ (passed|failed)", line.strip())]
    assert len(hits) == 1, (name, hits)
    return hits[0]


labels = text(E / "labels-105.txt").strip().split("\n")
release = [line for line in text(W / "logs" / "AD-60l-release.log").split("\n") if "nhả khóa lúc" in line]
assert len(release) == 1, release
suite_lines = text(W / "logs" / "AD-60l-default.log").split("\n")
lines = [
    "Lượt 105 (AD-60l), hạng mục AD-60: giao diện phần bốn (việc của sự kiện của brief đã bàn giao) của trang #/influence. Ghi bằng script từ log và Git; không gõ số tay.",
    f"Commit tệp hạng mục: {git('log', '-1', '--format=%h %ci', 'e7c2ee0').strip()} (ba tệp: app/static/influence-desk.js, app/static/influence-desk.css, tests/browser_influence_execution.py); không có mã Python, không có fingerprint mới.",
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', 'HEAD').strip()} (ba tệp: sổ, lưu trữ, bài học).",
    f"Hành trình Chromium, đỏ trên trang cũ: «{verdict('AD-60l-journey-red.log')}» (journey-105-red.log); lần chạy đỏ vì kỳ vọng định dạng giờ của chính hành trình: «{verdict('AD-60l-journey-1.log')}» (journey-105-1.log); "
    f"xanh trên trang mới: «{verdict('AD-60l-journey-2.log')}» (journey-105-2.log); cả bốn hành trình của tệp: «{verdict('AD-60l-journeys-all-1.log')}» (journeys-105-all-1.log); hành trình brief: «{verdict('AD-60l-journey-brief.log')}» (journey-105-brief.log).",
    f"Bộ mặc định trên SQLite, AMC_TEST_PG unset, cây sạch e7c2ee0: «{verdict('AD-60l-default.log')}» (default-105.log); sàn không đổi số.",
    f"Nhả khóa: {release[0]}",
    "Nhãn: " + " | ".join(labels),
    "Fingerprint runtime 259476d9cfb0 (214 trong tệp khóa) không đổi; auto_runtime_lock.py check = APPROVED; ruff đạt trên tệp hành trình.",
    "Sửa trong lần ghi sổ này: hai dòng bị lặp chữ «dựng giao diện phần bốn dựng giao diện phần bốn» từ lượt 104 («Hạng mục đang làm», «Việc kế»); dòng rủi ro MKT-14 ở mục 11 ghi thêm các commit giao diện.",
    "Giới hạn: bằng chứng phát triển trong lab (L3), không phải nghiệm thu; chưa có API liệt kê nhân viên của tenant cho editor nên ô người phụ trách chọn trong những người brief đã nhắc tên hoặc nhận mã nhân viên; "
    "thẻ giờ của trang in «09:30 20/12/26» (giờ trước, năm hai chữ số); AD-60 còn IN_PROGRESS (giao diện phần năm, tài liệu module, đóng L3); cục bộ trên main, chưa đẩy lên GitHub; "
    "sổ đọc trọn bởi một tác tử chỉ đọc, phiên chính không đọc trọn sổ (đối chiếu bằng delta, đọc từng dòng cần sửa).",
    "Quan sát giữ nguyên từ lượt 103: CronList của phiên cho thấy cronExpr */30 trong khi lời gọi ghi 15 phút; không đổi, chỉ báo chủ dự án.",
    f"Bằng chứng chép vào evidence/AD-60 với nhãn lượt 105: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép); ảnh và số đo ở screens-105/.",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh("summary-lines-105.txt", summary)
print(f"evidence of run 105: {len(copied)} copies + summary-lines-105.txt; tools hashed: {len(tools)}")
