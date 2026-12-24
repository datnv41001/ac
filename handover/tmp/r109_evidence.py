"""Run 109: copy evidence into $W/evidence/AD-60/ (the folder is shared by the runs of the item; every copy carries the run label and no
copy overwrites a file that is already there with other content), write summary-lines-109.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Run again after late tools (delete tools-109-sha256.txt and summary-lines-109.txt first).
Usage: r109_evidence.py <repo> <W> <agent folder>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
PREFIX, RUN, CODE = "AD-60p", 109, "aa8953a"
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / f"{PREFIX}-run-begin.out").read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the run-begin record"
secret = found.group(1)


def text(path):
    return path.read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    data = text(source)
    assert secret not in data, f"token in {source.name}"
    assert not re.search(r"(?i)password|bearer |authorization", data), f"secret-like text in {source.name}"
    if (E / name).exists():  # a second pass may meet its own byte-identical copy, never a file of another run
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
    f"lock-{RUN}.txt": f"{PREFIX}-lock.txt", f"model-before-{RUN}.txt": f"{PREFIX}-model-before.txt", f"model-after-{RUN}.txt": f"{PREFIX}-model-after.txt",
    f"automation-{RUN}.log": f"{PREFIX}-automation.log", f"release-{RUN}.log": f"{PREFIX}-release.log", f"backup-{RUN}.log": f"{PREFIX}-backup.out",
    f"prewrite-{RUN}.txt": f"{PREFIX}-prewrite.out", f"doc-shape-{RUN}.txt": f"{PREFIX}-docshape.out", f"write-{RUN}.log": f"{PREFIX}-write.out",
    f"red-{RUN}.log": f"{PREFIX}-red.log", f"sqlite-first-{RUN}.log": f"{PREFIX}-sqlite-1.log", f"sqlite-3-{RUN}.log": f"{PREFIX}-sqlite-3.log",
    f"sqlite-final-{RUN}.log": f"{PREFIX}-sqlite-final.log", f"sqlite-final-reasons-{RUN}.log": f"{PREFIX}-sqlite-final-rs.log",
    f"lab-first-{RUN}.log": f"{PREFIX}-lab-1.log", f"lab-{RUN}.log": f"{PREFIX}-lab-2.log", f"lab-reinstall-{RUN}.log": f"{PREFIX}-lab-reinstall.log",
    f"lab-versions-{RUN}.log": f"{PREFIX}-lab-versions.log", f"mutations-{RUN}.log": f"{PREFIX}-mutations.log", f"widths-{RUN}.log": f"{PREFIX}-widths.log",
    f"inventory-{RUN}.log": f"{PREFIX}-inventory.log", f"ruff-{RUN}.log": f"{PREFIX}-ruff.log", f"default-{RUN}.log": f"{PREFIX}-default.log",
    f"fingerprint-check-committed-{RUN}.txt": f"{PREFIX}-fp-check-committed.out", f"lab-migrate-{RUN}.log": f"{PREFIX}-lab-migrate.log", f"lab-migrate-2-{RUN}.log": f"{PREFIX}-lab-migrate-2.log",
}
copied = [put(name, W / "logs" / source) for name, source in COPIES.items()]
assert not re.search(r"token[=:\s\"']+([0-9a-f]{16,})", text(E / f"lock-{RUN}.txt")), "token-like text in the lock copy"
DRIES = sorted((p.name for p in (W / "logs").glob(f"{PREFIX}-dry-*.out")), key=lambda name: int(re.search(r"dry-(\d+)\.out", name).group(1)))
# every attempt of the dry run keeps its own log: one that ran through writes the summary line of the closing library, one that stopped holds a traceback
RAN = [name for name in DRIES if re.search(r"ledger lines \d+, archive lines \d+, lesson lines \d+, problems \d+", text(W / "logs" / name)) and "dry run complete" in text(W / "logs" / name)]
STOPPED = [name for name in DRIES if name not in RAN]
assert DRIES and RAN and len(RAN) + len(STOPPED) == len(DRIES) and all("Traceback" in text(W / "logs" / name) for name in STOPPED), (DRIES, RAN, STOPPED)
REAL = RAN[-1:]  # the last dry run that ran through read the measured suite log; the ones before it read the marked placeholder
assert REAL and REAL[0] == DRIES[-1], (REAL, DRIES[-1])
dries = "".join(f"===== {name} =====\n{text(W / 'logs' / name)}\n" for name in DRIES)
fresh(f"dry-runs-{RUN}.log", dries)
copied.append(f"dry-runs-{RUN}.log")
COMPARE = "diff of the reading file of the last provisional dry run (11, placeholder numbers equal to the measured ones) against the reading file of the real write\n"
compare = text(W / "tmp" / "r109-readdelta-prov-real.diff")
COMPARE += ("0 differing lines: the two reading files are identical\n" if not compare.strip() else compare)
fresh(f"compare-{RUN}.txt", COMPARE)
copied.append(f"compare-{RUN}.txt")
for name, source in (
        (f"preview-{RUN}.txt", W / "tmp" / "r109_preview.txt"), (f"read-{RUN}.txt", W / "tmp" / "r109-readdelta-real.out"), (f"preview-provisional-{RUN}.txt", W / "tmp" / "r109_preview_dry11.txt"),
        (f"read-provisional-{RUN}.txt", W / "tmp" / "r109-readdelta-11.out"), (f"ledger-wrapped-{RUN}.txt", W / "tmp" / "r109-ledger-w.txt"),
        (f"commit-message-{RUN}.txt", W / "tmp" / "r109-commit-msg.txt"), (f"release-title-{RUN}.txt", W / "tmp" / "r109-release-title.txt"), (f"release-text-{RUN}.txt", W / "tmp" / "r109-release-text.txt"),
        (f"agent-{RUN}-read.txt", W / "tmp" / "r109-ledger-read.txt"), (f"checks-{RUN}.txt", W / "tmp" / "r109-docstale.out"), (f"memory-head-{RUN}.txt", W / "tmp" / "r109-memory-head.txt")):
    put(name, source)
    copied.append(name)
# The metadata of the reader holds its whole prompt; the evidence keeps the usage keys only.
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
fresh(f"agent-{RUN}-metadata.json", json.dumps({k: meta[k] for k in ("agentId", "status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}, indent=1) + "\n")
copied.append(f"agent-{RUN}-metadata.json")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
assert facts["counters_after"] == [109, 107, 2, 27, 2, 10] and facts["code"] == CODE and facts["calls"]["calls"]["used"] == 0, (facts["counters_after"], facts["code"])
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("show", "--name-only", "--format=", CODE).split() == sorted(facts["files"]), (git("rev-parse", "--short", "HEAD~1").strip(), len(facts["files"]))
numstat = git("show", "--numstat", "--format=", "HEAD").strip().split("\n")
tools = sorted(p.name for p in (W / "tmp").glob("r109*.py"))
assert {"r109.py", "r109_mutate.py", "r109_reinstall.py", "r109_widths.py", "r109_prewrite.py", "r109_spotcheck.py", "r109_memory.py", "r109_feedback.py", "r109_evidence.py", "r109_hash_flow.py", "r109_receipt.py", "r109_labels.py"} <= set(tools), tools
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
labels = text(E / f"labels-{RUN}.txt").strip().split("\n")
release = [line for line in text(W / "logs" / f"{PREFIX}-release.log").split("\n") if "nhả khóa lúc" in line]
assert len(release) == 1, release
T, F, N = facts["tests"], facts["fingerprint"], facts["facts"]
lines = [
    f"Lượt {RUN} (AD-60p), hạng mục AD-60: mã lối rút lại của một kết quả đã khai (migration `migrations/influence/007_withdrawal.sql` đưa dòng influence lên phiên bản 7, "
    f"route `PUT …/outcomes/<id>/withdraw` với `reason` và `expected_version`, hợp đồng `[1, 2, 3, 4, 5, 6, 7]`, mirror SQLite trong model, hai hàm phép thử mới), commit riêng trước guard. "
    "Số lấy từ tệp số đo của lượt (closing-facts-109.json) do script đọc từ log, không gõ tay.",
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} (tám tệp). Commit ghi sổ: {git('log', '-1', '--format=%h %ci', 'HEAD').strip()} (ba tệp: sổ, lưu trữ, bài học; {len(numstat)} dòng tệp trong numstat).",
    f"Test: hai phép thử mới đỏ trên mã cũ ({T['red'][0]} lỗi, chưa có route), xanh trên SQLite; lần chạy SQLite đầu của cả hai tệp dừng ở lỗi của chính phép thử ({T['sqlite_first'][0]} lỗi, {T['sqlite_first'][1]} đạt), sửa phép thử; "
    f"lần cuối trên SQLite {T['sqlite'][1]} đạt, {T['sqlite'][2]} bỏ qua; PostgreSQL lab lần đầu {T['lab_first'][0]} lỗi, {T['lab_first'][1]} đạt (lab bắt một lỗi của migration: trigger đọc ba cột mới không có `NEW.`, 500 thay vì 409), "
    f"sửa migration, gỡ đối tượng nháp khỏi lab ({facts['draft_rows']} dòng thử bị xóa), ghi fingerprint lần hai, migrate lại; lần sau {T['lab'][1]} đạt; đột biến trên lab {T['mutations'][0]}/{T['mutations'][1]} bị bắt; "
    f"kiểm kê 1 đạt; {T['varchar']} cột varchar đạt; ruff đạt.",
    f"Bộ mặc định trên cây sạch `{CODE}`: {facts['floor'][0]} thu thập, {facts['floor'][1]} đạt, {facts['floor'][2]} bỏ qua, 0 lỗi, {facts['floor'][3]} subtest đạt ({facts['default']['seconds']} s), sàn mới "
    f"(+{facts['floor_growth'][0]} đạt, +{facts['floor_growth'][1]} bỏ qua so với {facts['old_floor'][1]}/{facts['old_floor'][2]}); chạy chung với một phiên khác đang dựng video trên cùng máy nên chậm hơn các lượt trước.",
    f"Fingerprint runtime: `{F}` ({facts['fingerprint_count']} trong tệp khóa; bản nháp `{facts['fingerprint_draft']}` ghi trước khi vào lab); cây đã commit kiểm lại bằng lệnh: cùng fingerprint, `RESULT: APPROVED`.",
    f"Chạy thử của script chốt: {len(DRIES)} lần ({len(RAN)} chạy hết, {len(STOPPED)} dừng bởi assert của chính script; {len(RAN) - len(REAL)} lần tạm đọc số dự kiến của bộ mặc định, {len(REAL)} lần đọc số đo thật); "
    f"bản xem xét tạm và bản thật đối chiếu bằng diff tệp đọc (compare-{RUN}.txt). Kiểm trước khi ghi chạy hai lần: lần đầu dừng ở kỳ vọng sai của chính phép kiểm "
    f"(đếm 432 dòng khác rỗng thay vì {facts['lines']} dòng như tác tử đọc: dòng trống ở giữa cũng là dòng), sửa rồi đạt.",
    f"Nhả khóa: {release[0]}",
    "Nhãn: " + " | ".join(labels),
    f"Tác tử đọc sổ (Explore, chỉ đọc): {meta['totalTokens']} token, {meta['totalToolUseCount']} lần dùng công cụ, {meta['totalDurationMs'] // 1000} s; báo cáo lưu nguyên văn ở agent-{RUN}-read.txt. "
    "Sáu nhận xét của bản đọc kiểm bằng lệnh trước khi dùng: một đúng (nhãn giờ của lượt 98 ở «Lịch»: đã sửa thành giờ ghi 21:27), "
    "ba không phải lỗi (giờ ở các đoạn «Trước đó» của «Sàn test» là giờ chạy bộ mặc định; hai dòng mục 10 đã có dòng chú thích kế tiếp; «509 dòng bọc» là số đo của lượt 108), "
    "hai đã biết («6/6 đột biến» của phần hai có chú thích «từ lượt 95»; số trung bình của bản rà 32 ở lưu trữ).",
    "Giới hạn: mã do chính phiên làm việc viết, chưa có người phản biện độc lập; AD-60 còn IN_PROGRESS (nút «Rút lại» của trang, bước hành trình, tài liệu module chưa nói lối rút lại, dòng MKT-14 ở hai tệp trạng thái, đóng L3); "
    "bộ PostgreSQL đầy đủ chưa chạy lại cho dòng influence ở phiên bản 7 (chỉ hai tệp phép thử của dòng); cục bộ trên main, chưa đẩy lên GitHub; "
    f"sổ đọc trọn bởi một tác tử chỉ đọc ({facts['lines']} dòng bọc), phiên chính đối chiếu bằng khác biệt với commit ghi sổ của lượt 108 và đọc từng dòng mình sửa.",
    f"Bằng chứng chép vào evidence/AD-60 với nhãn lượt {RUN}: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
print(f"evidence of run {RUN}: {len(copied)} copies incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped; {len(REAL)} real)")
