"""Run 123: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), copy the review facts JSON of the main session as
review15-facts.json, write summary-lines-123.txt, labels-123.txt and the hashes of the tools and of the evidence files. Never
prints the run token: the token is read from the run-begin record only to assert that no copied text holds it. Every number of
the summary comes from the facts file, Git or a log. The item commit is read from the facts file (never typed), the sheet commit
is HEAD~2 and the records commit is HEAD.
Usage: r123_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 123
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59i-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [123, 121, 2, 45 + facts["tally_delta"], 0, 24] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["count"] == 221 and facts["fingerprint"]["recorded"] is False, facts["fingerprint"]
assert facts["review"]["no"] == 15 and facts["erratum"]["total"] == 12, (facts["review"]["no"], facts["erratum"])
CODE, SHEET, PREV = facts["head"], facts["sheet_commit"], facts["prev"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 123 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 part three page:")
assert git("log", "-1", "--format=%s", "HEAD~2").startswith("AD-59 run 123 sheet:")
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("rev-parse", "--short", "HEAD~2").strip() == SHEET
assert git("rev-parse", "--short", "HEAD~3").strip() == PREV
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"]) and len(facts["files"]) == 4
# the facts of the review of the head of the run, copied under the name the review text names
FACTS_REVIEW = W / "tmp" / "r123-review-facts.json"
if FACTS_REVIEW.exists():
    copied_review = put("review15-facts.json", FACTS_REVIEW)
else:
    copied_review = None
    assert facts["review"].get("evidence") == "review15-facts.json" and not facts["review"].get("header_library_shape", True), "review facts absent in the rehearsal"
COPIES = {
    "lock-123.txt": "AD-59i-lock.txt", "model-before-123.txt": "AD-59i-model-before.txt", "model-after-123.txt": "AD-59i-model-after.txt",
    "automation-123.log": "AD-59i-automation.log", "fingerprint-check-at-head-123.txt": "AD-59i-fpcheck-head.out",
    "fingerprint-check-copied-123.txt": "AD-59i-fp-check.out", "fingerprint-check-committed-123.txt": "AD-59i-fp-check-committed.out",
    "sheet-write-123.log": "AD-59i-sheet-write.out", "review-text-123.log": "AD-59i-review-text.out",
    "journey-123.log": "AD-59i-journey-1.log", "ruff-123.log": "AD-59i-ruff.log",
    "default-123.log": "AD-59i-default-1.log", "dupecheck-123.log": "AD-59i-dupecheck.log",
    "write-123.log": "AD-59i-write.out", "doc-shape-123.txt": "AD-59i-docshape.out", "guard-123.log": "guard-123.log",
    "backup-123.log": "AD-59i-backup.log", "release-123.log": "AD-59i-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
DRIES = sorted((W / "logs").glob("AD-59i-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)
fresh("dry-runs-123.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-123.log")
for name, source in (
        ("preview-123.txt", W / "tmp" / "r123_preview.txt"), ("sheet-preview-123.txt", W / "tmp" / "r123s_preview.txt"),
        ("review-123.txt", W / "tmp" / "r123-review.txt"), ("review-window-row-123.txt", W / "tmp" / "r123-review-window-row.txt"),
        ("review-numbers-123.json", W / "tmp" / "r123-review-numbers.json"),
        ("commit-message-item-123.txt", W / "tmp" / "r123-commit-msg-item.txt"),
        ("commit-message-records-123.txt", W / "tmp" / "r123-commit-msg-records.txt"),
        ("release-title-123.txt", W / "tmp" / "r123-release-title.txt"), ("release-text-123.txt", W / "tmp" / "r123-release-text.txt"),
        ("sheet-commit-123.txt", W / "tmp" / "r123-sheet-commit.txt"), ("item-commit-123.txt", W / "logs" / "AD-59i-item-commit.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
if copied_review:
    copied.append("review15-facts.json (the facts JSON of the review of the head of the run)")
else:
    copied.append("skip review15-facts.json (r123-review-facts.json absent)")
usage = {}
for key, name in (("reader", "r123-reader-agent-meta.json"), ("page", "r123-page-agent-meta.json"), ("records", "r123-records-agent-meta.json")):
    path = W / "tmp" / name
    if not path.exists():
        continue
    meta = json.loads(path.read_text(encoding="utf-8"))
    usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}
if usage:
    fresh("agent-123-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-123-metadata.json")
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r123(rec)?[_a-z0-9]*\.(py|sh)$", p.name))
NEEDED = {"r123.py", "r123_messages.py", "r123_title.py", "r123_item_message.py", "r123_sheet.py", "r123_a.sh", "r123_sheet.sh",
          "r123_copy.sh", "r123_journey.sh", "r123_commit.sh", "r123_default.sh", "r123_c.sh", "r123_spotcheck.py",
          "r123_evidence.py", "r123_labels.py", "r123_rehearse.sh", "r123_rehearse_setup.py"}
assert NEEDED <= set(tools), sorted(NEEDED - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-123.txt"), text(E / "release-123.log") if (E / "release-123.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
D = facts["default"]
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHEET_COMMIT={SHEET}", f"ITEM_COMMIT={CODE}",
          f"REVIEW_NO=15", f"NEXT_REVIEW_RUN={facts['review']['next_run']}", f"FINGERPRINT_KEPT={facts['fingerprint']['fp']}_NO_{facts['fingerprint']['count']}",
          f"FILES_ITEM={facts['files_count']}", f"ERRATUM_OF_RUN={facts['erratum']['of_run']}", f"NEXT_RUN={facts['next_run']}"] \
         + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else []) \
         + ([f"FLOOR={D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}", "FLOOR_DELTA=0"] if facts["mode"] == "finished" else ["FLOOR=running"])
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
assert numstat["docs/AMC-AUTO-DEV-ARCHIVE.md"][1] == 0, numstat  # the archive only gains lines
T_, S_ = facts["tests"], facts["sheet"]
if facts["mode"] == "finished":
    floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `" + facts["erratum"]["commit"], ledger)
    assert floor_head, "the head of «Sàn test» still names the commit of run 122"
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{CODE}` xong lúc {D['suite_at']} ngày {D['suite_day']}: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); "
                  f"sàn KHÔNG đổi số (trang và hành trình không thêm phép thử nào vào bộ mặc định), head của «Sàn test» giữ cây `{facts['erratum']['commit']}`.")
else:
    SUITE_LINE = f"Bộ mặc định chưa xong lúc ghi sổ (khởi động lúc {D['started']}): sàn giữ nguyên; lượt {facts['next_run']} ghi số đo của nó trước khi viết mã khác."
lines = [
    f"Lượt {RUN} (AD-59i), hạng mục AD-59: review quản trị lần thứ 15 ở đầu lượt (bộ đếm «từ review 8» về 0, lần thứ 16 mở ở đầu lượt {facts['review']['next_run']}) rồi trang phần ba của `#/billing` "
    f"(các mục «Thanh toán giả định», «Hoàn tiền», «Nhắc nợ»; hành trình Chromium thứ tư; phiếu bổ sung trường 8, trường 11 TRƯỚC TRANG — commit riêng của một tệp sổ) và một dòng đính chính cho dòng nhật ký của lượt 122. "
    f"Mọi số lấy từ tệp số đo của lượt (closing-facts-123.json), Git hoặc log; không gõ tay.",
    f"Commit phiếu: {git('log', '-1', '--format=%h %ci', SHEET).strip()} (một tệp sổ; trường 8 đo {S_['amend8']} ký tự, trường 11 đo {S_['amend11']} ký tự trên sàn 500 của cả lượt, còn {S_['note_budget']} ký tự cho ghi tiến độ). "
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} (bốn tệp, KHÔNG có bản ghi khóa runtime — không fingerprint nào được ghi trong lượt này; cha là commit phiếu, ông là ghi sổ của lượt 122 ở {PREV}). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()} (sổ {numstat['docs/AMC-AUTO-DEV-LEDGER.md'][0]} dòng đổi, lưu trữ thêm {numstat['docs/AMC-AUTO-DEV-ARCHIVE.md'][0]} dòng và không bớt dòng nào, bài học thêm {numstat['docs/AMC-AUTO-DEV-LESSONS.md'][0]} dòng).",
    f"Review 15: văn bản do công cụ của phiên chính viết từ `{facts['review']['evidence']}` ({facts['review']['numbers']} số có tên, mỗi số đăng ký một lần bằng `c.fact`); chèn lên đầu phần A trên review 14; "
    f"dòng cửa sổ của phần D đặt ngay trên dòng cửa sổ của review 14; kiểu header " + ("đúng dạng thư viện." if facts["review"]["header_library_shape"] else "dạng mới («viết ở đầu lượt …, ghi vào lưu trữ lúc HH:MM cùng ngày») — sự khớp của lịch sử được script khẳng định riêng, regex của thư viện không đọc dạng này (nêu ở báo cáo của tác tử ghi sổ)."),
    f"Đính chính: dòng nhật ký của lượt {facts['erratum']['of_run']} nói «hai tệp phép thử đã có»; `git show --name-status {facts['erratum']['commit']}` cho thấy {facts['erratum']['total']} tệp ({facts['erratum']['added']} thêm mới, {facts['erratum']['modified']} sửa, đúng {len(facts['erratum']['mod_tests'])} tệp phép thử đã có được sửa: tests/test_billing.py); dòng đã commit không sửa — lưu trữ chỉ thêm dòng.",
    f"Trang: hành trình Chromium thứ tư đỏ trên trang cũ ({T_['journey_red'][0]} lỗi" + (f", {T_['journey_red'][4]} s" if T_['journey_red'][4] else "") + f") rồi {T_['journey_green'][0]} hành trình đạt dưới khóa ({T_['journey_green'][1]} s); {T_['read_n']} lần đọc ({', '.join(T_['readings'])}); ảnh ở `$W/evidence/AD-59/screens-123/`.",
    f"Fingerprint runtime: KHÔNG ghi — ba lần `auto_runtime_lock.py check` trả APPROVED (đầu lượt, cây chưa commit, cây đã commit), không có log append, bản ghi khóa giữ {facts['fingerprint']['count']} fingerprint với `{facts['fingerprint']['fp']}` mới nhất; không migrate.",
    SUITE_LINE,
    "Agents trên bản sao (token, lần dùng công cụ): " + (", ".join((f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" if v["status"] == "completed" else f"{k} {v['status']} (không có tổng token)") for k, v in usage.items()) or "không có tệp usage nào của lượt này") + " (" + ", ".join(f"{k} = {label}" for k, label in (("reader", "đọc sổ"), ("page", "trang"), ("records", "công cụ chốt")) if k in usage) + ").",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join(labels),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r123_spotcheck.py (kết quả ở spotcheck-123.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)" + (f"; hold {HOLD} s" if HOLD is not None else "") + ("; review15-facts.json copied" if copied_review else "; review facts absent (rehearsal)"))
print("skipped:", [c for c in copied if c.startswith("skip")])
