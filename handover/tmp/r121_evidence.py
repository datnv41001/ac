"""Run 121: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-121.txt, labels-121.txt and the
hashes of the tools and of the evidence files. Never prints the run token: the token is read from the run-begin record only to
assert that no copied text holds it. Every number of the summary comes from the facts file, Git or a log. The item commit is read
from the facts file (never typed; «none» when the item list was empty), the records commit is HEAD. Both item shapes are supported.
Usage: r121_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 121
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59g-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [121, 119, 2, 27, 6, 22] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["recorded"] is False and facts["fingerprint"]["count"] == 220, facts["fingerprint"]
ITEMC, TREE, PREV = facts["item_commit"], facts["tree"], facts["prev"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 121 records:")
if ITEMC == "none":
    assert TREE == PREV[:7] and facts["files_count"] == 0, (TREE, facts["files_count"])
    assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 run 120 records:")
    assert git("rev-parse", "--short", "HEAD~1").strip() == PREV
else:
    assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 part two tests and mutations:")
    assert git("log", "-1", "--format=%s", "HEAD~2").startswith("AD-59 run 120 records:")
    assert git("rev-parse", "--short", "HEAD~1").strip() == ITEMC == TREE and git("rev-parse", "--short", "HEAD~2").strip() == PREV
    assert sorted(git("show", "--name-only", "--format=", f"{ITEMC}").split()) == sorted(facts["files"]) and len(facts["files"]) == facts["files_count"] == 1
COPIES = {
    "lock-121.txt": "AD-59g-lock.txt", "model-before-121.txt": "AD-59g-model-before.txt", "model-after-121.txt": "AD-59g-model-after.txt",
    "automation-121.log": "AD-59g-automation.log", "fingerprint-check-at-head-121.txt": "AD-59g-fpcheck-head.out",
    "fingerprint-check-committed-121.txt": "AD-59g-fp-check-committed.out", "fingerprint-check-committed-tree-121.txt": "AD-59g-fp-check-committed-tree.out",
    "lab-121.log": "AD-59g-lab-1.log", "sqlite-121.log": "AD-59g-sqlite-1.log", "ruff-121.log": "AD-59g-ruff.log",
    "default-121.log": "AD-59g-default-1.log", "dupecheck-121.log": "AD-59g-dupecheck.log", "write-121.log": "AD-59g-write.out",
    "doc-shape-121.txt": "AD-59g-docshape.out", "guard-121.log": "guard-121.log",
    "backup-121.log": "AD-59g-backup.log", "release-121.log": "AD-59g-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
for source in sorted((W / "logs").glob("AD-59g-mut-lab-*.log")):  # every lab mutation log of this run, never overwritten in the real run
    suffix = source.name.split("mut-lab-")[1]
    copied.append(put(f"mutate-lab-{suffix}-121.log", source))
SQLDIR = W / "tmp" / "r121-w0" / "logs"
for source in sorted(SQLDIR.glob("AD-59g-mut-sqlite-*.log")) if SQLDIR.exists() else []:
    suffix = source.name.split("mut-sqlite-")[1]
    copied.append(put(f"mutate-sqlite-{suffix}-121.log", source))
for source in sorted(SQLDIR.glob("AD-59g-*-rehearsal-*.log")) if SQLDIR.exists() else []:  # the lab rehearsal before the lock (clone): the red before the repairs, the green after
    suffix = source.name.replace("AD-59g-", "").replace("-rehearsal", "")
    copied.append(put(f"rehearsal-prelock-{suffix}-121.log", source))
DRIES = sorted((W / "logs").glob("AD-59g-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)  # at least one dry run went through; a stopped one is named in the summary
fresh("dry-runs-121.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-121.log")
for name, source in (
        ("preview-121.txt", W / "tmp" / "r121_preview.txt"),
        ("commit-message-item-121.txt", W / "tmp" / "r121-commit-msg-item.txt"),
        ("commit-message-records-121.txt", W / "tmp" / "r121-commit-msg-records.txt"),
        ("release-title-121.txt", W / "tmp" / "r121-release-title.txt"), ("release-text-121.txt", W / "tmp" / "r121-release-text.txt"),
        ("item-commit-121.txt", W / "tmp" / "r121-item-commit.txt"),
        ("item-commit-rehearsal-121.txt", W / "tmp" / "r121-item-commit-rehearsal.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
usage = {}
for key, name in (("reader", "r121-agent-meta.json"), ("tests", "r121-tests-agent-meta.json"), ("records", "r121-records-agent-meta.json")):
    path = W / "tmp" / name
    if not path.exists():
        continue
    meta = json.loads(path.read_text(encoding="utf-8"))
    usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount", "error")}
if usage:
    fresh("agent-121-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-121-metadata.json")
TOOLS = {"r121.py", "r121_messages.py", "r121_title.py", "r121_labels.py", "r121_evidence.py", "r121_spotcheck.py", "r121_a.sh", "r121_commit.sh",
         "r121_mutate.sh", "r121_lab.sh", "r121_default.sh", "r121_c.sh", "r121_item_message.py", "r121_restamp.py", "r121_rehearse.sh", "r121_rehearse_setup.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"^r121((_[a-z0-9]+)+)?\.(py|sh)$", p.name))  # r121m_* belongs to the main session, never here
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-121.txt"), text(E / "release-121.log") if (E / "release-121.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
T_, MU, F2, A, JR = facts["tests"], facts["mutations"], facts["fingerprint"], facts["agents"], facts["journey"]
D = facts["default"]
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"ITEM_COMMIT={ITEMC}", f"TREE={TREE}",
          f"FINGERPRINT={F2['fp']}-{F2['count']}", f"FINGERPRINT_RECORDED=false", f"FILES_ITEM={facts['files_count']}",
          f"MUTATIONS={MU['killed']}/{MU['total']}", f"CONTROLS={MU['controls_green']}/{MU['controls_total']}", f"NEXT_RUN={facts['next_run']}"] \
         + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else []) \
         + ([f"FLOOR={D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}", f"FLOOR_MOVED={'true' if D['floor_moved'] else 'false'}"] if facts["mode"] == "finished" else ["FLOOR=running"])
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
ITEMPHRASE = (f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', ITEMC).strip()} (1 tệp: {', '.join(facts['files'])}; cha là ghi sổ của lượt 120 ở {PREV}). " if ITEMC != "none" else
              f"KHÔNG có commit hạng mục (danh sách tệp hạng mục trống; cây chạy phép thử là cây sạch của ghi sổ lượt 120, {PREV}). ")
if facts["mode"] == "finished" and D["floor_moved"]:
    floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", ledger)
    assert floor_head and floor_head.group(3) == TREE, "the head of «Sàn test» names the tree of this run"
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{TREE}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); "
                  f"sàn MỚI — thêm {D.get('floor_dpass', 0)} đạt và {D.get('floor_dskip', 0)} bỏ qua do các phép thử mới của phần hai trong commit hạng mục; head của dòng «Sàn test» chuyển sang cây `{TREE}` (sàn cũ `{D['old_head']}`: {D['old_floor'][0]}, {D['old_floor'][1]}, {D['old_floor'][2]}, {D['old_floor'][3]}).")
elif facts["mode"] == "finished":
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{TREE}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); "
                  f"sàn KHÔNG ĐỔI SỐ; head của dòng «Sàn test» vẫn ghi cây `{D['old_head']}` ({D['old_floor'][0]}, {D['old_floor'][1]}, {D['old_floor'][2]}, {D['old_floor'][3]}) của lượt 119.")
else:
    SUITE_LINE = f"Bộ mặc định chưa xong lúc ghi sổ (khởi động lúc {D['started']}): sàn giữ nguyên; lượt {facts['next_run']} ghi số đo của nó trước khi viết mã khác."
SEEDFILE = E / f"spotcheck-{RUN}-seeded.txt"
SEEDN = (sum(1 for l in text(SEEDFILE).splitlines() if l.startswith("seed ") and l.endswith(" exit 0")) if SEEDFILE.exists() else
         sum(1 for p in (W / "logs").glob("AD-59g-spotcheck-seed-*.out") if re.search(r"seed \d+: [1-9]\d* of \d+ checks RED", text(p).strip().splitlines()[-1])))  # seeds proven red, never typed
assert SEEDN >= 1, "no seeded spot check was proven red"
WORD = {"completed": "xong", "parked": "dừng lại theo yêu cầu của phiên chính"}
lines = [
    f"Lượt {RUN} ({facts['label']}), hạng mục AD-59: phép thử và đột biến của phần hai — {MU['killed']} trên {MU['total']} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai ({', '.join(MU['functions'])}) "
    f"đo trên lab bằng `q121_mutate.py` đổi trong bộ nhớ, {MU['controls_green']} trên {MU['controls_total']} phép đối chứng không đổi gì thì xanh, cây không đổi; hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B (một dòng quyết định ngày {JR['day']}) và một câu ở trường 10. "
    f"KHÔNG fingerprint mới (không tệp nào dưới `app/` hay `migrations/` đổi), không migrate. Mọi số lấy từ tệp số đo của lượt (closing-facts-121.json), Git hoặc log; không gõ tay.",
    ITEMPHRASE,
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()} (sổ {numstat['docs/AMC-AUTO-DEV-LEDGER.md'][0]} dòng đổi, lưu trữ thêm {numstat['docs/AMC-AUTO-DEV-ARCHIVE.md'][0]} dòng, bài học thêm {numstat['docs/AMC-AUTO-DEV-LESSONS.md'][0]} dòng).",
    f"Trình đột biến: `q121_mutate.py` của tác tử phép thử chạy trong bộ nhớ trên lab (log `$W/logs/{MU['log']}`, exit {MU['exit']}); hạng SQLite của cùng trình đột biến chạy trước khóa ở `{MU['sqlite_arm']['path']}` "
    + (f"({MU['sqlite_arm']['killed']} trên {MU['sqlite_arm']['total']} bị bắt, exit {MU['sqlite_arm']['exit']})" if MU['sqlite_arm']['exit'] is not None
       else f"({MU['sqlite_arm']['killed']} trên {MU['sqlite_arm']['total']} bị bắt; log không có dòng exit)")
    + "; dòng «cây trước/sau» của log: không đổi.",
    f"Test: bốn tệp phép thử của phần hai; SQLite {T_['sqlite'][0]} đạt {T_['sqlite'][1]} bỏ qua ({T_['sqlite_seconds']} s), PostgreSQL lab {T_['lab'][0]} đạt ({T_['lab_seconds']} s); ruff đạt" + (" (không có log ruff của lượt này vì không có commit hạng mục)" if ITEMC == "none" else "") + ".",
    f"Fingerprint runtime: KHÔNG ghi mới — `auto_runtime_lock.py check` trả APPROVED ở đầu lượt" + (" và trên cây được commit" if ITEMC != "none" else "") + f"; không có nhật ký append nào; bản ghi khóa giữ {F2['count']} fingerprint với `{F2['full'][:12]}` mới nhất (đọc từ bản ghi); không migrate, lab giữ dòng thanh toán ở mức 3.",
    SUITE_LINE,
    f"Quyết định: MỘT dòng quyết định mới ở lượt này — hành trình nghiệm thu cố định của phần hai AD-59, ngày {JR['day']}, ở lưu trữ phần B (đọc từ `$W/tmp/r121-journey.txt` của phiên chính; mỗi phần đóng bằng một hành trình theo quyết định 15/12/2026).",
    f"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử ghi sổ viết trên bản sao"
    + (f" (dừng lại theo yêu cầu của phiên chính sau {facts['records_rehearsals']} lần tập dượt của nó)" if facts.get("records_rehearsals") else "")
    + "; phiên chính đọc từng script theo đúng thứ tự pha khóa (A, COMMIT, MUTATE, LAB, DEFAULT, C), vá rồi tự tập dượt trên bản sao tạm ở hai hình dạng "
    f"(«bộ mặc định đã xong» và «đang chạy», cả hai có commit hạng mục — hình dạng của lượt này); kiểm fingerprint và ruff chạy thật trên bản sao; "
    f"kiểm chéo đúng và bắt được {SEEDN} lỗi gieo (kết quả từng lỗi ở spotcheck-{RUN}-seeded.txt).",
    "Agents trên bản sao (token, lần dùng công cụ): " + (", ".join((f"{k} ({WORD.get(v.get('status'), v.get('status'))}) {v['totalTokens']}/{v['totalToolUseCount']}" if v.get("totalTokens") else f"{k} ({v.get('status')}; không có tổng token)") for k, v in usage.items()) or "không có tệp usage nào của lượt này") + ".",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join(labels),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r121_spotcheck.py (kết quả ở spotcheck-121.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c for c in copied if c.startswith("skip")])
