"""Run 111: copy evidence into $W/evidence/AD-60/ (the folder is shared by the runs of the item; every copy carries the run label and no
copy overwrites a file that is already there with other content), write summary-lines-111.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r111_evidence.py <repo> <W> <agent folder>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
PREFIX, RUN, CODE = "AD-60r", 111, "2932153"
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
    f"lock-{RUN}.txt": W / "logs" / f"{PREFIX}-lock.txt", f"model-before-{RUN}.txt": W / "logs" / f"{PREFIX}-model-before.txt",
    f"model-after-{RUN}.txt": W / "logs" / f"{PREFIX}-model-after.txt", f"automation-{RUN}.log": W / "logs" / f"{PREFIX}-automation.log",
    f"release-{RUN}.log": W / "logs" / f"{PREFIX}-release.log", f"backup-{RUN}.log": W / "logs" / f"{PREFIX}-backup.log",
    f"prewrite-{RUN}.txt": W / "tmp" / "r111-prewrite.out", f"doc-shape-{RUN}.txt": W / "logs" / f"{PREFIX}-docshape-doc.out",
    f"doc-shape-before-commit-{RUN}.txt": W / "logs" / f"{PREFIX}-docshape-pre.out", f"write-{RUN}.log": W / "logs" / f"{PREFIX}-write.out",
    f"runtime-check-{RUN}.txt": W / "tmp" / "r111-fpcheck.out", f"patch-{RUN}.txt": W / "tmp" / "r111-patch-write.out",
    f"document-diff-{RUN}.txt": W / "tmp" / "r111-doc-spans.out", f"anchors-{RUN}.txt": W / "tmp" / "r111-anchors.out",
}
copied = [put(name, source) for name, source in COPIES.items()]
assert not re.search(r"token[=:\s\"']+([0-9a-f]{16,})", text(E / f"lock-{RUN}.txt")), "token-like text in the lock copy"
# every attempt of the dry run keeps its own pair of files: the standard output under logs, the traceback (if any) under tmp
DRIES = sorted((p.name for p in (W / "logs").glob(f"{PREFIX}-dry-*.out")), key=lambda name: int(re.search(r"dry-(\d+)\.out", name).group(1)))
RAN = [name for name in DRIES if re.search(r"ledger lines \d+, archive lines \d+, lesson lines \d+, problems \d+", text(W / "logs" / name)) and "dry run complete" in text(W / "logs" / name)]
STOPPED = [name for name in DRIES if name not in RAN]
parts = []
N_SYNTAX = 0
for name in DRIES:
    n = re.search(r"dry-(\d+)\.out", name).group(1)
    err = W / "tmp" / f"r111-dry{n}-err.txt"
    trace = text(err) if err.exists() else ""
    N_SYNTAX += "SyntaxError" in trace
    stopped_how = "Traceback" in trace or "SyntaxError" in trace
    assert (name in RAN) == (not stopped_how), (name, err.exists())  # a run that stopped holds its traceback or its syntax error, a run that went through holds none
    how = "ran through" if name in RAN else ("stopped on a syntax error of the script, before any check ran" if "SyntaxError" in trace else "stopped on a check of the script")
    parts.append(f"===== {name} ({how}) =====\n{text(W / 'logs' / name)}{trace}")
dry = "".join(part if part.endswith("\n") else part + "\n" for part in parts)
fresh(f"dry-runs-{RUN}.log", dry)
copied.append(f"dry-runs-{RUN}.log")
# what changed between the last dry run read in full before the write (dry 14, with the reader's real numbers) and the real write
COMPARE = ("differences between the reading file of the last dry run read in full before the write (dry 14, with the reader's real numbers) and the reading file of the real write: "
           "the write time of the checkpoint row only (the character-level spans of that row follow; measured by r111_timecheck.py).\n\n===== word-level spans =====\n" + text(W / "tmp" / "r111-diff-prov-real-spans.txt") + "\n")
fresh(f"compare-{RUN}.txt", COMPARE)
copied.append(f"compare-{RUN}.txt")
for name, source in (
        (f"preview-{RUN}.txt", W / "tmp" / "r111_preview.txt"), (f"read-{RUN}.txt", W / "tmp" / "r111-readdelta-real.out"),
        (f"preview-provisional-{RUN}.txt", W / "tmp" / "r111_preview_prov.txt"), (f"read-last-dry-{RUN}.txt", W / "tmp" / "r111-readdelta-14.out"), (f"read-provisional-{RUN}.txt", W / "tmp" / "r111-readdelta-7.out"),
        (f"ledger-wrapped-{RUN}.txt", W / "tmp" / "r111-ledger-w.txt"), (f"commit-message-{RUN}.txt", W / "tmp" / "r111-commit-msg-records.txt"),
        (f"release-title-{RUN}.txt", W / "tmp" / "r111-release-title.txt"), (f"release-text-{RUN}.txt", W / "tmp" / "r111-release-text.txt"),
        (f"agent-{RUN}-read.txt", W / "tmp" / "r111-ledger-read.txt"), (f"remarks-{RUN}.txt", W / "tmp" / "r111-remarks.json"), (f"memory-head-{RUN}.txt", W / "tmp" / "r111-memory-head.txt")):
    put(name, source)
    copied.append(name)
# The metadata of the reader holds its whole prompt; the evidence keeps the usage keys only.
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
fresh(f"agent-{RUN}-metadata.json", json.dumps({k: meta[k] for k in ("agentId", "status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}, indent=1) + "\n")
copied.append(f"agent-{RUN}-metadata.json")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
assert facts["counters_after"] == [111, 109, 2, 27, 4, 12] and facts["code"] == CODE and facts["calls"]["calls"]["used"] == 0, (facts["counters_after"], facts["code"])
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("show", "--name-only", "--format=", CODE).split() == ["docs/INFLUENCE-OPERATIONS.md"]
assert git("rev-parse", "--short", "HEAD~2").strip() == "e3856c0" and git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 111 records:")
numstat = git("show", "--numstat", "--format=", "HEAD").strip().split("\n")
tools = sorted(p.name for p in (W / "tmp").glob("r111*.py"))
assert {"r111.py", "r111_patch_doc.py", "r111_doccheck.py", "r111_prewrite.py", "r111_spotcheck.py", "r111_seed.py", "r111_seeded.py", "r111_memory.py", "r111_evidence.py", "r111_hash_flow.py", "r111_receipt.py", "r111_labels.py"} <= set(tools), tools
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
labels = text(E / f"labels-{RUN}.txt").strip().split("\n")
release = [line for line in text(W / "logs" / f"{PREFIX}-release.log").split("\n") if "nhả khóa lúc" in line]
assert len(release) == 1, release
DN, K, PT, FPN, N, AG = facts["doc"], facts["counts"], facts["patch"], facts["fingerprint"], facts["facts"], facts["agent"]
spot = re.search(r"RESULT: spotcheck-111: (\d+) ok, (\d+) failed", text(E / "spotcheck-111.txt"))
seeded = re.search(r"RESULT: seeded clone: (\d+) failed = (\d+) caused by the four seeds \+ (\d+) commit identity; True", text(E / "spotcheck-111-seeded.txt"))
scan = re.search(r"files scanned (\d+) \| files holding the token 1 \['logs/AD-60r-run-begin.out'\]\r?\nSCAN clean", text(E / "token-scan-111.txt"))
final = re.search(r"files scanned (\d+) \| files holding the token 1 \['logs/AD-60r-run-begin.out'\]\r?\nSCAN clean", text(E / "token-scan-111-final.txt"))  # the scan made after the memory and feedback writes
assert spot and seeded and scan and final, (spot, seeded, scan, final)
lines = [
    f"Lượt {RUN} (AD-60r), hạng mục AD-60: tài liệu module `docs/INFLUENCE-OPERATIONS.md` cập nhật cho lối rút lại của dòng influence (migration mức 7, hợp đồng bảy mức, route `PUT …/outcomes/<id>/withdraw`, trạng thái `withdrawn`, "
    f"nút «Rút lại» của trang và sự kiện audit, hai hàm phép thử và node id ở mức 7, fingerprint mới, sàn và số đo của lượt 110); bỏ ranh giới còn mở «kết quả đã khai chưa rút lại được». Commit riêng trước guard; không đổi mã, không đổi phép thử. "
    "Số lấy từ tệp số đo của lượt (closing-facts-111.json) do script đọc từ log, không gõ tay.",
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} (một tệp). Commit ghi sổ: {git('log', '-1', '--format=%h %ci', 'HEAD').strip()} (ba tệp: sổ, lưu trữ, bài học; {len(numstat)} dòng tệp trong numstat).",
    f"Cách làm: mỏ neo in từ sổ và từ tệp thật bằng script (`r111_anchors.py`); bản vá {PT['patch_edits']} điểm sửa, mỗi mỏ neo khớp đúng một lần; mọi khác biệt của tài liệu đọc theo từng từ ({PT['diff_hunks']} khối, {PT['diff_spans']} đoạn; document-diff-{RUN}.txt) trước khi commit.",
    f"Kiểm tài liệu bằng lệnh (`$W/tmp/r111_doccheck.py`), chạy trên cây làm việc trước khi commit và trên cây đã commit sau đó, hai kết quả giống nhau: {DN['names_ok']}/{DN['names_total']} tên trong tài liệu có trong mã, {DN['statements_ok']} khẳng định đạt, {DN['statements_failed']} lỗi "
    f"({K['routes_brief']} route của brief, {K['routes_execution']} route của pha thực thi, {K['rls']} bảng bật RLS, {K['policies']} chính sách dòng, {K['triggers']} trigger, migration 7 thay {len(K['replaced'])} hàm, {K['tests']} hàm phép thử API, {K['journeys']} hành trình Chromium); "
    f"`doc_shape_check.py`: {K['shape_rows']} dòng bảng, {K['shape_open']} dòng hở. Không phép thử nào đọc tệp tài liệu này, nên không chạy test: cây mã bằng cây của sàn `4161326` ({facts['floor'][0]} thu thập, {facts['floor'][1]} đạt, {facts['floor'][2]} bỏ qua, {facts['floor'][3]} subtest, đo ở lượt 110).",
    "Gọi mô hình: 0 lần (đo trước và sau lượt bằng lệnh docker; container mô hình không chạy).",
    f"Chạy thử của script chốt: {len(DRIES)} lần ({len(RAN)} chạy hết; {len(STOPPED)} dừng: {len(STOPPED) - N_SYNTAX} bởi assert của chính script, {N_SYNTAX} bởi lỗi cú pháp của script trước khi kiểm nào chạy; xem dry-runs-{RUN}.log); bản tạm đọc trọn, khác biệt tới bản thật ở compare-{RUN}.txt. Kiểm trước khi ghi: PRE-WRITE OK: True.",
    f"Nhả khóa: {release[0]}",
    "Nhãn: " + " | ".join(labels),
    f"Tác tử đọc sổ (Explore, chỉ đọc): {N['lines']} dòng bọc, {AG['agent_tokens']} token, {AG['agent_tool_uses']} lần dùng công cụ, {AG['agent_seconds']} s; báo cáo lưu ở agent-{RUN}-read.txt bắt đầu từ dòng «LINES READ: {N['lines']}» (câu mở đầu của tác tử trước dòng đó không lưu); preview-provisional là bản tạm của dry run có số tạm cuối cùng (dry 8), read-provisional là bản đọc của dry 7, read-last-dry là bản đọc của dry 14 (dry run cuối đọc trọn trước khi ghi). Nhận xét của bản đọc kiểm bằng lệnh trước khi dùng (remarks-{RUN}.txt): {facts['remarks']['text']}",
    f"Spot check sổ đã commit: {spot.group(1)} đạt, {spot.group(2)} lỗi (spotcheck-{RUN}.txt); bản sao tạm có bốn lỗi cấy: {seeded.group(1)} phép đỏ = {seeded.group(2)} do bốn lỗi cấy + {seeded.group(3)} do nhận diện commit (spotcheck-{RUN}-seeded.txt).",
    f"Quét token sau khi nhả khóa: {scan.group(1)} tệp; quét lại sau khi ghi bộ nhớ và ghi chú phản hồi: {final.group(1)} tệp; token chỉ ở tệp run-begin.",
    "Giới hạn: tài liệu do chính phiên làm việc viết, chưa có người phản biện độc lập; AD-60 còn IN_PROGRESS (dòng MKT-14 ở hai tệp trạng thái, đóng L3); bộ PostgreSQL đầy đủ chưa chạy lại cho dòng influence ở phiên bản 7; "
    f"cục bộ trên main, chưa đẩy lên GitHub; sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), phiên chính đối chiếu bằng khác biệt với commit ghi sổ của lượt 110 và đọc từng dòng mình sửa.",
    f"Bằng chứng chép vào evidence/AD-60 với nhãn lượt {RUN}: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
print(f"evidence of run {RUN}: {len(copied)} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)")
