"""Run 116: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-116.txt, labels-116.txt and the
hashes of the tools and of the evidence files. Never prints the run token: the token is read from the run-begin record only to
assert that no copied text holds it. Every number of the summary comes from the facts file, Git or a log.
Usage: r116_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN, CODE, SHEET, REC = 116, "b9b207c", "c42ed19", "a41a73b"
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59b-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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


COPIES = {
    "lock-116.txt": "AD-59b-lock.txt", "model-before-116.txt": "AD-59b-model-before.txt", "model-after-116.txt": "AD-59b-model-after.txt",
    "automation-116.log": "AD-59b-automation.log", "sheet-write-116.out": "AD-59b-sheet-write.out",
    "sqlite-116-first.log": "AD-59b-sqlite-0.log", "sqlite-116-final.log": "AD-59b-sqlite-1.log",
    "fingerprint-check-draft-116.txt": "AD-59b-fp-check-1.out", "fingerprint-append-draft-116.txt": "AD-59b-fp-append-1.out",
    "fingerprint-check-116.txt": "AD-59b-fp-check.out", "fingerprint-append-116.txt": "AD-59b-fp-append.out", "fingerprint-check-committed-116.txt": "AD-59b-fp-check-committed.out",
    "lab-migrate-first-116.log": "AD-59b-lab-migrate-1.log", "lab-migrate-116.log": "AD-59b-lab-migrate.log", "lab-reinstall-116.log": "AD-59b-lab-reinstall.log",
    "lab-116-red-1.log": "AD-59b-lab-0-red.log", "lab-116-red-2.log": "AD-59b-lab-1-2-red.log", "lab-116.log": "AD-59b-lab-1.log", "lab-versions-116.log": "AD-59b-lab-versions.log",
    "ruff-116.log": "AD-59b-ruff.log", "default-116.log": "AD-59b-default-1.log", "write-116.log": "AD-59b-write.out", "doc-shape-116.txt": "AD-59b-docshape.out",
    "backup-116.log": "AD-59b-backup.log", "release-116.log": "AD-59b-release.log",
}
copied = [put(name, W / "logs" / source) for name, source in COPIES.items()]
DRIES = sorted((W / "logs").glob("AD-59b-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) == 3 and len(RAN) == 2 and len(STOPPED) == 1 and STOPPED[0].name == "AD-59b-dry-1.out", (DRIES, RAN, STOPPED)
assert "Traceback" in text(W / "tmp" / "r116-dry1-err.txt") and "AD-59b-model-after.txt" in text(W / "tmp" / "r116-dry1-err.txt"), "the first dry run stopped on the missing after-measure of the model calls"
fresh("dry-runs-116.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-116.log")
for name, source in (
        ("preview-116.txt", W / "tmp" / "r116_preview.txt"), ("ledger-wrapped-116.txt", W / "tmp" / "r116-ledger-w.txt"), ("agent-116-read.txt", W / "tmp" / "r116-ledger-read.txt"),
        ("commit-message-sheet-116.txt", W / "tmp" / "r116-commit-msg-sheet.txt"), ("commit-message-item-116.txt", W / "tmp" / "r116-commit-msg-item.txt"),
        ("commit-message-records-116.txt", W / "tmp" / "r116-commit-msg-records.txt"), ("release-title-116.txt", W / "tmp" / "r116-release-title.txt"), ("release-text-116.txt", W / "tmp" / "r116-release-text.txt"),
        ("agent-116-code-report.txt", W / "tmp" / "r116-code-report.txt"), ("agent-116-records-report.txt", W / "tmp" / "r116-records-report.txt"),
        ("fixes-preview-116.txt", W / "tmp" / "r116fx_preview.txt"), ("compare-rehearsal-real-116.txt", W / "tmp" / "r116-cmp.txt"),
        ("suite-rehearsal-116.log", W / "tmp" / "r116-w2" / "logs" / "AD-59b-rehearsal-default-1.log")):
    put(name, source)
    copied.append(name)
usage = {}
for key, name in (("reader", "r116-agent-meta.json"), ("code", "r116-code-agent-meta.json"), ("records", "r116-records-agent-meta.json")):
    meta = json.loads((W / "tmp" / name).read_text(encoding="utf-8"))
    usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}
fresh("agent-116-metadata.json", json.dumps(usage, indent=1) + "\n")
copied.append("agent-116-metadata.json")
facts = json.loads((E / "closing-facts-116.json").read_text(encoding="utf-8"))
assert facts["counters_after"] == [116, 114, 2, 27, 1, 17] and facts["head"] == CODE and facts["calls"]["used"] == 0, (facts["counters_after"], facts["head"], facts["calls"])
assert git("rev-parse", "--short", "HEAD~2").strip() == SHEET and git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("rev-parse", "--short", "HEAD").strip() == REC
assert sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted(facts["files"])
TOOLS = {"r116.py", "r116_fixes.py", "r116_messages.py", "r116_a.sh", "r116_lab.sh", "r116_commit.sh", "r116_default.sh", "r116_c.sh", "r116_reinstall.py", "r116_spotcheck.py", "r116_evidence.py",
         "r116_sheet.py", "r116_patch3.py", "r116_patch4.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r116[_a-z0-9]*\.(py|sh)$", p.name))
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-116.txt"), text(E / "release-116.log")
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release)
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and rel and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), rel and rel.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2))
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}", f"FILES_ITEM={len(facts['files'])}"]
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
T, F, D, A, DR, FX, RB = facts["tests"], facts["fingerprint"], facts["default"], facts["agents"], facts["draft"], facts["fixes"], facts["readback"]
OLD = D["old_floor"]
oldtree = re.search(r"Trước đó, lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `([0-9a-f]{7})`", ledger).group(1)
reh = re.search(r"(\d+) passed, (\d+) skipped, (\d+) subtests passed in ([\d.]+)s", text(W / "tmp" / "r116-w2" / "logs" / "AD-59b-rehearsal-default-1.log"))
assert reh and [int(x) for x in reh.group(1, 2, 3)] == [D["passed"], D["skipped"], D["subtests"]]
floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `" + CODE + r"`", ledger)
assert floor_head, "the head of «Sàn test» names the item commit"
spot = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", text(E / "spotcheck-116.txt"))
seeds = re.findall(r"^seed (\d+): (\d+) of \d+ checks RED", text(E / "spotcheck-116-seeded.txt"), re.M)
assert spot and spot.group(2) == "0" and len(seeds) == 6 and all(int(s[1]) >= 1 for s in seeds), (spot and spot.groups(), seeds)
lines = [
    f"Lượt {RUN} (AD-59b), hạng mục AD-59: mã phần một (giá giả định của ba gói sandbox, hóa đơn từng kỳ với một dòng giá, tỷ lệ thuế là dữ liệu của tenant; migration `migrations/billing/002_invoicing.sql` đưa dòng thanh toán lên `[1, 2]`, "
    f"sáu đường trong `app/billing_invoicing.py`, mirror SQLite bằng trigger trong `app/billing_models.py`), commit riêng trước guard. Mọi số lấy từ tệp số đo của lượt (closing-facts-116.json), Git hoặc log; không gõ tay.",
    f"Commit phiếu (trước mã): {git('log', '-1', '--format=%h %ci', SHEET).strip()} (chỉ sổ: hai đường tỷ lệ thuế vào trường 8). Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} ({len(facts['files'])} tệp). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()} (sổ {numstat['docs/AMC-AUTO-DEV-LEDGER.md'][0]} dòng đổi, lưu trữ thêm {numstat['docs/AMC-AUTO-DEV-ARCHIVE.md'][0]} dòng, bài học thêm {numstat['docs/AMC-AUTO-DEV-LESSONS.md'][0]} dòng).",
    f"Test: phép thử mới đỏ trên mã cũ (theo báo cáo của tác tử viết mã: ImportError, chưa có `billing_invoicing`, 1 lỗi); SQLite {T['sqlite'][0]} đạt {T['sqlite'][1]} bỏ qua ({T['sqlite_seconds']} s, bản cuối); "
    f"PostgreSQL lab: lần một {DR['red1'][0]} lỗi {DR['red1'][1]} đạt (hàm `invoice_open_draft` có biến cục bộ `id` và `number` trùng tên cột nên PostgreSQL báo cột mơ hồ; SQLite không chạy PL/pgSQL nên không thấy); "
    f"gỡ các đối tượng nháp của đúng phiên bản 2 khỏi lab trong một giao dịch ({sum(DR['rows'].values())} dòng thử đã ghi qua bản nháp bị xóa cùng nó), sửa, ghi fingerprint lần hai, migrate lần hai; "
    f"lần hai {DR['red2'][0]} lỗi {DR['red2'][1]} đạt (hai phép thử mong sai mã trạng thái và cổng khởi động đổi hai dòng phiên bản về cùng một số: sửa phép thử, không sửa luật); "
    f"lần ba {T['lab'][0]} đạt ({T['lab_seconds']} s); ruff đạt; lab đọc lại sau migrate: {RB['forced']} bảng mới bật và ép chính sách dòng, {RB['definer']} hàm `SECURITY DEFINER`, phiên bản `[1, 2]`.",
    f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{CODE}` (sàn mới ghi lúc {floor_head.group(1)} ngày {floor_head.group(2)}): {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); "
    f"so với sàn trước đó ({OLD[1]}/{OLD[2]}/{OLD[0]} đạt, bỏ qua, thu thập trên cây `{oldtree}`): thêm {D['passed'] - OLD[1]} đạt và {D['skipped'] - OLD[2]} bỏ qua, đều do tệp phép thử mới. "
    f"Bản thử bộ mặc định trên bản sao trước khi lấy khóa (cùng các tệp mã trước hai sửa ở phép thử): {reh.group(1)} đạt, {reh.group(2)} bỏ qua, {reh.group(3)} subtest, {reh.group(4).replace('.', ',')} s.",
    f"Fingerprint runtime: nháp `{DR['fp']}` ghi lúc {DR['appended_first']} (số {F['count'] - 1} trong tệp khóa), rồi `{F['fp']}` ghi lúc {F['appended']} (số {F['count']}) sau khi sửa; cây đã commit kiểm lại bằng lệnh: APPROVED.",
    "Chạy thử của script chốt trước khi lấy khóa: bản sao tạm với tệp thật, hai hình dạng ghi (một lần và hai lần ghi fingerprint), mỗi lần đọc bản xem trước; sáu chỗ sửa phát hiện khi đọc (nhãn hàm `SECURITY DEFINER`, ngày của giờ ghi, mức 2 của dòng thanh toán trong checkpoint, "
    "câu phạm vi của «Hạng mục đang làm», số tệp, dấu ngoặc); một lỗi thật bắt được nhờ chạy thử: khoảng cách tới lúc nhả khóa của lượt trước tính theo giờ trong ngày (lượt này lấy khóa sau nửa đêm), sửa thành tính theo hai ngày.",
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({A['read_lines']} dòng bọc; {A['reader']} token và {A['reader_tools']} lần dùng công cụ); mã và script ghi sổ do hai tác tử viết trên bản sao ({A['coder']} token và {A['coder_tools']} lần dùng công cụ; {A['recorder']} token và {A['recorder_tools']} lần dùng công cụ); "
    "phiên chính đọc diff, yêu cầu sáu sửa ở migration và route (trigger giữ luật thuế cả với SQL thô và đòi người của phiên ở `issued_by`; một mốc giờ cho tra tỷ lệ và `issued_at`; nhận lại khóa yêu cầu bằng so trường; 409 và 422 cho cùng mốc hiệu lực và lý do quá dài; chỉ mã trạng thái đã biết mới thành 409; mốc hiệu lực phải mang múi giờ) rồi mới chép vào repo thật. "
    f"{A['remarks']} nhận xét của bản đọc kiểm bằng lệnh: {A['repaired']} đúng và đã sửa ({FX['dupes_removed']} câu đứng hai lần trong khối checkpoint viết một lần, bỏ số mồ côi; câu «Sau M2: M3» của mục 9; dòng đính chính review 14: lượt {A['review_runs'][1]} cùng giữ khóa {A['review_longest']} phút với lượt {A['review_runs'][0]}), {A['kept']} đã biết hoặc thuộc kết quả đã khóa nên không sửa.",
    f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)",
    "Nhãn: " + " | ".join(labels),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len(copied) + 1} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); quét token sau nhả khóa: CLEAN; kiểm chéo {RUN}: {spot.group(1)} đạt, {len(seeds)} lỗi gieo (mỗi lần một lỗi) đều bị bắt.",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len(copied)} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped); hold {HOLD} s")
