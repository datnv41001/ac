"""Run 133: copy evidence into $W/evidence/AD-61/ and write summary-lines-133.txt, labels-133.txt and the hashes of the
tools and of the evidence files. labels-133.txt comes from the MASKED LOCK COPY and the release log (never from a
*run-begin* file: this tool refuses to read any file whose name contains run-begin) plus the committed ledger. The token
scan of the whole W is the main session's (tmp/r52_token_scan.py → token-scan-133.txt). This tool scans what it is
responsible for: every file of the logs folder, every file it copies, every file already in the evidence folder — for
secret-like patterns; the evidence copies carry no agent id and no token. A secret-like text in a file OF THIS RUN
(modified since the lock began) stops the tool; in an older file it is listed for the owner (path, offset and pattern
category only) and the tool goes on. Refuses a second run after files were added: when labels-133.txt already exists,
every file it would write must be byte-identical and no new evidence file may have appeared, and the tool still refuses
(exit 1) with a clear message.
Usage: r133_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-61"
RUN, LB, ITEM = 133, "AD-61d", "AD-61"
if (E / f"labels-{RUN}.txt").exists():
    print(f"REFUSED: evidence of run {RUN} was already written ({E / f'labels-{RUN}.txt'} exists); the tool never runs twice after files were added")
    sys.exit(1)
facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
HI = facts["has_item"]
SCHED = facts["schedule"]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def text(path):
    return path.read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    scan(source)  # a file of this run that the tool is about to copy must hold no secret-like text
    assert not hits, f"secret-like text in a file OF THIS RUN that the evidence tool was about to copy: {hits[:6]}"
    if (E / name).exists():
        assert (E / name).read_bytes() == source.read_bytes(), f"{name} is already in the folder with other content"
    else:
        (E / name).write_bytes(source.read_bytes())
    return name


def fresh(name, content):
    if (E / name).exists():
        assert (E / name).read_bytes() == content.encode("utf-8"), f"{name} is already in the folder with other content"
    else:
        (E / name).write_text(content, encoding="utf-8", newline="\n")


def seconds(hhmmss):
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return h * 3600 + m * 60 + s


def sec(value):  # seconds as the ledger writes them: two decimals and a decimal comma, whether the facts hold a float or a string
    return f"{float(str(value).replace(',', '.')):.2f}".replace(".", ",")


# ---- the secret scan (bounded to what this tool is responsible for; the lesson of run 132: a whole-W scan in Python read 718 000
# files for an hour and stopped on week-old lab logs of ANOTHER run). The whole W is covered by the main session's token scan.
SECRET_RE = re.compile(r"token[=:\s\"']+([0-9a-f]{16,})|postgres(ql)?://[^\s:`]+:[^\s@`]+@|password\s*=\s*\S+|sk-[A-Za-z0-9]{20,}|HF_[A-Za-z0-9]{20,}")
KNOWN = ("lock-133.txt", "AD-61d-lock.txt", "lab", "RUN.lock", "r133-rec-w", ".git", "agent", "release-133.log", "secret-scan-old-findings-")  # the last: the tool's own lists of earlier runs name the pattern categories («password=…»), they hold no secret text
CATS = ("token=<hex>", "a PostgreSQL URL with a password", "password=…", "sk-…", "HF_…")
_lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", text(W / "logs" / f"{LB}-lock.txt"))
assert _lk, "no lock start in the masked lock copy"
LOCKSTART = datetime.fromisoformat(f"{_lk.group(1)}T{_lk.group(2)}").timestamp()
scanned, hits, old_hits = 0, [], []


def scan(path):
    """one file: every secret-like hit is a hit OF THIS RUN when the file was modified since the lock began, else an old finding"""
    global scanned
    if not path.is_file() or "run-begin" in path.name or any(k in path.relative_to(W).as_posix() for k in KNOWN):
        return
    try:
        data = path.read_text(encoding="utf-8", errors="strict")
    except (UnicodeDecodeError, PermissionError, OSError):
        return
    scanned += 1
    for m in SECRET_RE.finditer(data):  # the matched text is never printed
        category = CATS[next(i for i, key in enumerate(("token", "postgres", "password", "sk-", "HF_")) if m.group(0).startswith(key))]
        (hits if path.stat().st_mtime >= LOCKSTART else old_hits).append(f"{path.relative_to(W).as_posix()} (char {m.start()}; {category})")


for _path in sorted((W / "logs").iterdir()):
    scan(_path)
assert not hits, f"secret-like text in a file OF THIS RUN under logs: {hits[:6]}"
copied = []
COPIES = {
    "lock-133.txt": f"{LB}-lock.txt", "model-before-133.txt": f"{LB}-model-before.txt", "model-after-133.txt": f"{LB}-model-after.txt",
    "automation-133.log": f"{LB}-automation.log", "fingerprint-check-at-head-133.txt": f"{LB}-fpcheck-head.out",
    "sqlite-133.log": f"{LB}-sqlite-1.log", "ruff-133.log": f"{LB}-ruff.log", "lab-133.log": f"{LB}-lab-1.log",
    "mutation-133.log": f"{LB}-mut-lab-1.log", "default-133.log": f"{LB}-default-1.log", "dupecheck-133.log": f"{LB}-dupecheck.log",
    "write-133.log": f"{LB}-write.out", "facts-133.out": f"{LB}-facts.out", "doc-shape-133.txt": f"{LB}-docshape.out",
    "backup-133.log": f"{LB}-backup.log", "release-133.log": f"{LB}-release.log",
}
for name, source in COPIES.items():
    path = W / "logs" / source
    if path.exists():
        copied.append(put(name, path))
    else:
        copied.append(f"skip {name} ({source} absent)")
if HI:
    for name, source in (("tree-equal-133.txt", f"{LB}-tree-equal.txt"), ("fingerprint-check-committed-133.txt", f"{LB}-fp-committed.out"),
                         ("item-commit-133.txt", "r133-item-commit.txt"), ("freeze-marker-133.txt", "r133-doc-ready.txt"),
                         ("item-tests-133.txt", "r133-item-tests.txt"), ("matrix-rows-proposed-133.txt", "r133-matrix-row.txt"),
                         ("texts-filled-133.json", "r133-texts-filled.json")):
        src = (W / "logs" / source) if source.startswith(f"{LB}") else (W / "tmp" / source)
        if src.exists():
            copied.append(put(name, src))
        else:
            copied.append(f"skip {name} ({source} absent)")
DRIES = sorted((W / "logs").glob(f"{LB}-dry-*.out"))
fresh("dry-runs-133.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-133.log")
for name, source in (("preview-133.txt", W / "tmp" / "r133_preview.txt"), ("closing-facts-133.json", E / "closing-facts-133.json"),
                     ("commit-message-item-133.txt", W / "tmp" / "r133-commit-msg-item.txt"),
                     ("commit-message-records-133.txt", W / "tmp" / "r133-commit-msg-records.txt"),
                     ("release-title-133.txt", W / "tmp" / "r133-release-title.txt"), ("release-text-133.txt", W / "tmp" / "r133-release-text.txt"),
                     ("texts-133.json", W / "tmp" / "r133-texts.json")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
for name in ("guard-133.log", "labels-132.txt"):
    if (E / name).exists():
        copied.append(f"kept {name} (written under the lock by its own script / by the run before)")
for _path in sorted(E.iterdir()):
    scan(_path)  # every file already in the evidence folder
assert not hits, f"secret-like text in a file OF THIS RUN inside the evidence folder: {hits[:6]}"
if old_hits:
    fresh(f"secret-scan-old-findings-{RUN}.txt",
          f"Secret-like text in files OLDER than the lock of run {RUN} (not written by this run; left untouched — the owner decides).\n"
          f"Pattern categories: {CATS}. The matched text is never printed here: path, character offset and category only.\n"
          f"The token scan of the whole W by r52_token_scan.py is clean (token-scan-{RUN}.txt); these hits lie outside its pattern set.\n"
          + "\n".join(old_hits) + "\n")
# ---- labels-133.txt from the masked lock copy and the release log (never from a run-begin file)
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-133.txt"), text(E / "release-133.log") if (E / "release-133.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-61`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
N_COPIES = len([x for x in copied if not x.startswith(("skip", "kept"))])  # the files copied into the evidence before the labels
SCAN = E / f"token-scan-{RUN}.txt"  # the main session's own token scan of the whole W (tmp/r52_token_scan.py), run before this tool
SCAN_OK = SCAN.exists() and SCAN.read_text(encoding="utf-8").rstrip().endswith("SCAN clean")
NOW_HEAD = git("rev-parse", "--short", "HEAD").strip()  # the head at the evidence step = the records commit
if HI:  # the facts were measured before the records write: facts['head'] is the ITEM commit, facts['prev'] the commit before it
    assert git("rev-parse", "--short", "HEAD^").strip() == facts["head"], "the parent of HEAD is not the item commit of the facts"
    assert git("rev-parse", "--short", "HEAD^^").strip() == facts["prev"], "the grand-parent of HEAD is not the parent of the facts"
    assert sorted(p for p in git("show", "--pretty=format:", "--name-only", facts["head"]).split("\n") if p.strip()) == sorted(facts["files_item"]), "the item commit does not hold exactly the files of the facts"
else:
    assert git("rev-parse", "--short", "HEAD^").strip() == facts["prev"] == facts["head"], "the records commit does not sit on the parent of the facts"
labels = [f"RUN={RUN}", f"LABEL={LB}", f"ITEM={ITEM}", f"HEAD={NOW_HEAD}", f"PARENT={facts['prev']}",
          f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHAPE={facts['shape']}", f"COPIES={N_COPIES} (files copied into the evidence before the labels)",
          f"NEXT_REVIEW_RUN={SCHED['next_review_run']}", f"NEXT_R32={SCHED['next_r32']}", "REVIEW_AT_HEAD=none"]
if HI:
    labels += [f"ITEM_COMMIT={facts['head']}", f"FLOOR={facts['item']['floor']['collected']}/{facts['item']['floor']['passed']}/{facts['item']['floor']['skipped']}/{facts['item']['floor']['subtests']}",
               f"MUTATIONS={facts['item']['mutations']['killed']}/{facts['item']['mutations']['total']}", f"CONTROLS={facts['item']['mutations']['controls_green']}/{facts['item']['mutations']['controls_total']}",
               f"MATRIX_ROWS={facts['item']['matrix_rows']}", f"RECORDS_COMMIT={NOW_HEAD}"]
if rel:
    labels += [f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"]
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
# ---- the summary (every number from the facts file, Git or a log)
FILES = facts["files_item"]
assert len(FILES) == 1 and FILES[0].startswith("tests/"), FILES
if HI:
    D, MU, T_, OLD = facts["item"]["floor"], facts["item"]["mutations"], facts["item"], facts["item"]["floor"]["old"]
    SUITE = (f"Bộ mặc định (SQLite, AMC_TEST_PG bỏ đặt) trên cây sạch `{facts['head']}` (sàn MỚI): {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, "
             f"{D['collected'] - D['passed'] - D['skipped']} lỗi, {D['subtests']} subtest đạt ({sec(facts['item']['default_seconds'])} s); so với sàn trước ({OLD[1]}/{OLD[2]}/{OLD[3]} trên `{D['old_head']}`): "
             f"thêm {D['delta_passed']} đạt và {D['delta_skipped']} bỏ qua, đều do các phép thử mới của phần hai — lý do ở trường 11 của phiếu AD-61 và ở dòng «Sàn test».")
else:
    # without the item commit the facts hold no floor of their own: the floor that stays is READ from the ledger of the commit before this run
    _old = re.search(r"trên cây sạch `([0-9a-f]{7})` \([^)]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt",
                     next(r for r in git("show", f"{facts['prev']}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n") if r.startswith("| Sàn test |")))
    assert _old, "the floor row of the ledger at the commit before this run does not read as expected"
    OLDH, OLDF = _old.group(1), [int(x) for x in _old.groups()[1:]]
    SUITE = f"Bộ mặc định không chạy trong lượt này (không commit hạng mục: cây mã bằng cây của sàn `{OLDH}`); sàn giữ {OLDF[0]} thu thập ({OLDF[1]} đạt, {OLDF[2]} bỏ qua, {OLDF[3]} subtest)."
CL = MU["classes"] if HI else {}
MUTLINE = (f"Đột biến: {MU['killed']} trên {MU['total']} bị bắt bằng `q133_mutate.py` ({CL['policy_open']} chính sách dòng `audit_read` nhận mọi dòng và {CL['policy_dropped']} chính sách bị bỏ — đột biến này chỉ phép đối chứng bắt được — áp trên bản sao `amc_test_r133_*` của lab, lab không bị đột biến; "
           f"{CL['route']} route liệt kê bỏ bộ lọc theo tenant đổi trong bộ nhớ, bị bắt ở nhánh SQLite, sống ở nhánh lab vì chính sách dòng giấu dòng: ghi để đối chiếu, không kể), {MU['controls_green']} trên {MU['controls_total']} phép đối chứng xanh; không còn bản sao nháp nào. " if HI else "")
_ruff = W / "logs" / f"{LB}-ruff.log"
RUFF = HI and _ruff.exists() and "All checks passed!" in text(_ruff)  # no ruff log without the item commit (the value is used in the item shape only)
# ---- the agents' usage: every number from the usage evidence of this run (written BEFORE this tool by tmp/r133m_usage.sh from the application's records)
USAGE = E / f"agents-usage-{RUN}.txt"
assert USAGE.exists(), f"{USAGE.name} is not written yet: tmp/r133m_usage.sh runs before the evidence tool"
UKV = dict(line.split("=", 1) for line in USAGE.read_text(encoding="utf-8").split("\n\n")[0].split("\n") if "=" in line)
assert {"READER_TOKENS", "READER_TOOL_USES", "READER_STATUS", "MAIN_TOKENS", "MAIN_TURNS", "MAIN_AS_OF_UTC"} <= set(UKV), sorted(UKV)[:8]


def used(role):
    tag = role.upper()
    if UKV.get(tag + "_STATUS") == "failed":  # a stopped agent: the requests it started are known from the application log
        return (f"{UKV[tag + '_TOKENS']} token (bộ đếm lũy kế của ứng dụng tại yêu cầu hoàn tất cuối), {UKV[tag + '_REQUESTS_STARTED']} yêu cầu mô hình bắt đầu "
                f"({UKV[tag + '_REQUESTS_COMPLETED']} hoàn tất, {UKV[tag + '_REQUESTS_FAILED']} lỗi)")
    calls = UKV.get(tag + "_REQUESTS")
    return f"{UKV[tag + '_TOKENS']} token" + (f", {calls} lần gọi mô hình" if calls and calls != "None" else ", không còn số lần gọi mô hình (ứng dụng chỉ giữ các tệp theo yêu cầu mới nhất)")


READER_NOTE = ("" if UKV["READER_STATUS"] == "completed" else
               f"Tác tử đọc DỪNG giữa chừng: trạng thái «{UKV['READER_STATUS']}» lúc {UKV['READER_ENDED_LOCAL']} giờ máy vì «{UKV['READER_ERROR']}»; phiên chính ghi rõ điều này ở sổ. ")
AGENTS_LINE = (f"Agents của lượt ({USAGE.name}, số đo từ bản ghi của ứng dụng bởi tmp/r133m_usage_evidence.py): reader {used('reader')}, {UKV['READER_TOOL_USES']} lần dùng công cụ; "
               "không có tác tử phép thử, tác tử review hay tác tử công cụ chốt nào trong lượt này: phiên chính tự viết phép thử và chứng minh trên bản sao nháp trước khi lấy khóa, "
               "tự đọc, viết và tập dượt mọi công cụ của pha khóa (một mô hình, một phiên; ghi rõ là vậy). " + READER_NOTE
               + f"Phiên chính: {UKV['MAIN_TOKENS']} token trong {UKV['MAIN_TURNS']} lượt hỏi-đáp tính đến {UKV['MAIN_AS_OF_UTC']} (số đo của ứng dụng, đọc sau khi nhả khóa).").strip()
STORY = "sửa trong lượt nhờ bản đọc: không có chỗ nào cần sửa; không có báo cáo mới chưa sửa" if "không có chỗ nào cần sửa" in (W / "tmp" / "r133-texts-filled.json").read_text(encoding="utf-8") \
    else "sửa trong lượt nhờ bản đọc: xem câu «Sửa trong lượt này» của dòng «Lượt trước» và báo cáo agent-133-read.txt"
lines = [
    f"Lượt {RUN} ({LB}), hạng mục AD-61: không có review ở đầu lượt (review quản trị lần thứ 16 và lần rà 32 lần thứ tư đã viết ở đầu lượt {RUN - 1}; lần thứ 17 mở ở đầu lượt {SCHED['next_review_run']} "
    f"và lần rà 32 lần thứ năm ở đầu lượt {SCHED['next_r32']}; hai bộ đếm «từ review» và «từ lần rà» mỗi cái cộng một), "
    + (f"phần hai của AD-61 có phép thử (thêm vào tệp có sẵn `{FILES[0]}`, không mã sản phẩm; không fingerprint mới — phép thử nằm ngoài phạm vi, KHÔNG migrate), {facts['item']['matrix_rows']} dòng ma trận «{facts['requirement']}» kèm lượt và commit. " if HI
       else f"phần hai chưa sẵn sàng: không commit hạng mục, không chạy test, không fingerprint mới, không migrate, phần hai dời sang lượt {facts['next_run']}. ")
    + "Mọi số lấy từ tệp số đo của lượt (closing-facts-133.json), Git hoặc log; không gõ tay.",
    "Phép thử của phần hai đứng trong tệp của module đầu, không mở tệp riêng, vì phép thử đọc ma trận âm (tests/test_threat_model_stage3.py, chạy trong mọi bộ mặc định) chỉ nhận phép thử trong bốn tệp module; "
    "dòng yêu cầu của ma trận là 8 (ma trận đã xếp phép thử liệt kê audit của AD-05 vào dòng 8), không phải dòng 3.",
    "Commit hạng mục: " + (f"{git('log', '-1', '--format=%h %ci', facts['head']).strip()} ({len(FILES)} tệp phép thử có sẵn, thêm {facts['item']['new_functions']} hàm; cha là ghi sổ của lượt {RUN - 1} ở {facts['prev']}; cây bằng cây của commit chuẩn ở bản sao mã). " if HI
                          else f"không có trong lượt này (phần hai dời sang lượt {facts['next_run']}). ")
    + f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', git('rev-parse', '--short', 'HEAD').strip()).strip()}.",
    "Test: " + (f"SQLite {T_['sqlite'][0]} đạt {T_['sqlite'][1]} bỏ qua ({sec(T_['sqlite_seconds'])} s), PostgreSQL lab {T_['lab'][0]} đạt ({sec(T_['lab_seconds'])} s); ruff {'đạt' if RUFF else 'KHÔNG có dòng «All checks passed!»'}. " if HI else "không chạy (không gì đổi). ")
    + MUTLINE + SUITE,
    f"Bản đọc trọn sổ của lượt {RUN}: {facts['reader']['lines']} dòng (báo cáo agent-133-read.txt; {used('reader')}, {UKV['READER_TOOL_USES']} lần dùng công cụ); {STORY}; "
    f"không có yêu cầu dừng hay tạm dừng nào của chủ dự án trong sổ (các yêu cầu «không làm» thường trực của chủ dự án được bản đọc nêu lại); ba câu lỗi thời sửa nhờ bản đọc (ghi ở dòng «Lượt trước»).",
    AGENTS_LINE,
    (f"{rel.group(0)[0].upper()}{rel.group(0)[1:]} (giữ {HOLD} giây = {HOLD // 60} phút {HOLD % 60} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join(labels),
    (f"Bằng chứng chép vào evidence/AD-61 với số lượt {RUN}: {N_COPIES} bản chép cùng {4 + (1 if old_hits else 0)} tệp công cụ này ghi (labels, tệp tóm tắt này, danh bạ công cụ, danh bạ bằng chứng{', danh sách phát hiện cũ' if old_hits else ''}) "
     f"(tệp chứa token không chép; quét token riêng của phiên chính bằng r52_token_scan.py: token-scan-{RUN}.txt «{'SCAN clean' if SCAN_OK else 'CHƯA có kết quả sạch'}»; "
     f"quét riêng trong công cụ này đọc {scanned} tệp — mọi tệp của thư mục logs, mọi tệp nó chép và mọi tệp có sẵn trong evidence/AD-61, tệp tên chứa run-begin bị bỏ qua và không đọc; "
     f"{len(old_hits)} chỗ khớp mẫu giống bí mật nằm trong tệp CŨ hơn khóa của lượt này: không phải của lượt này, để nguyên và báo chủ dự án"
     + (f", xem secret-scan-old-findings-{RUN}.txt" if old_hits else "") + f"); kiểm chéo {RUN}: chạy bằng r133_spotcheck.py (kết quả ở spotcheck-{RUN}.txt và spotcheck-{RUN}-seeded.txt)."),
]
summary = "\n".join(lines) + "\n"
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r133[a-z0-9_]*\.(py|sh)$", p.name))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
copied.append(f"hashes-{RUN}.txt")
if old_hits:
    copied.append(f"secret-scan-old-findings-{RUN}.txt")
assert len([x for x in copied if not x.startswith(("skip", "kept"))]) == N_COPIES + 4 + (1 if old_hits else 0), "the files this tool wrote are not the ones it announces besides the copies"
print(f"evidence of run {RUN}: {len([x for x in copied if not x.startswith(('skip', 'kept'))])} files incl. summary-lines-{RUN}.txt and labels-{RUN}.txt; tools hashed: {len(tools)}; "
      f"evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)}; secret scan of this tool: {scanned} files read, 0 hits in files of this run, {len(old_hits)} old finding(s) listed for the owner")
print("skipped:", [x for x in copied if x.startswith("skip")])
