"""Run 106: copy evidence into $W/evidence/AD-60/ (the folder is shared by the runs of the item; every copy carries the run label and no
copy overwrites a file that is already there), write summary-lines-106.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r106_evidence.py <repo> <W> <agent folder>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-60m-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
    "lock-106.txt": "AD-60m-lock.txt", "model-before-106.txt": "AD-60m-model-before.txt", "model-after-106.txt": "AD-60m-model-after.txt",
    "automation-106.log": "AD-60m-automation.log", "fp-check-106.log": "AD-60m-fp-check.out", "ruff-106.log": "AD-60m-ruff.log",
    "journey-106-red-0-setup-error.log": "AD-60m-journey-red-0-setup-error.log", "journey-106-red-1.log": "AD-60m-journey-red-1.log", "journey-106-1.log": "AD-60m-journey-1.log",
    "journeys-106-all-1.log": "AD-60m-journeys-all-1.log", "journey-106-brief.log": "AD-60m-journey-brief.log", "default-106.log": "AD-60m-default.log",
    "release-106.log": "AD-60m-release.log", "backup-106.log": "AD-60m-backup.out",
}
copied = [put(name, W / "logs" / source) for name, source in COPIES.items()]
assert not re.search(r"token[=:\s\"']+([0-9a-f]{16,})", text(E / "lock-106.txt")), "token-like text in the lock copy"
dries = "".join(f"===== {name} =====\n{text(W / 'tmp' / name)}\n" for name in ("r106-dry0.out", "r106-dry1.out"))  # the provisional dry run and the real one
fresh("dry-runs-106.log", dries)
copied.append("dry-runs-106.log")
for name, source in (("preview-106.txt", W / "tmp" / "r106_preview.txt"), ("read-106.txt", W / "tmp" / "r106_read2.out"),
                     ("compare-106.txt", W / "tmp" / "r106_diffprev.out"), ("compare-write-106.txt", W / "tmp" / "r106_diffwrite.out"),
                     ("prewrite-106.txt", W / "tmp" / "r106-prewrite.out"), ("doc-shape-106.txt", W / "tmp" / "r106-docshape.out"),
                     ("write-106.log", W / "tmp" / "r106-write.out"), ("commit-message-106.txt", W / "tmp" / "r106-commit-msg.txt"),
                     ("agent-106-read.txt", W / "tmp" / "r106-ledger-read.txt")):
    copied.append(put(name, source))
# The metadata of the reader holds its whole prompt; the evidence keeps the usage keys only.
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
fresh("agent-106-metadata.json", json.dumps({k: meta[k] for k in ("agentId", "status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}, indent=1) + "\n")
copied.append("agent-106-metadata.json")
tools = sorted(p.name for p in (W / "tmp").glob("r106*.py"))
assert {"r106.py", "r106_spotcheck.py", "r106_evidence.py", "r106_hash_flow.py", "r106_receipt.py"} <= set(tools), tools
fresh("tools-106-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-106-{name}\n" for name in tools))
copied.append("tools-106-sha256.txt")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def verdict(name):
    hits = [line.strip() for line in text(W / "logs" / name).split("\n") if re.match(r"^\d+ (passed|failed|error)", line.strip())]
    assert len(hits) == 1, (name, hits)
    return hits[0]


labels = text(E / "labels-106.txt").strip().split("\n")
release = [line for line in text(W / "logs" / "AD-60m-release.log").split("\n") if "nhả khóa lúc" in line]
assert len(release) == 1, release
lines = [
    "Lượt 106 (AD-60m), hạng mục AD-60: quyết câu hỏi thiết kế về một kết quả đo đã khai bị sai (rút lại rồi khai lại; dòng quyết định ở lưu trữ phần B; yêu cầu ở trường 8 của phiếu, trước mã) "
    "và giao diện phần năm (đo lường kết quả của brief đã bàn giao) của trang #/influence. Ghi bằng script từ log và Git; không gõ số tay.",
    f"Commit tệp hạng mục: {git('log', '-1', '--format=%h %ci', '0a26104').strip()} (ba tệp: app/static/influence-desk.js, app/static/influence-desk.css, tests/browser_influence_execution.py); không có mã Python, không có fingerprint mới.",
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', 'HEAD').strip()} (ba tệp: sổ, lưu trữ, bài học).",
    f"Hành trình Chromium, lỗi dựng fixture (thiếu `indirect=True`, không phải bằng chứng đỏ): «{verdict('AD-60m-journey-red-0-setup-error.log')}» (journey-106-red-0-setup-error.log); đỏ trên trang cũ: «{verdict('AD-60m-journey-red-1.log')}» (journey-106-red-1.log); "
    f"xanh trên trang mới: «{verdict('AD-60m-journey-1.log')}» (journey-106-1.log); cả năm hành trình của tệp: «{verdict('AD-60m-journeys-all-1.log')}» (journeys-106-all-1.log); hành trình brief: «{verdict('AD-60m-journey-brief.log')}» (journey-106-brief.log).",
    f"Bộ mặc định trên SQLite, AMC_TEST_PG unset, cây sạch 0a26104: «{verdict('AD-60m-default.log')}» (default-106.log); sàn không đổi số.",
    f"Nhả khóa: {release[0]}",
    "Nhãn: " + " | ".join(labels),
    "Fingerprint runtime 259476d9cfb0 (214 trong tệp khóa) không đổi; auto_runtime_lock.py check = APPROVED; ruff đạt trên tệp hành trình.",
    "Giới hạn: bằng chứng phát triển trong lab (L3), không phải nghiệm thu; trang chưa rút lại được kết quả đã khai (mã của lối rút lại cần migration v7, làm ở lượt sau); "
    "một kết quả đã đối soát vẫn không có đường sửa (thuộc chủ dự án nếu cần); chưa có API liệt kê nhân viên của tenant cho editor; AD-60 còn IN_PROGRESS (tài liệu module, mã lối rút lại, đóng L3); "
    "cục bộ trên main, chưa đẩy lên GitHub; sổ đọc trọn bởi một tác tử chỉ đọc, phiên chính không đọc trọn sổ (đối chiếu bằng delta, đọc từng dòng cần sửa).",
    "Quan sát giữ nguyên từ lượt 103: CronList của phiên cho thấy cronExpr */30 trong khi lời gọi ghi 15 phút; không đổi, chỉ báo chủ dự án.",
    f"Bằng chứng chép vào evidence/AD-60 với nhãn lượt 106: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép); ảnh và số đo ở screens-106/.",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh("summary-lines-106.txt", summary)
print(f"evidence of run 106: {len(copied)} copies + summary-lines-106.txt; tools hashed: {len(tools)}")
