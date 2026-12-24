"""Run 112: copy evidence into $W/evidence/AD-60/ (the folder is shared by the runs of the item; every copy carries the run label and no
copy overwrites a file that is already there with other content), write summary-lines-112.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r112_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E, T, L = W / "evidence" / "AD-60", W / "tmp", W / "logs"
PREFIX, RUN, CODE = "AD-60s", 112, "e781faa"
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (L / f"{PREFIX}-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


COPIES = {
    f"lock-{RUN}.txt": L / f"{PREFIX}-lock.txt", f"model-before-{RUN}.txt": L / f"{PREFIX}-model-before.txt", f"model-after-{RUN}.txt": L / f"{PREFIX}-model-after.txt",
    f"automation-{RUN}.log": L / f"{PREFIX}-automation.log", f"release-{RUN}.log": L / f"{PREFIX}-release.log", f"backup-{RUN}.log": L / f"{PREFIX}-backup.log",
    f"prewrite-{RUN}.txt": T / "r112-prewrite.out", f"doc-shape-{RUN}.txt": L / f"{PREFIX}-docshape-doc.out", f"doc-shape-before-commit-{RUN}.txt": L / f"{PREFIX}-docshape-pre.out",
    f"doc-shape-records-{RUN}.txt": L / f"{PREFIX}-docshape.out", f"write-{RUN}.log": L / f"{PREFIX}-write.out", f"runtime-check-{RUN}.txt": T / "r112-fpcheck.out",
    f"patch-{RUN}.txt": T / "r112-patch-write.out", f"document-diff-{RUN}.txt": T / "r112-doc-spans.out", f"anchors-{RUN}.txt": T / "r112-anchors.out",
    f"doccheck-before-commit-{RUN}.txt": T / "r112-doccheck-pre.out", f"rehearsal-patch-{RUN}.txt": T / "r112-rehearsal-patch.out",
    f"rehearsal-doccheck-{RUN}.txt": T / "r112-rehearsal-doccheck.out", f"rehearsal-shape-{RUN}.txt": T / "r112-rehearsal-shape.out",
    f"rehearsal-dry-{RUN}.txt": T / "r112-rehearsal-dry.txt", f"rehearsal-preview-{RUN}.txt": T / "r112-rehearsal-preview.txt",
    f"rehearsal-read-{RUN}.txt": T / "r112-rehearsal-read-final.txt", f"preview-{RUN}.txt": T / "r112_preview.txt", f"read-{RUN}.txt": T / "r112-read-real-cut.txt",
    f"ledger-wrapped-{RUN}.txt": T / "r112-ledger-w.txt", f"commit-message-doc-{RUN}.txt": T / "r112-commit-msg-doc.txt", f"commit-message-{RUN}.txt": T / "r112-commit-msg-records.txt",
    f"release-title-{RUN}.txt": T / "r112-release-title.txt", f"release-text-{RUN}.txt": T / "r112-release-text.txt", f"agent-{RUN}-read.txt": T / "r112-ledger-read.txt",
    f"remarks-{RUN}.txt": T / "r112-remarks.json", f"mutation-table-{RUN}.txt": T / "r112-mut-table.out", f"reader-passages-{RUN}.txt": T / "r112-remarks-passages.txt",
    f"new-texts-{RUN}.txt": T / "r112-new-texts.txt", f"memory-head-{RUN}.txt": T / "r112-memory-head.txt",
}
copied = [put(name, source) for name, source in COPIES.items()]
assert not re.search(r"token[=:\s\"']+([0-9a-f]{16,})", text(E / f"lock-{RUN}.txt")), "token-like text in the lock copy"
# the one real dry run keeps its output and its traceback file
DRIES = sorted(p.name for p in L.glob(f"{PREFIX}-dry-*.out"))
assert DRIES == [f"{PREFIX}-dry-1.out"], DRIES
RAN = [name for name in DRIES if "dry run complete" in text(L / name)]
STOPPED = [name for name in DRIES if name not in RAN]
parts = []
for name in DRIES:
    n = re.search(r"dry-(\d+)\.out", name).group(1)
    err = T / f"r112-dry{n}-err.txt"
    trace = text(err) if err.exists() else ""
    assert (name in RAN) == ("Traceback" not in trace), (name, err.exists())
    parts.append(f"===== {name} ({'ran through' if name in RAN else 'stopped on a check of the script'}) =====\n{text(L / name)}{trace}")
fresh(f"dry-runs-{RUN}.log", "".join(part if part.endswith("\n") else part + "\n" for part in parts))
copied.append(f"dry-runs-{RUN}.log")
# the reading of the rehearsal copy and of the real preview: the same content, the real times, minutes and commit hash apart
real, rehearsal = text(T / "r112-read-real-cut.txt"), text(T / "r112-rehearsal-read-final.txt")
norm = lambda t: re.sub(r"\b(22|32|105|115)\b", "N", re.sub(r"\d\d:\d\d(:\d\d)?", "HH:MM", re.sub(r"\b[0-9a-f]{7}\b", "HASH", t)))  # noqa: E731
import difflib  # noqa: E402
diff = [line for line in difflib.unified_diff(norm(rehearsal).split("\n"), norm(real).split("\n"), "rehearsal", "real", n=0, lineterm="") if not line.startswith(("---", "+++", "@@"))]
rehearsal_lines, real_lines = norm(rehearsal).split("\n"), norm(real).split("\n")
pairs = ([line[1:] for line in diff if line.startswith("-")], [line[1:] for line in diff if line.startswith("+")])
digit_only = all(re.sub(r"\d", "0", a) == re.sub(r"\d", "0", b) for a, b in zip(*pairs)) and len(pairs[0]) == len(pairs[1])
fresh(f"compare-rehearsal-real-{RUN}.txt",
      "the reading file of the real preview against the reading file of the rehearsal copy, after times, commit hashes and the minutes derived from them "
      f"(gap to the previous release, reader answer before the lock) are masked: {len(real_lines)} lines real, {len(rehearsal_lines)} rehearsal; "
      f"{len(diff)} differing lines, all explained by other digits inside a changed time or hash (checked: {'yes' if digit_only else 'NO'}).\n\n"
      + ("===== differing lines (rehearsal -, real +) =====\n" + "\n".join(diff) + "\n" if diff else "no differing line\n"))
copied.append(f"compare-rehearsal-real-{RUN}.txt")
# The metadata of the reader holds its whole prompt; the evidence keeps the usage keys only (already reduced in tmp/r112-agent-meta.json).
meta = json.loads((T / "r112-agent-meta.json").read_text(encoding="utf-8"))
fresh(f"agent-{RUN}-metadata.json", json.dumps({k: meta[k] for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}, indent=1) + "\n")
copied.append(f"agent-{RUN}-metadata.json")
facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
assert facts["counters_after"] == [112, 110, 2, 27, 5, 13] and facts["code"] == CODE and facts["calls"]["calls"]["used"] == 0, (facts["counters_after"], facts["code"])
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and sorted(git("show", "--name-only", "--format=", CODE).split()) == ["docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"]
assert git("rev-parse", "--short", "HEAD~2").strip() == "9e87ea2" and git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 112 records:")
numstat = git("show", "--numstat", "--format=", "HEAD").strip().split("\n")
tools = sorted(p.name for p in T.glob("r112*.*") if p.suffix in (".py", ".sh"))
assert {"r112.py", "r112_a.sh", "r112_b.sh", "r112_patch_status.py", "r112_doccheck.py", "r112_prewrite.py", "r112_messages.py", "r112_spotcheck.py", "r112_seed.py", "r112_seeded.py",
        "r112_memory.py", "r112_feedback.py", "r112_feedback2.py", "r112_evidence.py", "r112_hash_flow.py", "r112_hashrecord.py", "r112_receipt.py", "r112_labels.py"} <= set(tools), [t for t in tools if t in ("r112.py",)]
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((T / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
labels = [line.strip() for line in text(E / f"labels-{RUN}.txt").replace("\r\n", "\n").strip().split("\n")]
release = [line for line in text(L / f"{PREFIX}-release.log").split("\n") if "nhả khóa lúc" in line]
assert len(release) == 1, release
spot = re.search(r"RESULT: spotcheck-112: (\d+) ok, (\d+) failed", text(E / "spotcheck-112.txt"))
seeded = re.search(r"RESULT: seeded clone: (\d+) failed = (\d+) caused by the four seeds \+ (\d+) commit identity; True", text(E / "spotcheck-112-seeded.txt"))
scan = re.search(r"files scanned (\d+) \| files holding the token 1 \['logs/AD-60s-run-begin.out'\]\r?\nSCAN clean", text(E / "token-scan-112.txt"))
final = re.search(r"files scanned (\d+) \| files holding the token 1 \['logs/AD-60s-run-begin.out'\]\r?\nSCAN clean", text(E / f"token-scan-{RUN}-final.txt"))  # the scan made after the memory and feedback writes
assert spot and seeded and scan and final, (spot, seeded, scan, final)
DN, K, PT, N, AG, F = facts["doc"], facts["counts"], facts["patch"], facts["facts"], facts["agent"], facts
# the run that measured the floor: the one whose lock window holds the time the floor row names (read from the labels of the runs)
FLOOR_AT = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `4161326` ", next(l for l in git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n") if l.startswith("| Sàn test |")))
WINDOWS = {int(p.stem.split("-")[1]): dict(line.split("=", 1) for line in text(p).replace("\r\n", "\n").strip().split("\n")) for p in sorted(E.glob("labels-*.txt"))}  # older label files end with CRLF
day_iso = lambda d: f"{d[6:10]}-{d[3:5]}-{d[0:2]}"  # noqa: E731
FLOOR_RUNS = [n for n, w in WINDOWS.items() if w["DAY"] == day_iso(FLOOR_AT.group(2)) and w["STARTED"] <= FLOOR_AT.group(1) <= w["RELEASE"]]
assert FLOOR_RUNS == [110], (FLOOR_AT.group(1, 2), FLOOR_RUNS)
FLOOR_RUN = FLOOR_RUNS[0]
sec = lambda s: int(s[0:2]) * 3600 + int(s[3:5]) * 60 + int(s[6:8])  # noqa: E731
LOCKAT = F["lock"][len("started="):]  # <date>T<hh:mm:ss>
assert LOCKAT[11:16] == labels[1][8:], (LOCKAT, labels[1])  # the lock start of the facts file is the STARTED label
lines = [
    f"Lượt {RUN} (AD-60s), hạng mục AD-60: dòng MKT-14 của `docs/IMPLEMENTATION_STATUS.md` (đoạn mở đầu, danh sách liên kết, dòng bảng) và `docs/PR9-TRACEABILITY.md` (ô liên kết, ô mô tả) "
    "ghi đúng mức ở mức đã có: brief truyền thông đóng ở mức L3 (AD-09); pha thực thi đã có mã của năm phần và lối rút lại, đang làm, chưa đóng ở mức L3. Commit riêng trước guard; không đổi mã, không đổi phép thử. "
    "Số lấy từ tệp số đo của lượt (closing-facts-112.json) do script đọc từ log, không gõ tay.",
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} (hai tệp). Commit ghi sổ: {git('log', '-1', '--format=%h %ci', 'HEAD').strip()} (ba tệp: sổ, lưu trữ, bài học; {len(numstat)} dòng tệp trong numstat).",
    f"Cách làm: mọi mỏ neo in từ sổ thật bằng script (`r112_anchors.py`); bản vá {PT['patch_edits']} điểm sửa, mỗi mỏ neo khớp đúng một lần; mọi khác biệt đọc theo từng từ ({PT['diff_hunks']} khối, {PT['diff_spans']} đoạn; document-diff-{RUN}.txt) trên bản sao tạm trước, rồi trên cây thật; "
    f"hai bản khác biệt bằng hệt nhau (so sánh trong spot check). Số đột biến đọc theo hàm bị đột biến (mutation-table-{RUN}.txt): lần chạy của lượt 95 gồm sáu, bốn của phần ba và hai của phần hai chạy lại.",
    f"Kiểm tài liệu bằng lệnh (`$W/tmp/r112_doccheck.py`), chạy trên cây làm việc trước khi commit và trên cây đã commit sau đó, hai kết quả giống nhau: {DN['names_ok']}/{DN['names_total']} tên và liên kết có trong mã, {DN['statements_ok']} khẳng định đạt, {DN['statements_failed']} lỗi; "
    f"`doc_shape_check.py`: {K['shape_impl']} và {K['shape_pr9']} dòng bảng, {K['shape_open']} dòng hở. Không phép thử nào đọc nội dung hai tệp trạng thái (`scripts/work_order_context.py` chỉ liệt kê tệp này là nguồn), nên không chạy test: cây mã bằng cây của sàn `4161326` "
    f"({F['floor'][0]} thu thập, {F['floor'][1]} đạt, {F['floor'][2]} bỏ qua, {F['floor'][3]} subtest, đo ở lượt {FLOOR_RUN}).",
    "Gọi mô hình: 0 lần (đo trước và sau lượt bằng lệnh docker; container mô hình không chạy).",
    f"Diễn trước khi lấy khóa: vá, kiểm tài liệu, khác biệt, hình dạng và script chốt chạy trên bản sao tạm (rehearsal-{RUN}-*.txt): 8 lần chạy thử của script chốt, 6 dừng vì lỗi của script, 2 chạy hết. "
    "GIỚI HẠN CỦA BẰNG CHỨNG: bản in chuẩn của tám lần chạy thử ấy đã mất do lỗi của phiên này (bước ghép nhật ký thất bại, lệnh xóa thư mục tạm viết liền sau vẫn chạy); "
    "còn giữ bản xem trước của bản diễn, bản đọc, kết quả vá/kiểm/hình dạng/khác biệt của bản diễn và traceback của các lần 2 đến 8 (rehearsal-dry-112.txt).",
    f"Giữ khóa: {LOCKAT[11:16]} đến {release[0]} ({sec(labels[3][8:]) - sec(LOCKAT[11:])} giây; hai script r112_a.sh và r112_b.sh, đọc bản xem trước ở giữa); {len(DRIES)} lần chạy thử thật, tất cả chạy hết. Kiểm trước khi ghi: PRE-WRITE OK: True.",
    "Nhãn: " + " | ".join(labels),
    f"Tác tử đọc sổ (Explore, chỉ đọc, khởi động trước khi lấy khóa): {N['lines']} dòng bọc, {AG['agent_tokens']} token, {AG['agent_tool_uses']} lần dùng công cụ, {AG['agent_seconds']} s; trả lời {F['agent_before']} phút trước khi lấy khóa; "
    f"bản đọc chính là sổ ở commit ghi sổ của lượt 111 (bọc lại `git show` và so sánh bằng script). Báo cáo lưu ở agent-{RUN}-read.txt. Nhận xét kiểm bằng lệnh trước khi dùng (remarks-{RUN}.txt): {F['remarks']['text']}",
    f"Spot check sổ đã commit: {spot.group(1)} đạt, {spot.group(2)} lỗi (spotcheck-{RUN}.txt); bản sao tạm có bốn lỗi cấy: {seeded.group(1)} phép đỏ = {seeded.group(2)} do bốn lỗi cấy + {seeded.group(3)} do nhận diện commit (spotcheck-{RUN}-seeded.txt).",
    f"Quét token sau khi nhả khóa: {scan.group(1)} tệp; quét lại sau khi ghi bộ nhớ và ghi chú phản hồi: {final.group(1)} tệp; token chỉ ở tệp run-begin.",
    "Giới hạn: hai tệp trạng thái do chính phiên làm việc sửa, chưa có người phản biện độc lập; AD-60 còn IN_PROGRESS (đóng L3 ở lượt kế); bộ PostgreSQL đầy đủ chưa chạy lại cho dòng influence ở phiên bản 7; "
    f"trung bình 38 phút của lần rà 32 thứ ba chưa đo lại bằng lệnh (chỉ đọc lại ba số từ sổ và tính 1212 chia 32); cục bộ trên main, chưa đẩy lên GitHub; lượt 111 và lượt 112 cùng do một phiên làm việc (một mô hình).",
    f"Bằng chứng chép vào evidence/AD-60 với nhãn lượt {RUN}: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
print(f"evidence of run {RUN}: {len(copied)} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; real dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped); rehearsal comparison lines {len(diff)}")
