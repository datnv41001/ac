"""Run 131 (records agent): build the temporary workspace ``$W/tmp/r131-rec-w`` for the records rehearsal (a fresh copy every
time; nothing outside it and the given clone is touched; the real repository, the real lab, W/logs and W/evidence are only
READ, never written). REAL inputs first, placeholders only when the real file is not there yet:
  - the texts of the main session W/tmp/r131-texts.json (both shapes in one file; r131.py selects by its shape fact)
  - the facts files W/tmp/r131-review-facts.json and W/tmp/r131-ra32-facts.json -> evidence/AD-61/ under the workspace
  - the item inputs of the tests agent W/tmp/r131-item-files.txt, r131-doc-ready.txt, r131-matrix-row.txt; the item files
    are copied by r131_item.sh from the REAL tests clone W/tmp/r131-clone (a git repo, so the marker's clone-commit check
    runs); without the marker the setup builds a STAND-IN (the three files of HEAD plus one floor-moving test, hashes in a
    stand-in marker of the same shape as finding A)
  - the public inputs agent-131-read.txt, r131m-usage-agents.json, labels-130.txt, AD-61a-release.log, run-tally.log/.folded,
    the automation log of run 130 (same document, same check)
Placeholders written into the workspace: the masked lock copy (a fictitious token), the model measures, the lab log and the
mutation log of the item phases (the lab and the driver are NEVER run in a rehearsal), the review-verify log. The REAL steps
(the runtime lock check, ruff, the targeted tests on SQLite, the default suite, the item commit, the facts step, the fill,
the dry run, the write, the guard, the messages, the records commit) produce their own logs in the workspace.
Modes (after the two positional arguments):
  (default)              build the workspace for the ITEM shape
  --noitem               build for the NO-ITEM shape (no item inputs, no item-phase placeholders)
  --reuse-logs <dir>     seed the logs of this run from an earlier attempt's workspace (byte-identical, so two previews match
                         after masking times)
  --lab-recheck          rewrite the lab placeholder's numbers from the REAL SQLite log of THIS workspace
  --default-tree <H>     rewrite the default and mutation placeholders' tree line with the item commit
Usage: r131_rehearse_setup.py <W> <clone> [--noitem | --reuse-logs DIR | --lab-recheck | --default-tree H]"""
import hashlib
import json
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
NOITEM = "--noitem" in REST
SRC, LOGS, EVID = W / "tmp", W / "logs", W / "evidence"
WS = W / "tmp" / "r131-rec-w"
PREV, LB, PYEXE = "88b5a33", "AD-61b", r"C:\Users\PC\Documents\Codex\2026-11-23\o\outputs\AMC-MAIN-RUNTIME-QUAL\python\python.exe"


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sec(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


def out_line(line):
    print(line, flush=True)


def copy_real_or(src, dst, note):
    if Path(src).exists():
        shutil.copyfile(src, dst)
        assert sha(src) == sha(dst)
        return f"{note}: REAL copy of {Path(src).name} (sha256[:16] {sha(dst)[:16]})"
    return f"{note}: NOT THERE YET (no real file)"


if "--lab-recheck" in REST:
    lab = WS / "logs" / f"{LB}-lab-1.log"
    lines = lab.read_text(encoding="utf-8").split("\n")
    assert lines[0].startswith("tree 0000000 uncommitted=0 |"), lines[0]
    sql = (WS / "logs" / f"{LB}-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^(\d+) passed, (\d+) skipped", sql, re.M)
    assert m, sql[-200:]
    LABN = int(m.group(1)) + int(m.group(2))
    text = "\n".join(lines).replace("collected 90 items", f"collected {LABN} items").replace("90 passed in 40.00s", f"{LABN} passed in 40.00s")
    assert f"{LABN} passed in 40.00s" in text
    lab.write_text(text, encoding="utf-8", newline="")
    out_line(f"lab placeholder rewritten: {LABN} passed on the lab arm (SQLite {m.group(1)} passed {m.group(2)} skipped)")
    sys.exit(0)
if "--default-tree" in REST:
    CODE7 = REST[REST.index("--default-tree") + 1]
    for name, what in ((f"{LB}-default-1.log", "default suite (SQLite), AMC_TEST_PG unset"),
                       (f"{LB}-mut-lab-1.log", "mutations of part one of AD-61 on the lab (q131_mutate.py, scratch copies only)")):
        p = WS / "logs" / name
        if not p.exists():
            continue
        lines = p.read_text(encoding="utf-8").split("\n")
        assert lines[0].startswith("tree 000000000000 uncommitted=0 |"), (name, lines[0])
        lines[0] = f"tree {CODE7} uncommitted=0 | {what}, started " + lines[0].split("started ", 1)[1]
        p.write_text("\n".join(lines), encoding="utf-8", newline="")
    out_line(f"default and mutation placeholders rewritten: tree {CODE7} uncommitted=0")
    sys.exit(0)
if "--reuse-logs" in REST:
    OLD = Path(REST[REST.index("--reuse-logs") + 1])
    for name in (f"{LB}-sqlite-1.log", f"{LB}-ruff.log", f"{LB}-lab-1.log", f"{LB}-mut-lab-1.log", f"{LB}-default-1.log",
                 f"{LB}-fpcheck-head.out", f"{LB}-automation.log", f"{LB}-model-before.txt", f"{LB}-model-after.txt",
                 f"{LB}-lock.txt", f"{LB}-tree-equal.txt", f"{LB}-fp-committed.out", "AD-61a-release.log"):
        src = OLD / "logs" / name
        if src.exists():
            (WS / "logs" / name).write_bytes(src.read_bytes())
    out_line("reused logs copied byte-identical from the earlier attempt")
    sys.exit(0)

# ---------------- the build mode ----------------
out = []
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-61", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 1. the tools, byte-identical (run_close imports its sibling run_docs_lib)
TOOLS = ["run_close.py", "run_docs_lib.py"] + sorted(p.name for p in SRC.iterdir()
                                                     if p.is_file() and re.match(r"^r131[a-z0-9_]*\.(py|sh)$", p.name))
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
out.append(f"tools copied: {len(TOOLS)} (run_close, run_docs_lib, every r131 tool of the records agent, byte-identical)")

# 2. the public inputs and the REAL texts/facts
out.append(copy_real_or(SRC / "agent-131-read.txt", WS / "tmp" / "agent-131-read.txt", "reader report"))
out.append(copy_real_or(SRC / "r131m-usage-agents.json", WS / "tmp" / "r131m-usage-agents.json", "usage JSON"))
out.append(copy_real_or(SRC / "r131-texts.json", WS / "tmp" / "r131-texts.json", "texts of the main session (both shapes in one file)"))
if not (WS / "tmp" / "r131-texts.json").exists():
    VARIANT = "noitem" if NOITEM else "item"
    shutil.copyfile(SRC / f"r131-texts-placeholder-{VARIANT}.json", WS / "tmp" / "r131-texts.json")
    out.append(f"texts: PLACEHOLDER r131-texts-placeholder-{VARIANT}.json written as r131-texts.json (no real texts yet)")
out.append(copy_real_or(SRC / "r131-review-facts.json", WS / "evidence" / "AD-61" / "review16-facts.json", "review facts"))
out.append(copy_real_or(SRC / "r131-ra32-facts.json", WS / "evidence" / "AD-61" / "ra32-4-facts.json", "ra32 facts"))
for name in ("review16-facts.json", "ra32-4-facts.json"):
    if not (WS / "evidence" / "AD-61" / name).exists():
        F = json.loads((SRC / "r131-rec-probe" / "review16-facts-probe.json").read_text(encoding="utf-8")) if name.startswith("review16") else {}
        (WS / "evidence" / "AD-61" / name).write_text(json.dumps(F, ensure_ascii=False, indent=1), encoding="utf-8")
        out.append(f"{name}: PLACEHOLDER skeleton (the real facts file was not there)")
shutil.copyfile(EVID / "AD-61" / "labels-130.txt", WS / "evidence" / "AD-61" / "labels-130.txt")
out.append("labels-130.txt copied from the real evidence (public)")
shutil.copyfile(LOGS / "AD-61a-release.log", WS / "logs" / "AD-61a-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
if (LOGS / "AD-61a-automation.log").exists():
    (WS / "logs" / f"{LB}-automation.log").write_bytes((LOGS / "AD-61a-automation.log").read_bytes())
    out.append("automation log: the REAL log of run 130 (same document, same check)")
else:
    (WS / "logs" / f"{LB}-automation.log").write_text(
        "title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\n"
        "stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\nIDENTICAL\n(rehearsal placeholder log)\n",
        encoding="utf-8", newline="")
    out.append("automation log: placeholder with `enabled: 1 | status: active`")
rel = (WS / "logs" / "AD-61a-release.log").read_text(encoding="utf-8")
RELEASE = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel).group(1)

# 3. the review-verify placeholder (the facts agent's r131_verify.py writes the real one under the lock)
(WS / "evidence" / "AD-61" / "review16-verify.log").write_text(
    "review16-facts.json: re-checked\nra32-4-facts.json: re-checked\nmismatches: 0\nexit=0\n", encoding="utf-8", newline="")

# 4. the fictitious lock of this rehearsal + backup marker + model placeholders
TODAY = datetime.now()
REL_S = sec(RELEASE)
LOCK_S = max(REL_S + 4 * 60, sec(TODAY.strftime("%H:%M:%S")) - 120)
if LOCK_S >= 24 * 3600:
    LOCK_S = REL_S + 9 * 60
LOCK_AT = f"{LOCK_S // 3600:02d}:{LOCK_S % 3600 // 60:02d}:{LOCK_S % 60:02d}"
GAP = (LOCK_S - REL_S) // 60
assert 0 < GAP <= 600, GAP
TOKEN = hashlib.sha256(b"r131 records rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
TODAY_ISO = TODAY.strftime("%Y-%m-%d")
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-61\nstarted={TODAY_ISO}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-61 started={TODAY_ISO}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="")
(WS / "logs" / f"{LB}-model-before.txt").write_text("model calls before: 0 (rehearsal placeholder; the real run measures with r116_model.py)\n", encoding="utf-8", newline="")
(WS / "logs" / f"{LB}-model-after.txt").write_text("model calls after: 0 (rehearsal placeholder; the real run measures with r116_model.py)\n", encoding="utf-8", newline="")
out.append(f"fictitious run lock: item=AD-61 started {TODAY_ISO}T{LOCK_AT} (release of run 130 at {RELEASE}: gap {GAP} minutes); token fictitious")

# 5. the item inputs: the REAL marker/list/matrix rows and the REAL tests clone when they exist, else the stand-in
if not NOITEM:
    REAL = [SRC / "r131-item-files.txt", SRC / "r131-doc-ready.txt", SRC / "r131-matrix-row.txt"]
    if all(p.exists() for p in REAL):
        for p in REAL:
            shutil.copyfile(p, WS / "tmp" / p.name)
            assert sha(p) == sha(WS / "tmp" / p.name)
        out.append("item inputs: the REAL r131-item-files.txt, r131-doc-ready.txt and r131-matrix-row.txt of the tests agent")
        out.append("item files copied by r131_item.sh from the REAL tests clone (SRC=r131-clone, a git repo: the marker's clone-commit check runs)")
    else:
        STANDIN = WS / "tmp" / "r131-item-standin"
        (STANDIN / "tests").mkdir(parents=True, exist_ok=True)
        FILES = ["tests/test_commercial.py", "tests/test_influence.py", "tests/test_support_desk.py"]
        hashes = []
        for f in FILES:
            body = (CLONE / f).read_bytes()
            marker = (b"\n\ndef test_r131_rehearsal_floor_moves():\n    \"\"\"Rehearsal stand-in: one new collected test so the floor MOVES.\"\"\"\n    assert True\n")
            (STANDIN / f).write_bytes(body + marker if f == "tests/test_support_desk.py" else body)
            hashes.append((f, sha(STANDIN / f)))
        (WS / "tmp" / "r131-item-files.txt").write_text("\n".join(FILES) + "\n", encoding="utf-8", newline="\n")
        clone_commit = git("rev-parse", "HEAD")
        (WS / "tmp" / "r131-doc-ready.txt").write_text(
            f"clone commit: {clone_commit} (short {clone_commit[:7]}), subject «rehearsal stand-in for run 131», tree clean.\n"
            + "".join(f"{h}  {f}\n" for f, h in hashes)
            + "Freeze: if anything in these three files changes, commit again and rewrite this marker. (stand-in marker of the records rehearsal)\n",
            encoding="utf-8", newline="")
        (WS / "tmp" / "r131-matrix-row.txt").write_text(
            "Stand-in rows for the records rehearsal (the tests agent's real row file was not there yet). {COMMIT} is the item commit.\n\n"
            "| 131 | `{COMMIT}` | 3 (T-03, phần một) | `tests/test_commercial.py::test_the_pointer_moves_only_to_the_next_revision_the_actor_wrote` | đạt | đạt | "
            "placeholder row of the records rehearsal (stand-in): SQL thô dời con trỏ bản tới một bản hiện có do người khác viết nhận sqlstate 42501; đối chứng: dời tới bản do chính người gọi viết thì được nhận |\n"
            "| 131 | `{COMMIT}` | 3 (T-03, phần một) | `tests/test_influence.py::test_the_item_pointer_moves_only_to_the_next_revision_the_actor_wrote` | đạt | đạt | "
            "placeholder row of the records rehearsal (stand-in): cùng dạng cho con trỏ của mục brief; đỏ trên bản sao bỏ mệnh đề tác giả |\n"
            "| 131 | `{COMMIT}` | 3 (T-03, phần một) | `tests/test_support_desk.py::test_the_database_clock_writes_the_acknowledgement_and_resolution_times_not_the_caller` | đạt | đạt | "
            "placeholder row of the records rehearsal (stand-in): trigger sự cố ghi đè giờ nhận việc/giải quyết từ đồng hồ của cơ sở dữ liệu; đối chứng: acknowledge qua API trả giờ suy từ đồng hồ |\n",
            encoding="utf-8", newline="")
        out.append("item inputs: STAND-IN (the tests agent's marker was not there yet): the three files of HEAD plus one floor-moving test, hashes in a stand-in marker of the finding-A shape")
    (WS / "logs" / f"{LB}-lab-1.log").write_text(
        f"tree 0000000 uncommitted=0 | AD-61 part one tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {LOCK_AT[:5]}:40 on {TODAY_ISO}\n"
        f"============================= test session starts =============================\n"
        f"collecting 90 items\n..................................................................\n90 passed in 40.00s\npytest exit=0\n"
        f"(rehearsal placeholder: numbers rewritten by --lab-recheck from the real SQLite run)\n", encoding="utf-8", newline="")
    (WS / "logs" / f"{LB}-mut-lab-1.log").write_text(
        f"tree 000000000000 uncommitted=0 | mutations of part one of AD-61 on the lab (q131_mutate.py, scratch copies only), started 00:00:00 on 2000-01-01\n"
        f"tree before the mutations: [] | after: []\nRESULT: 6 of 6 mutations killed; controls that stayed green: 3 of 3\n"
        f"scratch copies left under amc_test_r131%: 0\nexit=0\n"
        f"(rehearsal placeholder: the real driver runs only under the lock on the lab)\n", encoding="utf-8", newline="")
    out.append("placeholder logs of the item phases written (lab, mutations); the fp checks, ruff, the SQLite targeted tests, the default suite, the item commit, the facts step, the fill, the dry run, the write, the guard run REAL on the clone")

out.append(f"r131-rec-w ready under {WS} (clone {CLONE}, shape {'no-item' if NOITEM else 'item'})")
print("\n".join(out))
