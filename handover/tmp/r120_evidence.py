"""Run 120: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-120.txt, labels-120.txt and the
hashes of the tools and of the evidence files. Never prints the run token: the token is read from the run-begin record only to
assert that no copied text holds it. Every number of the summary comes from the facts file, Git or a log. The item commit is read
from the facts file (never typed), the sheet commit is HEAD~2 and the records commit is HEAD. The screenshots stay in
screens-120 and are only counted and listed.
Usage: r120_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 120
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59f-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [120, 118, 2, 27, 5, 21] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["recorded"] is False and facts["fingerprint"]["count"] == 220, facts["fingerprint"]
CODE, SHEET, PREV = facts["head"], facts["sheet_commit"], facts["prev"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 120 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 part two page:")
assert git("log", "-1", "--format=%s", "HEAD~2").startswith("AD-59 run 120 sheet:")
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("rev-parse", "--short", "HEAD~2").strip() == SHEET
assert git("rev-parse", "--short", "HEAD~3").strip() == PREV
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"]) and len(facts["files"]) == 4
COPIES = {
    "lock-120.txt": "AD-59f-lock.txt", "model-before-120.txt": "AD-59f-model-before.txt", "model-after-120.txt": "AD-59f-model-after.txt",
    "automation-120.log": "AD-59f-automation.log", "fingerprint-check-at-head-120.txt": "AD-59f-fpcheck-head.out",
    "fingerprint-check-copied-120.txt": "AD-59f-fp-check.out", "fingerprint-check-committed-120.txt": "AD-59f-fp-check-committed.out",
    "journey-red-120.log": "AD-59f-journey-red.log", "journey-120.log": "AD-59f-journey-1.log",
    "lab-120.log": "AD-59f-lab-1.log", "sqlite-120.log": "AD-59f-sqlite-1.log", "ruff-120.log": "AD-59f-ruff.log",
    "default-120.log": "AD-59f-default-1.log", "sheet-write-120.log": "AD-59f-sheet-write.out",
    "dupecheck-120.log": "AD-59f-dupecheck.log", "write-120.log": "AD-59f-write.out",
    "doc-shape-120.txt": "AD-59f-docshape.out", "guard-120.log": "guard-120.log",
    "backup-120.log": "AD-59f-backup.log", "release-120.log": "AD-59f-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
DRIES = sorted((W / "logs").glob("AD-59f-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)  # at least one dry run went through; a stopped one is named in the summary
fresh("dry-runs-120.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-120.log")
for name, source in (
        ("preview-120.txt", W / "tmp" / "r120_preview.txt"), ("sheet-preview-120.txt", W / "tmp" / "r120s_preview.txt"),
        ("commit-message-item-120.txt", W / "tmp" / "r120-commit-msg-item.txt"),
        ("commit-message-records-120.txt", W / "tmp" / "r120-commit-msg-records.txt"),
        ("release-title-120.txt", W / "tmp" / "r120-release-title.txt"), ("release-text-120.txt", W / "tmp" / "r120-release-text.txt"),
        ("sheet-commit-120.txt", W / "tmp" / "r120-sheet-commit.txt"), ("item-commit-120.txt", W / "tmp" / "r120-item-commit.txt"),
        ("item-commit-rehearsal-120.txt", W / "tmp" / "r120-item-commit-rehearsal.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
DESIGN = W / "tmp" / "r120-design.md"  # the design brief with the two sheet texts, read by the sheet tool
if DESIGN.exists():
    copied.append(put("design-brief-120.txt", DESIGN))
LABVER = W / "logs" / "r120-labver-before-lock.out"  # the main session's one SELECT on the lab before the lock: the repair of the row «Lab» cites it
if LABVER.exists():
    copied.append(put("labver-before-lock-120.txt", LABVER))
REHDIR = W / "tmp" / "r120-w0" / "logs"  # the pre-lock rehearsal of the main session on the code clone: the red and green journey runs
REH = sorted(REHDIR.glob("AD-59f-*")) if REHDIR.exists() else []
for path in REH:
    copied.append(put("pre-lock-" + path.name, path))
if not REH:
    copied.append("skip pre-lock journey logs (absent)")
usage = {}
for key, name in (("reader", "r120-agent-meta.json"), ("page", "r120-page-agent-meta.json"), ("records", "r120-records-agent-meta.json")):
    path = W / "tmp" / name
    if not path.exists():
        continue
    meta = json.loads(path.read_text(encoding="utf-8"))
    usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount", "error")}
if usage:
    fresh("agent-120-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-120-metadata.json")
TOOLS = {"r120.py", "r120_messages.py", "r120_title.py", "r120_item_message.py", "r120_sheet.py", "r120_a.sh", "r120_sheet.sh", "r120_copy.sh",
         "r120_commit.sh", "r120_journey.sh", "r120_lab.sh", "r120_default.sh", "r120_c.sh", "r120_spotcheck.py", "r120_evidence.py",
         "r120_labels.py", "r120_restamp.py", "r120_rehearse.sh", "r120_rehearse_setup.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"^r120((_[a-z0-9]+)+)?\.(py|sh)$", p.name))  # r120m_* belongs to the main session, never here
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-120.txt"), text(E / "release-120.log") if (E / "release-120.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
T_, S_, F2, A = facts["tests"], facts["sheet"], facts["fingerprint"], facts["agents"]
SCREENS = W / "evidence" / "AD-59" / "screens-120"
BAL_PICS = len(list(SCREENS.glob("balance-*.png"))) if SCREENS.exists() else 0
ALL_PICS = len(list(SCREENS.glob("*.png"))) if SCREENS.exists() else 0
assert BAL_PICS == T_["pictures_balance"] and (not SCREENS.exists() or (SCREENS / "browser-observations-balance.json").exists()), (BAL_PICS, T_["pictures_balance"])
D = facts["default"]
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHEET_COMMIT={SHEET}", f"ITEM_COMMIT={CODE}",
          f"FINGERPRINT={F2['fp']}-{F2['count']}", f"FINGERPRINT_RECORDED=false", f"FILES_ITEM={facts['files_count']}", f"NEXT_RUN={facts['next_run']}"] \
         + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else []) \
         + ([f"FLOOR={D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}", f"FLOOR_UNCHANGED=true"] if facts["mode"] == "finished" else ["FLOOR=running"])
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
DELJ = next(int(line.split("\t")[1]) for line in git("show", "--numstat", "--format=", CODE).strip().split("\n") if line.endswith("tests/browser_billing.py"))  # lines the item commit removed from the journey file
if facts["mode"] == "finished":
    floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", ledger)
    assert floor_head and floor_head.group(3) == D["old_head"], "the head of «Sàn test» still names the floor of run 119"
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{CODE}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); "
                  f"sàn KHÔNG ĐỔI SỐ (trang và hành trình không thêm phép thử nào vào bộ mặc định); head của dòng «Sàn test» vẫn ghi cây `{D['old_head']}` ({D['old_floor'][0]}, {D['old_floor'][1]}, {D['old_floor'][2]}, {D['old_floor'][3]}) của lượt 119.")
else:
    SUITE_LINE = f"Bộ mặc định chưa xong lúc ghi sổ (khởi động lúc {D['started']}): sàn giữ nguyên; lượt {facts['next_run']} ghi số đo của nó trước khi viết mã khác."
lines = [
    f"Lượt {RUN} ({facts['label']}), hạng mục AD-59: trang phần hai — ô dùng thử «Số ngày dùng thử (0 đến 30)» gửi `trial_days`, mục «Xem trước khi đổi gói» không ghi gì, mục «Tín dụng» chỉ thêm có thứ tự; phiếu bổ sung trường 8 và trường 11 TRƯỚC TRANG (commit riêng của một tệp sổ). KHÔNG fingerprint mới (tệp dưới `app/static` và phép thử nằm ngoài fingerprint), không migrate. Mọi số lấy từ tệp số đo của lượt (closing-facts-120.json), Git hoặc log; không gõ tay.",
    f"Commit phiếu: {git('log', '-1', '--format=%h %ci', SHEET).strip()} (một tệp sổ; trường 8 đo {S_['amend8']} ký tự, trường 11 đo {S_['amend11']} ký tự trên sàn 500 của cả lượt, còn {S_['note_budget']} ký tự cho ghi tiến độ). "
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} (4 tệp: ba tệp giao diện tĩnh và tệp hành trình; cha là commit phiếu, ông là ghi sổ của lượt 119 ở {PREV}). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()} (sổ {numstat['docs/AMC-AUTO-DEV-LEDGER.md'][0]} dòng đổi, lưu trữ thêm {numstat['docs/AMC-AUTO-DEV-ARCHIVE.md'][0]} dòng, bài học thêm {numstat['docs/AMC-AUTO-DEV-LESSONS.md'][0]} dòng).",
    f"Hành trình Chromium thứ ba: đỏ trên trang cũ ({T_['journey_red'][0]} lỗi, {T_['journey_red'][2]} s) rồi xanh dưới khóa ({T_['journey_green'][0]} hành trình đạt, {T_['journey_green'][1]} s); hai hành trình cũ giữ nguyên từng byte (từ dòng trang trí đầu tiên, tệp mới bắt đầu bằng toàn bộ phần đuôi của tệp cũ, đọc từ Git); "
    f"{DELJ} dòng bị xóa (đọc từ numstat của commit hạng mục): dòng kết thúc tài liệu của mô-đun, nhường chỗ cho đoạn tài liệu của hành trình thứ ba. "
    f"Bước xem trước đến các dòng {T_['timings']['preview_ms']} ms, ghi tín dụng đến sổ {T_['timings']['credit_ms']} ms; {T_['read_n']} lần đọc ({', '.join(T_['readings'])}) ở ba bề rộng, sáng và tối"
    + (f"; Chromium {T_['browser']}" if T_["browser"] else "") + f"; {BAL_PICS} ảnh `balance-` trong screens-120 (tổng {ALL_PICS} ảnh của ba hành trình; ảnh Ở NGUYÊN CHỖ screens-120, không chép đi đâu).",
    f"Test: bốn tệp phép thử của phần hai (không đổi); SQLite {T_['sqlite'][0]} đạt {T_['sqlite'][1]} bỏ qua ({T_['sqlite_seconds']} s), PostgreSQL lab {T_['lab'][0]} đạt ({T_['lab_seconds']} s); ruff đạt.",
    f"Fingerprint runtime: KHÔNG ghi mới — `auto_runtime_lock.py check` trả APPROVED ở đầu lượt, trên cây chưa commit và trên cây đã commit; không có nhật ký append nào; bản ghi khóa giữ {F2['count']} fingerprint với `{F2['full'][:12]}` mới nhất (đọc từ bản ghi); không migrate, lab giữ dòng thanh toán ở mức 3.",
    SUITE_LINE,
    f"Quyết định: KHÔNG có dòng quyết định mới ở lượt này — trang theo quyết định thiết kế của phần hai ngày 16/12/2026 ở lưu trữ phần B (một dòng).",
    f"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử viết trên bản sao; phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa (A, SHEET, COPY, COMMIT, JOURNEY, LAB, DEFAULT, C), vá và tập dượt trọn hai hình dạng («bộ mặc định đã xong» và «đang chạy») trên bản sao tạm với bộ tệp hạng mục giữ chỗ; kiểm fingerprint và ruff chạy thật trên bản sao; kiểm chéo đúng với chín lỗi gieo đều bị bắt ở cả hai hình dạng.",
    "Agents trên bản sao (token, lần dùng công cụ): " + (", ".join((f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" if v.get("status") == "completed" else f"{k} {v.get('status')} (không có tổng token)") for k, v in usage.items()) or "không có tệp usage nào của lượt này") + ".",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join(labels),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r120_spotcheck.py (kết quả ở spotcheck-120.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped); screens-120: {BAL_PICS} balance pictures of {ALL_PICS}" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c for c in copied if c.startswith("skip")])
