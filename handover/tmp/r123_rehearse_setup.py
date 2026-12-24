"""Run 123: build the temporary workspace `$W/tmp/r123-recw` for the records rehearsal (a fresh copy every time; nothing outside
it and the given clone is touched). It copies the tools the closing script imports and every r123/r123rec tool (byte-identical,
hashes printed), the public logs the closing reads (the release log of run 122 and the run tally with its folded marker), the
page inputs of the page agent (the sheet texts of tmp/r123-page, the observations JSON and the red journey log of tmp/r123-w —
all copies inside THIS workspace, never into $W/logs), and writes FICTITIOUS logs for this run (a masked lock copy with a start
after the release of run 122, a run-begin with a fictitious token, the model measures, the automation log — the REAL one of this
run when it exists, else a placeholder with `enabled: 1 | status: active`; the placeholder journey log whose BODY is the main
session's verify run of the four journeys on the clone when that log exists — the tree line is rewritten by the rehearse script —
and the default-suite log, complete with the REAL floor numbers 1310/794/516/43 in the finished mode, only started in the
`--suite-running` mode). The PLACEHOLDER/REAL ITEM FILES: --real copies the four page files from the code clone r123-clone
(requires tmp/r123-page-report.txt to exist), else clearly marked copies of the committed files (the journey file with a marker
comment, so it holds three journeys). The REAL steps of the rehearsal (the fingerprint checks, the sheet amendment and commit,
the copy, ruff, the item commit, the dry run, the write, the guard, the messages, the records commit) produce their own logs.
Modes (after the two positional arguments):
  (default)                 build the workspace and the placeholder item files
  --journey-tree <SHEET7>   rewrite the journey placeholder's tree line with the sheet commit
  --default-tree <CODE7>    rewrite the default placeholder's tree line with the item commit
  --real                    take the item files, the sheet texts, the observations and the screenshots from the REAL page inputs
Usage: r123_rehearse_setup.py <W> <clone> [--suite-running | --journey-tree H | --default-tree H | --real]"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
REST = sys.argv[3:]
RUNNING = "--suite-running" in REST
REAL = "--real" in REST
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r123-recw"
PREV = "5e78f8f"
LB = "AD-59i"
PASS, SKIP, SUB = 794, 516, 43  # the REAL floor numbers of run 122: a page run keeps them (read from the ledger below, never invented)
COLL = PASS + SKIP
assert COLL == 1310


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def sec(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


# the floor numbers are read from the ledger of PREV by command (never typed into a text)
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
floor_line = next(line for line in prev_led.split("\n") if line.startswith("| Sàn test |"))
headm = re.search(r"trên cây sạch `([0-9a-f]{7})`.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", floor_line)
assert headm and (int(headm.group(2)), int(headm.group(3)), int(headm.group(4)), int(headm.group(5))) == (COLL, PASS, SKIP, SUB), headm and headm.groups()

if "--journey-tree" in REST:
    SHEET7 = REST[REST.index("--journey-tree") + 1]
    jl = WS / "logs" / f"{LB}-journey-1.log"
    lines = jl.read_text(encoding="utf-8").split("\n")
    assert lines[0].startswith("tree 0000000+page uncommitted=4 |"), lines[0]
    lines[0] = f"tree {SHEET7}+page uncommitted=4 | browser journey tests/browser_billing.py (four journeys), AMC_TEST_PG unset, started " + lines[0].split("started ", 1)[1]
    jl.write_text("\n".join(lines), encoding="utf-8", newline="")
    print(f"journey placeholder rewritten: tree {SHEET7}+page uncommitted=4")
    sys.exit(0)
if "--default-tree" in REST:
    CODE7 = REST[REST.index("--default-tree") + 1]
    defl = WS / "logs" / f"{LB}-default-1.log"
    lines = defl.read_text(encoding="utf-8").split("\n")
    assert lines[0].startswith("tree 000000000000 uncommitted=0 |"), lines[0]
    lines[0] = f"tree {CODE7} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started " + lines[0].split("started ", 1)[1]
    defl.write_text("\n".join(lines), encoding="utf-8", newline="")
    print(f"default placeholder rewritten: tree {CODE7} uncommitted=0")
    sys.exit(0)

# ---------------- the build mode ----------------
out = []
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 1. the tools, byte-identical (run_close imports its sibling run_docs_lib; the workspace runs its own copies)
TOOLS = ["run_close.py", "run_docs_lib.py"] + sorted(p.name for p in SRC.iterdir() if p.is_file() and re.match(r"^r123(rec)?[a-z0-9_]*\.(py|sh)$", p.name))
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")

# 2. the inputs the tools of this run read from <W>/tmp
for name in ("r123-item-files.txt", "r123-review-facts.json", "r123-review.txt", "r123-review-window-row.txt", "r123-review-numbers.json", "r116.py", "r109.py", "agent-123-read.txt"):
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"input copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")
# the review-text tool reads the token scan of run 122 and its distance from the post driver in file times: copy2 keeps
# the mtimes; the copied scan file is then re-stamped so its distance to the COPIES' times matches the real distance
for src, dest in ((W / "evidence" / "AD-59" / "token-scan-122.txt", WS / "evidence" / "AD-59" / "token-scan-122.txt"),
                  (SRC / "r122m-post-out.txt", WS / "tmp" / "r122m-post-out.txt")):
    if src.exists():
        shutil.copy2(src, dest)
        out.append(f"input copy2 {src.name} (mtime kept for the review-text tool)")
    else:
        out.append(f"input {src.name} ABSENT (the review-text tool may refuse)")
if (W / "evidence" / "AD-59" / "token-scan-122.txt").exists() and (SRC / "r122m-post-out.txt").exists():
    real_scan = (W / "evidence" / "AD-59" / "token-scan-122.txt").stat().st_mtime
    real_post = os.path.getctime(SRC / "r122m-post-out.txt")
    delta = real_scan - real_post
    copied_scan = WS / "evidence" / "AD-59" / "token-scan-122.txt"
    copied_post_ctime = os.path.getctime(WS / "tmp" / "r122m-post-out.txt")
    os.utime(copied_scan, (copied_post_ctime + delta, copied_post_ctime + delta))
    out.append(f"token-scan copy re-stamped: real distance kept ({delta / 60:.0f} minutes)")
# the review-text tool counts the rehearsal-driver files of runs 121/122 in tmp: copy them so the counts match the real workspace
ndrv = 0
for pat in ("r122m-reh*-driver.out", "r121m-reh*driver*"):
    for p in sorted(SRC.glob(pat)):
        shutil.copy2(p, WS / "tmp" / p.name)
        ndrv += 1
out.append(f"rehearsal-driver files copied for the review-text tool's counts: {ndrv}")

# 3. the page inputs of the page agent, INTO THE WORKSPACE ONLY (never into $W/logs)
REPORT = SRC / "r123-page-report.txt"
if REAL:
    assert REPORT.exists(), "the real page inputs require tmp/r123-page-report.txt to exist"
PAGEDIR = SRC / "r123-page"
(WS / "tmp" / "r123-page").mkdir(parents=True, exist_ok=True)
for name in ("field8-page.txt", "field11-page.txt"):
    src = PAGEDIR / name
    if REAL and src.exists():
        shutil.copyfile(src, WS / "tmp" / "r123-page" / name)
        out.append(f"page sheet text {name}: REAL (sha256[:16] {sha(src)})")
    else:
        body8 = ("Bổ sung ở lượt 123 (HH:MM ngày 17/12/2026), trước khi vẽ trang, trang phần ba của `#/billing` thêm ba mục đúng người nhận: khối `#billing-payments` «Thanh toán giả định» "
                 "(lịch sử các lần thanh toán với trạng thái và khóa yêu cầu, ghi một lần thanh toán), khối `#billing-refunds` «Hoàn tiền» (yêu cầu, duyệt, ghi), khối `#billing-dunning` «Nhắc nợ» (lịch sử chạy và chính sách). "
                 "(PLACEHOLDER of the records rehearsal r123: the real text is tmp/r123-page/field8-page.txt of the page agent)")
        body11 = ("Bổ sung ở lượt 123: hành trình Chromium thứ tư ở `tests/browser_billing.py` cho ba mục của phần ba (đỏ trên trang cũ rồi xanh dưới khóa), số đo bước và lần đọc ở lưu trữ; "
                  "ảnh và số đo ở `$W/evidence/AD-59/screens-123/`. (PLACEHOLDER of the records rehearsal r123)")
        (WS / "tmp" / "r123-page" / "field8-page.txt").write_text(body8, encoding="utf-8", newline="\n")
        (WS / "tmp" / "r123-page" / "field11-page.txt").write_text(body11, encoding="utf-8", newline="\n")
        out.append(f"page sheet texts: PLACEHOLDER ({'the real files were not there' if not REPORT.exists() else 'placeholder requested'})")
# the observations JSON, the screenshots and the red journey log of the page agent (copies in the workspace)
OBS = sorted((SRC / "r123-w").rglob("browser-observations*.json")) if (SRC / "r123-w").exists() else []
(WS / "evidence" / "AD-59" / "screens-123").mkdir(parents=True, exist_ok=True)
if OBS:
    shutil.copyfile(OBS[-1], WS / "evidence" / "AD-59" / "screens-123" / OBS[-1].name)
    out.append(f"observations: REAL copy of {OBS[-1].name}")
else:
    obs = {"browser": "159.0.8154.6", "steps": {"payments_open_to_rows_ms": 41, "refund_form_to_list_ms": 88, "dunning_run_to_schedule_ms": 67},
           "readings": [{"stage": s, "viewport": [w, h], "theme": t} for s in ("payments", "refunds", "dunning") for w, h in ((1440, 900), (820, 1180), (390, 844)) for t in ("light", "dark")]}
    (WS / "evidence" / "AD-59" / "screens-123" / "browser-observations-part3-placeholder.json").write_text(__import__("json").dumps(obs, indent=1), encoding="utf-8", newline="\n")
    out.append("observations: PLACEHOLDER (three stages x three widths x two themes)")
if REAL:
    for png in sorted((SRC / "r123-w").rglob("*.png"))[:200]:
        shutil.copyfile(png, WS / "evidence" / "AD-59" / "screens-123" / png.name)
    out.append(f"screenshots: REAL copies ({len(list((WS / 'evidence' / 'AD-59' / 'screens-123').glob('*.png')))} png)")
else:
    for i in range(18):
        (WS / "evidence" / "AD-59" / "screens-123" / f"part3-placeholder-{i:02d}.png").write_bytes(b"\x89PNG\r\n\x1a\nplaceholder")
    out.append("screenshots: 18 PLACEHOLDER png bytes")
REDS = sorted((SRC / "r123-w").glob("logs/*red*.log")) if (SRC / "r123-w").exists() else []
if REDS:
    shutil.copyfile(REDS[-1], WS / "logs" / f"{LB}-journey-red.log")
    out.append(f"red journey log: REAL copy of {REDS[-1].name}")
else:
    (WS / "logs" / f"{LB}-journey-red.log").write_text(
        "============================= test session starts =============================\n"
        "collected 4 items\n\ntests/browser_billing.py F...\n\n=================================== FAILURES ===================================\n"
        "(PLACEHOLDER of the records rehearsal r123: the fourth journey red on the old page)\n"
        "1 failed, 3 passed in 30.00s\n\npytest exit=1\n", encoding="utf-8", newline="\n")
    out.append("red journey log: PLACEHOLDER (1 failed, 3 passed)")

# 4. the public logs the closing reads
shutil.copyfile(LOGS / "AD-59h-release.log", WS / "logs" / "AD-59h-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
rel = (WS / "logs" / "AD-59h-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)

# 5. the fictitious logs of this run: the lock two minutes ago on TODAY, after the release of run 122
TODAY = datetime.now().strftime("%Y-%m-%d")
NOW = datetime.now()
LOCK_S = max(sec(RELEASE) + 3 * 60, sec(NOW.strftime("%H:%M:%S")) - 120)
if LOCK_S >= 24 * 3600:
    LOCK_S = sec(RELEASE) + 8 * 60
LOCK_AT = f"{LOCK_S // 3600:02d}:{LOCK_S % 3600 // 60:02d}:{LOCK_S % 60:02d}"
gap = (LOCK_S - sec(RELEASE)) // 60
assert 0 < gap <= 60 * 24 * 3, gap
TOKEN = hashlib.sha256(b"r123 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={TODAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / f"{LB}-model-before.txt").write_text("model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-after.txt").write_text("model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
if (LOGS / f"{LB}-automation.log").exists():
    (WS / "logs" / f"{LB}-automation.log").write_bytes((LOGS / f"{LB}-automation.log").read_bytes())
    out.append("automation log: the REAL log of this run")
else:
    (WS / "logs" / f"{LB}-automation.log").write_text(
        "title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\n"
        "stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\nIDENTICAL\n(rehearsal placeholder log: the real run writes its own output)\n",
        encoding="utf-8", newline="\n")
    out.append("automation log: placeholder with `enabled: 1 | status: active`")

# 6. the placeholder journey log (its BODY is the main session's verify run of the four journeys when that exists) and the default-suite log
VERIFY = SRC / "r123-w" / "logs" / "AD-59i-page-main-verify.log"
JLOG = WS / "logs" / f"{LB}-journey-1.log"
if VERIFY.exists():
    body = VERIFY.read_text(encoding="utf-8", errors="replace")
    if "pytest exit=" not in body:
        body += "\npytest exit=0\n"
    body = body + "\n(rehearsal placeholder: tree line rewritten by the rehearse script; body copied from the main session's verify run on the CLONE, not a run log)\n"
else:
    body = ("============================= test session starts =============================\ncollected 4 items\n\n"
            "....\n4 passed in 45.00s\n\npytest exit=0\n(rehearsal placeholder log: the real run writes its own output)\n")
JLOG.write_text("tree 0000000+page uncommitted=4 | browser journey tests/browser_billing.py (four journeys), AMC_TEST_PG unset, started 00:00:00 on 2000-01-01\n" + body, encoding="utf-8", newline="\n")
out.append(f"journey log: tree-line placeholder, body {'from the main session verify run (4 journeys)' if VERIFY.exists() else 'PLACEHOLDER'}")
DEFLOG = WS / "logs" / f"{LB}-default-1.log"
if not RUNNING:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\ncollecting ... collected {COLL} items\n"
        f"...........................................ss..............................   [100%]\n"
        f"{PASS} passed, {SKIP} skipped, {SUB} subtests passed in 700.00s (0:11:40)\npytest exit=0\n"
        f"(rehearsal placeholder log with the REAL floor numbers of run 122 read from the ledger: the real suite writes its own output)\n", encoding="utf-8", newline="\n")
else:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\ncollecting ... collected {COLL} items\n"
        f"(rehearsal placeholder log, --suite-running mode: the real suite appends its own output and its final exit line)\n", encoding="utf-8", newline="\n")
base = NOW.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
for name, minutes in ((f"{LB}-journey-1.log", 21), (f"{LB}-default-1.log", 39), (f"{LB}-journey-red.log", 5)):
    stamp = base + sec(LOCK_AT) + minutes * 60
    os.utime(WS / "logs" / name, (stamp, stamp))
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")

# 7. the agent usage files (only the REAL files when they exist)
for name in ("r123-reader-agent-meta.json", "r123-records-agent-meta.json", "r123-page-agent-meta.json"):
    if (SRC / name).exists():
        shutil.copyfile(SRC / name, WS / "tmp" / name)
        out.append(f"agent usage: {name} (the real file)")
    else:
        out.append(f"agent usage: {name} absent (the closing script names the agent in words)")

# 8. the item files: REAL from the code clone (requires the report) or PLACEHOLDER copies of the committed files
PH = WS / "tmp" / "r123-placehold"
if PH.exists():
    shutil.rmtree(PH)
ITEMFILES = [line.strip() for line in (SRC / "r123-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(ITEMFILES) == 4, ITEMFILES
if REAL:
    for path in ITEMFILES:
        src = SRC / "r123-clone" / path
        assert src.exists(), src
        dest = PH / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        assert sha(src) == sha(dest), path
        out.append(f"item file {path}: REAL from r123-clone (sha256[:16] {sha(src)})")
else:
    for path in ITEMFILES:
        text = git("show", f"{PREV}:{path}")
        if path == "tests/browser_billing.py":
            text = text.replace("\r\n", "\n") + "\n\n# PLACEHOLDER of the records rehearsal (r123): the fourth journey of part three is appended here.\n"
        dest = PH / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8", newline="\n")
        out.append(f"item file {path}: PLACEHOLDER (committed copy" + (" + the fourth-journey marker" if path.endswith(".py") and "browser" in path else "") + ")")
assert sorted(p.relative_to(PH).as_posix() for p in PH.rglob("*") if p.is_file()) == sorted(ITEMFILES)
out.append(f"lock of this run: item=AD-59 started {TODAY}T{LOCK_AT} (release of run 122 at {RELEASE}: gap {gap} minutes)")
out.append("default-suite log: " + (f"complete, {COLL}/{PASS}/{SKIP}/{SUB} (the real floor), mtime lock + 39 minutes (finished mode)" if not RUNNING else "started only (--suite-running mode)"))
out.append("placeholder journey/model/automation logs written; fp checks, sheet-write, copy, ruff, write, guard, docshape, dupecheck, dry logs come from the REAL rehearsal steps")
print("\n".join(out))
print(f"r123-recw ready under {WS} (item files: {'REAL from r123-clone' if REAL else 'PLACEHOLDER'})")
