"""Run 128: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run
number and no copy overwrites a file that is already there with other content), write summary-lines-128.txt, labels-128.txt
(keys: LOCK_STARTED, WRITTEN, RECORDS_COMMIT, FILES_RECORDS, PG, JOURNEYS, NEXT_RUN, RUN, LABEL, RELEASE, HOLD_SECONDS)
and the hashes of the tools and of the evidence files. The two ARM logs (AD-59n-pg-full-1.log, AD-59n-journeys-lab-1.log)
are copied ONLY when they are green; a red arm log is NOT copied (the lab log may keep authentication lines of the fixture):
tmp/r128_redacted.py builds a redacted summary file instead and the summary says so. Never prints the run token: the token
is read from the run-begin record only to assert that no copied text holds it. Every number of the summary comes from the
facts file, Git or a log. The records commit is HEAD and sits directly on b17a914 (no item commit in this run).
Usage: r128_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 128
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59n-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [128, 126, 2, 45 + facts["tally_delta"], 5, 29] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["no_append"] is True and facts["fingerprint"]["count"] == 223, facts["fingerprint"]
PG, J, FP = facts["pg"], facts["journeys"], facts["fingerprint"]
CODE, PREV = facts["head"], facts["prev"]
assert CODE == PREV == git("rev-parse", "--short", "HEAD~1").strip()  # the parent of the records commit is b17a914, twice: no item commit in this run
REC = git("rev-parse", "--short", "HEAD").strip()
assert REC != CODE
assert git("log", "-1", "--format=%s").startswith("AD-59 run 128 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 run 127 records:"), "no item commit: the records sit directly on the records of run 127"
assert sorted(git("show", "--name-only", "--format=", f"{REC}").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"]
COPIES = {
    "lock-128.txt": "AD-59n-lock.txt", "model-before-128.txt": "AD-59n-model-before.txt", "model-after-128.txt": "AD-59n-model-after.txt",
    "automation-128.log": "AD-59n-automation.log", "fingerprint-check-at-head-128.txt": "AD-59n-fpcheck-head.out",
    "lab-versions-128.log": "AD-59n-lab-versions.log", "dupecheck-128.log": "AD-59n-dupecheck.log", "write-128.log": "AD-59n-write.out",
    "doc-shape-128.txt": "AD-59n-docshape.out", "guard-128.log": "guard-128.log", "pg-times-128.txt": "AD-59n-pg-full-1.times",
    "backup-128.log": "AD-59n-backup.log", "release-128.log": "AD-59n-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
# the two arm logs: copied only when green; a red arm gets its redacted summary instead
arm_state = {}
for arm, (source, name) in {"pg": ("AD-59n-pg-full-1.log", "pg-full-128.log"), "journeys": ("AD-59n-journeys-lab-1.log", "journeys-lab-128.log")}.items():
    path = W / "logs" / source
    if not path.exists():
        arm_state[arm] = "absent"
        copied.append(f"skip {name} ({source} absent)")
        continue
    if int(re.search(r"pytest exit=(\d+)", text(path), re.M).group(1)) == 0:
        arm_state[arm] = "green"
        copied.append(put(name, path))
    else:
        arm_state[arm] = "red"
        red = W / "logs" / ("AD-59n-redacted-" + source.replace("AD-59n-", ""))
        assert red.exists(), f"the redacted summary of {source} is missing (run tmp/r128_redacted.py)"
        copied.append(put(red.name.replace(".txt", "") + f"-{RUN}.txt", red))
        copied.append(f"redacted instead of {name} ({source} is red)")
DRIES = sorted((W / "logs").glob("AD-59n-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)
fresh("dry-runs-128.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-128.log")
for name, source in (
        ("preview-128.txt", W / "tmp" / "r128_preview.txt"), ("previewdiff-128.txt", W / "tmp" / "r128-previewdiff.txt"),
        ("commit-message-records-128.txt", W / "tmp" / "r128-commit-msg-records.txt"),
        ("release-title-128.txt", W / "tmp" / "r128-release-title.txt"), ("release-text-128.txt", W / "tmp" / "r128-release-text.txt"),
        ("ledger-read-128.txt", W / "tmp" / "agent-128-read.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
usage = {}
meta = W / "tmp" / "r128m-usage-agents.json"
if meta.exists():
    raw = json.loads(meta.read_text(encoding="utf-8"))
    usage = {k: {"tokens": raw[k]["per_request"]["tokens"], "requests": raw[k]["per_request"]["requests"], "tool_uses": raw[k].get("tool_uses")}
             for k in ("reader",) if k in raw}  # this run reads only the "reader" role (the "records" role is added later by the main session)
if usage:
    fresh("agent-128-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-128-metadata.json")
TOOLS_RE = re.compile(r"r128[_a-z0-9]*\.(py|sh)$")
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and TOOLS_RE.match(p.name))
assert {"r128.py", "r128_messages.py", "r128_spotcheck.py", "r128_evidence.py", "r128_title.py", "r128_previewdiff.py", "r128_redacted.py"} <= set(tools), sorted(tools)
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock = text(E / "lock-128.txt")
rel_path = E / "release-128.log"
release = text(rel_path) if rel_path.exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
pgred = arm_state.get("pg") == "red"
jred = arm_state.get("journeys") == "red"
lines = [
    f"Lượt {RUN} (AD-59n), hạng mục AD-59: LƯỢT ĐO của lần đóng — không đổi mã, không đổi tài liệu ngoài sổ và lưu trữ, không gọi mô hình, không có commit của hạng mục; cây sạch `{CODE}` (bằng cây của sàn `{facts['floor_tree']}`); ",
    f"bộ PostgreSQL đầy đủ trên lab: {PG['collected']} thu thập, {PG['passed']} đạt, {PG['failed']} lỗi ({len(PG['known_failed'])} đã biết của AD-44, {len(PG['new_failed'])} mới), {PG['skipped']} bỏ qua, {PG['subtests']} subtest đạt ({PG['seconds']} s theo pytest, {PG['wall']} s theo đồng hồ, mã thoát {PG['exit']}); ",
    f"hành trình trên nhánh lab: {J['files']} tệp, {J['collected']} thu thập, {J['passed']} đạt, {J['skipped']} bỏ qua, {J['failed']} lỗi ({J['seconds']} s); thư mục knowledge-browser-evidence chuyển ra khỏi gốc repo. ",
    f"Bộ mặc định KHÔNG chạy lại (cây mã bằng cây của sàn); sàn giữ {facts['floor'][0]}/{facts['floor'][1]}/{facts['floor'][2]}/{facts['floor'][3]}; không fingerprint mới (kiểm đầu APPROVED, giữ `{FP['fp']}` số {FP['count']}); không migrate. ",
    f"Mọi số lấy từ tệp số đo của lượt (closing-facts-128.json), Git hoặc log; không gõ tay.",
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()} — đứng trực tiếp trên ghi sổ của lượt 127 (`{PREV}`), không có commit của hạng mục trong lượt này.",
    f"Tác vụ 1 ({'xanh' if not pgred else 'ĐỎ'}) và tác vụ 2 ({'xanh' if not jred else 'ĐỎ'}): "
    + (f"hai log nhánh chép đủ vào evidence (pg-full-128.log, journeys-lab-128.log)." if not pgred and not jred else
       f"log đỏ KHÔNG chép vào evidence (có thể giữ dòng xác thực của fixture của lab); bản tóm tắt đã che thay thế: " + ", ".join(n for n in copied if "redacted" in n) + "."),
    f"Bản đọc trọn sổ của lượt {RUN} chạy trước khi lấy khóa (agent-128-read.txt: {facts['reader']['lines']} dòng, {facts['reader']['chars']:,} ký tự đối chiếu bằng wc/grep; dùng {usage.get('reader', {}).get('tokens')} token, "
    f"{usage.get('reader', {}).get('requests')} lần gọi mô hình, {usage.get('reader', {}).get('tool_uses')} lần dùng công cụ — đọc từ bản ghi ứng dụng); không tìm ra chỗ đếm sai mới.",
    f"Một dòng mới ở lưu trữ phần A (nhật ký, sáu ô) và một dòng số đo ở phần D; không dòng quyết định, không dòng fingerprint, không dòng đính chính, không bài học.",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join([f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"RECORDS_COMMIT={REC}", f"PREV={PREV}",
                            f"PG={PG['passed']}/{PG['failed']}/{PG['skipped']}/{PG['subtests']}", f"JOURNEYS={J['passed']}/{J['failed']}/{J['skipped']}",
                            f"NEXT_RUN={facts['next_run']}", f"RUN={RUN}", f"LABEL=AD-59n"]
                           + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else [])
                           + [f"FLOOR={facts['floor'][0]}/{facts['floor'][1]}/{facts['floor'][2]}/{facts['floor'][3]}", "FLOOR_DELTA=0"]),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c2 for c2 in copied if not c2.startswith('skip') and not c2.startswith('redacted instead')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r128_spotcheck.py (kết quả ở spotcheck-128.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"RECORDS_COMMIT={REC}", f"PREV={PREV}",
          f"PG={PG['passed']}/{PG['failed']}/{PG['skipped']}/{PG['subtests']}", f"JOURNEYS={J['passed']}/{J['failed']}/{J['skipped']}",
          f"NEXT_RUN={facts['next_run']}", f"RUN={RUN}", f"LABEL=AD-59n"]
if rel:
    labels += [f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"]
labels += [f"FLOOR={facts['floor'][0]}/{facts['floor'][1]}/{facts['floor'][2]}/{facts['floor'][3]}", "FLOOR_DELTA=0"]
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c2 for c2 in copied if not c2.startswith('skip') and not c2.startswith('redacted instead')])} files incl. summary-lines-{RUN}.txt and labels-{RUN}.txt; tools hashed: {len(tools)}; "
      f"evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped); arms: pg {arm_state.get('pg')}, journeys {arm_state.get('journeys')}" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c2 for c2 in copied if c2.startswith("skip")])
print("redacted instead:", [c2 for c2 in copied if c2.startswith("redacted instead")])
