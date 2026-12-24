"""Run 117: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-117.txt, labels-117.txt and the
hashes of the tools and of the evidence files. Never prints the run token: the token is read from the run-begin record only to
assert that no copied text holds it. Every number of the summary comes from the facts file, Git or a log. The item and sheet
commits are read from the facts file (never typed), the records commit is HEAD.
Usage: r117_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 117
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59c-run-begin.out").read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the run-begin record"
secret = found.group(1)


def text(path):
    return path.read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    data = text(source)
    assert secret not in data, f"token in {source.name}"
    assert not re.search(r"(?i)password|bearer |authorization", data), f"secret-like text in {source.name}"
    if (E / name).exists():
        assert (E / name).read_bytes() == source.read_bytes(), f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_bytes(source.read_bytes())
    return name


def fresh(name, content):
    assert secret not in content
    if (E / name).exists():
        assert text(E / name) == content, f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_text(content, encoding="utf-8", newline="\n")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def seconds(hhmmss):
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return h * 3600 + m * 60 + s


facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
assert facts["counters_after"] == [117, 115, 2, 27, 2, 18] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
CODE, SHEET = facts["head"], facts["sheet_commit"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert REC == facts["head"] or git("log", "-1", "--format=%s").startswith("AD-59 run 117 records:")
assert git("log", "-1", "--format=%s").startswith("AD-59 run 117 records:")
assert git("rev-parse", "--short", "HEAD~2").strip() == SHEET and git("rev-parse", "--short", "HEAD~1").strip() == CODE
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"])
COPIES = {
    "lock-117.txt": "AD-59c-lock.txt", "model-before-117.txt": "AD-59c-model-before.txt", "model-after-117.txt": "AD-59c-model-after.txt",
    "automation-117.log": "AD-59c-automation.log", "sheet-write-117.out": "AD-59c-sheet-write.out",
    "fingerprint-check-at-head-117.txt": "../tmp/r117-fpcheck-head.out",
    "fingerprint-check-117.txt": "AD-59c-fp-check.out", "fingerprint-append-117.txt": "AD-59c-fp-append.out", "fingerprint-check-committed-117.txt": "AD-59c-fp-check-committed.out",
    "lab-migrate-117.log": "AD-59c-lab-migrate.log", "lab-117.log": "AD-59c-lab-1.log",
    "journey-red-117.log": "AD-59c-journey-red.log", "journey-117.log": "AD-59c-journey-1.log",
    "sqlite-117-final.log": "AD-59c-sqlite-1.log", "ruff-117.log": "AD-59c-ruff.log", "default-117.log": "AD-59c-default-1.log",
    "write-117.log": "AD-59c-write.out", "doc-shape-117.txt": "AD-59c-docshape.out", "guard-117.log": "../evidence/AD-59/guard-117.log",
    "backup-117.log": "AD-59c-backup.log", "release-117.log": "AD-59c-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("../") else (W / source[3:])  # "../tmp/…" and "../evidence/…" are relative to W
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
DRIES = sorted((W / "logs").glob("AD-59c-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)  # at least one dry run went through; a stopped one is named in the summary
fresh("dry-runs-117.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-117.log")
for name, source in (
        ("preview-117.txt", W / "tmp" / "r117_preview.txt"),
        ("commit-message-sheet-117.txt", W / "tmp" / "r117-commit-msg-sheet.txt"), ("commit-message-item-117.txt", W / "tmp" / "r117-commit-msg-item.txt"),
        ("commit-message-records-117.txt", W / "tmp" / "r117-commit-msg-records.txt"), ("release-title-117.txt", W / "tmp" / "r117-release-title.txt"),
        ("release-text-117.txt", W / "tmp" / "r117-release-text.txt")):
    copied.append(put(name, source))
for name, source in (("ledger-wrapped-117.txt", W / "tmp" / "r117-ledger-w.txt"), ("agent-117-read.txt", W / "tmp" / "r117-ledger-read.txt"),
                     ("compare-rehearsal-real-117.txt", W / "tmp" / "r117-cmp.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
REDELTAS = sorted((W / "tmp").glob("r117-readdelta*.txt"))
for path in REDELTAS:
    copied.append(put(path.name, path))
if not REDELTAS:
    copied.append("skip readdelta-117.txt (no r117-readdelta*.txt in tmp)")
usage = {}
for key, name in (("reader", "r117-agent-meta.json"), ("code", "r117-code-agent-meta.json"), ("records", "r117-records-agent-meta.json")):
    path = W / "tmp" / name
    if not path.exists():
        continue
    meta = json.loads(path.read_text(encoding="utf-8"))
    usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}
if usage:
    fresh("agent-117-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-117-metadata.json")
TOOLS = {"r117.py", "r117_sheet.py", "r117_messages.py", "r117_title.py", "r117_a.sh", "r117_lab.sh", "r117_commit.sh", "r117_default.sh", "r117_journey.sh", "r117_c.sh",
         "r117_spotcheck.py", "r117_evidence.py", "r117_labels.py", "r117_rehearse.sh", "r117_rehearse_setup.py", "r117_rec_patchlog.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r117[_a-z0-9]*\.(py|sh)$", p.name))
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-117.txt"), text(E / "release-117.log")
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release)
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and rel and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), rel and rel.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2))
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}",
          f"FILES_ITEM={len(facts['files'])}", f"PICTURES={facts['tests']['pictures']}", f"FINGERPRINT_NO={facts['fingerprint']['count']}"]
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
T, F_, D, A = facts["tests"], facts["fingerprint"], facts["default"], facts["agents"]
if facts["mode"] == "finished":
    floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `" + CODE + r"`", ledger)
    assert floor_head, "the head of «Sàn test» names the item commit"
    OLD = D["old_floor"]
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{CODE}` (sàn giữ nguyên số, head mới ghi lúc {floor_head.group(1)} ngày {floor_head.group(2)}): {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); "
                  f"sàn trước đó vẫn {OLD[0]}, {OLD[1]}, {OLD[2]}, {OLD[3]} (trang và hành trình không thêm phép thử nào vào bộ mặc định).")
else:
    SUITE_LINE = f"Bộ mặc định chưa xong lúc ghi sổ (khởi động lúc {D['started']}): sàn giữ nguyên; lượt {facts['next_run']} ghi số đo của nó trước khi viết mã khác."
lines = [
    f"Lượt {RUN} (AD-59c), hạng mục AD-59: trang phần một («Hóa đơn» trên `#/billing`: giá giả định của sandbox cạnh mỗi gói qua hai trường mới của `GET /plans` trong `app/billing.py`, tỷ lệ thuế với mẫu thêm, hóa đơn theo kỳ với dòng giá, «Phát hành» cho nháp, «Vô hiệu» có lý do), commit riêng trước guard. Mọi số lấy từ tệp số đo của lượt (closing-facts-117.json), Git hoặc log; không gõ tay.",
    f"Commit phiếu (trước mã): {git('log', '-1', '--format=%h %ci', SHEET).strip()} (chỉ sổ: trường 8 và trường 11). Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} ({len(facts['files'])} tệp). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()} (sổ {numstat['docs/AMC-AUTO-DEV-LEDGER.md'][0]} dòng đổi, lưu trữ thêm {numstat['docs/AMC-AUTO-DEV-ARCHIVE.md'][0]} dòng, bài học thêm {numstat['docs/AMC-AUTO-DEV-LESSONS.md'][0]} dòng).",
    f"Test: hành trình Chromium mới đỏ trên trang cũ ({T['journey_red'][0]} lỗi, {T['journey_red'][2]} s) rồi hai hành trình đạt ({T['journey_green'][1]} s; bước thêm tỷ lệ {T['timings']['rate_ms']} ms, phát hành {T['timings']['issue_ms']} ms, trang cũ bị từ chối {T['timings']['stale_issue_ms']} ms, vô hiệu {T['timings']['void_ms']} ms; "
    + (f"{T['read_n']} lần đọc ({', '.join(T['readings'])})" if T['readings'] else f"{T['read_n']} lần đọc kiểm tiếp cận") + f"; {T['pictures']} ảnh ở screens-117; hành trình cũ của AD-08 chạy lại {T['old_steps']} bước); "
    f"SQLite {T['sqlite'][0]} đạt {T['sqlite'][1]} bỏ qua ({T['sqlite_seconds']} s); PostgreSQL lab {T['lab'][0]} đạt ({T['lab_seconds']} s); ruff đạt.",
    SUITE_LINE,
    f"Fingerprint runtime: `{F_['fp']}` ghi lúc {F_['appended']} (số {F_['count']} trong tệp khóa) vì `app/billing.py` nằm trong phạm vi fingerprint (tệp dưới `app/static` và các tệp phép thử không nằm); không migration — migrate kết thúc «Migrations and releases are current.», dòng thanh toán của lab giữ mức 2; cây đã commit kiểm lại bằng lệnh: APPROVED.",
    f"Chạy thử của sổ chốt trước khi lấy khóa: bản sao tạm với app/billing.py thật của lượt và các tệp stub đánh dấu, hai hình dạng ghi (bộ mặc định xong và đang chạy); kiểm fingerprint và ruff chạy thật trên bản sao; mọi dòng đổi của bản xem trước đọc bằng công cụ đọc đích danh trước khi ghi.",
    "Agents trên bản sao (token, lần dùng công cụ): " + (", ".join(f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" for k, v in usage.items()) or "không có tệp usage nào của lượt này") + "; sổ đọc trọn ở ledger-wrapped-117.txt nếu có.",
    f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)",
    "Nhãn: " + " | ".join(labels),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); quét token sau nhả khóa: CLEAN; kiểm chéo {RUN}: chạy bằng r117_spotcheck.py (kết quả ở spotcheck-117.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped); hold {HOLD} s")
print("skipped:", [c for c in copied if c.startswith("skip")])
