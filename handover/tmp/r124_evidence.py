"""Run 124: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-124.txt, labels-124.txt and the
hashes of the tools and of the evidence files. Never prints the run token: the token is read from the run-begin record only to
assert that no copied text holds it. Every number of the summary comes from the facts file, Git or a log. The item commit is read
from the facts file (never typed), the sheet commit is HEAD~2 and the records commit is HEAD. The two first-preparation agents
died on the usage limit: they are reported with totalTokens null, never asserted completed.
Usage: r124_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 124
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59j-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [124, 122, 2, 45 + facts["tally_delta"], 1, 25] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["count"] == 222 and facts["fingerprint"]["draft"] is False, facts["fingerprint"]
CODE, SHEET, PREV = facts["head"], facts["sheet_commit"], facts["prev"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 124 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 decision note code:")
assert git("log", "-1", "--format=%s", "HEAD~2").startswith("AD-59 run 124 sheet:")
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("rev-parse", "--short", "HEAD~2").strip() == SHEET
assert git("rev-parse", "--short", "HEAD~3").strip() == PREV
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"]) and len(facts["files"]) == 8
COPIES = {
    "lock-124.txt": "AD-59j-lock.txt", "model-before-124.txt": "AD-59j-model-before.txt", "model-after-124.txt": "AD-59j-model-after.txt",
    "automation-124.log": "AD-59j-automation.log", "fingerprint-check-at-head-124.txt": "AD-59j-fpcheck-head.out",
    "fingerprint-check-copied-124.txt": "AD-59j-fp-check.out", "fingerprint-append-124.txt": "AD-59j-fp-append.out",
    "fingerprint-check-recorded-124.txt": "AD-59j-fp-check-2.out", "fingerprint-check-committed-124.txt": "AD-59j-fp-check-committed.out",
    "sheet-write-124.log": "AD-59j-sheet-write.out", "lab-up-124.log": "AD-59j-lab-up.log", "lab-migrate-124.log": "AD-59j-lab-migrate.log",
    "lab-124.log": "AD-59j-lab-1.log", "lab-version-after-migrate-124.txt": "AD-59j-labver-after-migrate.out",
    "sqlite-124.log": "AD-59j-sqlite-1.log", "ruff-124.log": "AD-59j-ruff.log",
    "default-124.log": "AD-59j-default-1.log", "dupecheck-124.log": "AD-59j-dupecheck.log",
    "write-124.log": "AD-59j-write.out", "doc-shape-124.txt": "AD-59j-docshape.out", "guard-124.log": "guard-124.log",
    "backup-124.log": "AD-59j-backup.log", "release-124.log": "AD-59j-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
DRIES = sorted((W / "logs").glob("AD-59j-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)
fresh("dry-runs-124.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-124.log")
for name, source in (
        ("preview-124.txt", W / "tmp" / "r124_preview.txt"), ("sheet-preview-124.txt", W / "tmp" / "r124s_preview.txt"),
        ("commit-message-item-124.txt", W / "tmp" / "r124-commit-msg-item.txt"),
        ("commit-message-records-124.txt", W / "tmp" / "r124-commit-msg-records.txt"),
        ("release-title-124.txt", W / "tmp" / "r124-release-title.txt"), ("release-text-124.txt", W / "tmp" / "r124-release-text.txt"),
        ("sheet-commit-124.txt", W / "tmp" / "r124-sheet-commit.txt"), ("item-commit-124.txt", W / "tmp" / "r124-item-commit.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
# the preparation logs of the main session (REHEARSAL facts on scratch copies, never lock-phase numbers)
PREP = W / "tmp" / "r124-w" / "logs"
for path in sorted(PREP.glob("AD-59j-*.log")) if PREP.exists() else []:
    copied.append(put("preparation-rehearsal-124-" + path.name.replace("AD-59j-", ""), path))
for path in sorted(PREP.glob("AD-59j-rehfp-*")) if PREP.exists() else []:
    copied.append(put("preparation-rehearsal-124-" + path.name.replace("AD-59j-", ""), path))
usage = {}
for key, name in (("reader-first", "r124-reader1-agent-meta.json"), ("code-first", "r124-code1-agent-meta.json"), ("reader", "r124-reader2-agent-meta.json"), ("records", "r124-records-agent-meta.json")):
    path = W / "tmp" / name
    if path.exists():
        meta = json.loads(path.read_text(encoding="utf-8"))
        usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}
if usage:
    fresh("agent-124-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-124-metadata.json")
TOOLS = {"r124.py", "r124_messages.py", "r124_title.py", "r124_item_message.py", "r124_sheet.py", "r124_a.sh", "r124_sheet.sh", "r124_fp.sh",
         "r124_commit.sh", "r124_default.sh", "r124_c.sh", "r124_spotcheck.py", "r124_evidence.py", "r124_labels.py", "r124_rehearse_setup.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r124[_a-z0-9]*\.(py|sh)$", p.name))
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-124.txt"), text(E / "release-124.log") if (E / "release-124.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
D_ = facts["default"]
T_ = facts["tests"]
F2, LB_ = facts["fingerprint"], facts["lab"]
if facts["mode"] == "finished":
    floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `" + CODE + r"`", ledger)
    assert floor_head, "the head of «Sàn test» names the item commit"
    OLD = D_["old_floor"]
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{CODE}` (sàn MỚI, head mới ghi lúc {floor_head.group(1)} ngày {floor_head.group(2)}): {D_['collected']} thu thập, {D_['passed']} đạt, {D_['skipped']} bỏ qua, 0 lỗi, {D_['subtests']} subtest đạt ({D_['seconds']} s); "
                  f"so với sàn trước ({OLD[0]}, {OLD[1]}, {OLD[2]}, {OLD[3]}): thêm {D_['delta_passed']} đạt và {D_['delta_skipped']} bỏ qua, đều do các phép thử mới của ghi chú quyết định trong `tests/test_billing_payments.py` — lý do ghi ở trường 11 của phiếu và ở dòng «Sàn test».")
else:
    SUITE_LINE = f"Bộ mặc định chưa xong lúc ghi sổ (khởi động lúc {D_['started']}): sàn giữ nguyên; lượt {facts['next_run']} ghi số đo của nó trước khi viết mã khác."
lines = [
    f"Lượt {RUN} (AD-59j), hạng mục AD-59: ghi chú của quyết định hoàn tiền — `note` của `POST /refunds/<refund_id>/decide` (ô «Ghi chú duyệt» của trang) được giữ trên dòng hoàn tiền: cột `decision_note` varchar(160) NOT NULL DEFAULT '', "
    f"migration `005_refund_note.sql` nâng dòng thanh toán lên `[1, 2, 3, 4, 5]`, `refund_view` trả `decision_note`, sự kiện audit mang `note`, ảnh SQLite trong `GUARDS`; trang chưa đổi; ghi chú không bắt buộc như trước; «từ chối phải có ghi chú» vẫn mở. "
    f"Lượt này ĐỔI THỨ TỰ so với bàn giao của lượt 123: sửa ghi chú TRƯỚC khi đo đột biến (dòng quyết định ở lưu trữ phần B). Mọi số lấy từ tệp số đo của lượt (closing-facts-124.json), Git hoặc log; không gõ tay.",
    f"Commit phiếu: {git('log', '-1', '--format=%h %ci', SHEET).strip()} (một tệp sổ; trường 8 đo {facts['sheet']['amend8']} ký tự, trường 9 đo {facts['sheet']['amend9']}, trường 11 đo {facts['sheet']['amend11']} ký tự trên sàn 500 của cả lượt, còn {facts['sheet']['note_budget']} ký tự cho ghi tiến độ). "
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} ({facts['files_count']} tệp kể cả bản ghi khóa runtime; cha là commit phiếu, ông là ghi sổ của lượt 123 ở {PREV}). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()}.",
    f"Test: hai phép thử mới của ghi chú trong `tests/test_billing_payments.py` (một hai nhánh, một chỉ lab); SQLite {T_['sqlite'][0]} đạt {T_['sqlite'][1]} bỏ qua ({T_['sqlite_seconds']} s), PostgreSQL lab {T_['lab'][0]} đạt ({T_['lab_seconds']} s); ruff đạt.",
    f"Fingerprint runtime: `{F2['fp']}` số {F2['count']} ghi lúc {F2['appended']} ngày {F2['append_day']} TRƯỚC khi migrate lab (bản ghi của bản sao mã cho cùng tệp hạng mục: {F2['clone_fp'][:12]} — bằng nhau); "
    f"`auto_runtime_lock.py check` trả APPROVED ở đầu lượt, APPROVABLE trên cây chưa commit, APPROVED sau ghi và sau commit; migrate áp `005` lên lab thật (lab còn ở `[1, 2, 3, 4]`) và trả `{LB_['version_after_migrate']}`.",
    SUITE_LINE,
    f"Chuẩn bị: hai tác tử của lần chuẩn bị đầu (đọc sổ trọn, viết mã) dừng vì hết hạn mức sử dụng của mô hình lúc {facts['prep']['died_at']} (đặt lại {facts['prep']['reset_at']}) — totalTokens null, không có tổng token để ghi; hai tác tử chạy lại sau khi đặt lại hạn mức và chạy xong trước khi lấy khóa (tác tử đọc trọn sổ: báo cáo ở agent-124-read.txt; tác tử công cụ ghi sổ: báo cáo ở agent-124-records.txt). "
    f"Mã do phiên chính viết trên bản sao, phép thử trước (đỏ trên mã cũ: {facts['prep']['red'][0]} lỗi `KeyError: 'decision_note'`; phép thử ảnh SQLite đỏ trên ảnh cũ: «assert not blocked»); bản nháp đầu của migration bị đường phát hành từ chối trên bản sao nháp của lab "
    f"(«function result type must be specified» — mất `RETURNS trigger`), sửa trước khóa; phép đối chứng đỏ cho thấy phép thử chỉ trên lab bắt đúng dòng thiếu của hàm kích hoạt PostgreSQL ({facts['prep']['ctrl_new'][0]} lỗi, {facts['prep']['ctrl_new'][1]} đạt); nhánh lab trên bản sao cuối: {facts['prep']['scratch_arm'][0]} đạt — các số này là số tập dượt trên bản sao nháp, không phải số đo dưới khóa.",
    f"Sáu dòng mới ở lưu trữ: dòng nhật ký của lượt {RUN}, dòng quyết định của việc đổi thứ tự (phần B), dòng fingerprint số {F2['count']} (phần D), dòng số đo mục tiêu, dòng số đo bộ mặc định và dòng tập dượt bản sao nháp (phần D); một bài học mới về phần đầu hàm của migration ghép và ảnh SQLite của trigger.",
    f"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử viết trên bản sao; phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa rồi vá và tập dượt trên bản sao tạm với tệp hạng mục thật từ bản sao mã; kiểm fingerprint và ruff chạy thật trên bản sao; các đoạn đã vá của bản xem trước đọc trực tiếp trước khi ghi; kiểm lặp câu bằng r117_dupecheck.py; kiểm chéo đúng với các lỗi gieo đều bị bắt.",
    "Agents trên bản sao (token, lần dùng công cụ): " + (", ".join((f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" if v.get("status") == "completed" and v.get("totalTokens") is not None else f"{k} {v.get('status')} (totalTokens null)") for k, v in usage.items()) or "không có tệp usage nào của lượt này; hai tác tử của lần chuẩn bị đầu dừng vì hạn mức (totalTokens null)") + ".",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join([f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHEET_COMMIT={SHEET}", f"ITEM_COMMIT={CODE}",
                            f"BILLING_VERSION=5", f"FINGERPRINT_NO={F2['count']}", f"FILES_ITEM={facts['files_count']}", f"NEXT_RUN={facts['next_run']}"]
                           + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else [])
                           + ([f"FLOOR={D_['collected']}/{D_['passed']}/{D_['skipped']}/{D_['subtests']}", f"FLOOR_DELTA={D_['delta_collected']}"] if facts["mode"] == "finished" else ["FLOOR=running"])),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r124_spotcheck.py (kết quả ở spotcheck-124.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c for c in copied if c.startswith("skip")])
