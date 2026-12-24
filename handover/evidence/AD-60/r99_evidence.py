"""Run 99: copy evidence into $W/evidence/AD-60/ and write summary-lines-99.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r99_evidence.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
LABEL = "AD-60h"
F = json.loads((E / "closing-facts-99.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-99.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
begin = (W / "logs" / f"{LABEL}-run-begin.out").read_text(encoding="utf-8", errors="replace")
secret = re.search(r"token=(\S+)", begin).group(1)
assert len(secret) >= 12


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def read(path):
    return path.read_bytes()


W8, W32, FL, N, CA, CB = F["windows"]["w8"], F["windows"]["w32"], F["floors"], F["review"], F["counters_after"], F["counters_before"]
I8, I32 = {"AD-60": 6, "AD-57": 1}, {"AD-58": 7, "AD-60": 6, "AD-57": 5, "AD-56": 4, "AD-19": 3, "AD-09": 3, "AD-08": 2, "AD-07": 2}
dry = sorted((W / "logs").glob("AD-60h-r99-dry*.log"), key=lambda p: int(re.search(r"dry(\d+)\.log$", p.name).group(1)))
assert len(dry) == 9 and "problems 0" in dry[-1].read_text(encoding="utf-8")
drylog = b""
for path in dry:
    log = path.read_bytes()
    tail = [line for line in log.decode("utf-8", errors="replace").split("\n") if line.strip()]
    drylog += f"--- {path.name} (last line): {tail[-1][:160] if tail else ''}\n".encode("utf-8")
printed = b""
for name in ("r99-snippets.txt", "r99-snippets2.txt", "r99-peek.txt", "r99-peek2.txt", "r99-peek3.txt", "r99-peek4.txt"):
    printed += f"===== {name} =====\n".encode("utf-8") + (W / "tmp" / name).read_bytes() + b"\n"
agent = Path(r"C:\Users\PC\.zcode\cli\agents\sess_75dbaddb-edee-4e0e-99f3-390fddebf949\agent_aef6ab3d-f93f-4dd5-8856-afef408a31ff\output.txt")
copies = {
    "preview-99.txt": read(W / "tmp" / "r99_preview.txt"), "lock-99.txt": read(W / "logs" / f"{LABEL}-lock.txt"),
    "prelock-99.log": read(W / "logs" / f"{LABEL}-prelock.log"), "release-99.txt": read(W / "tmp" / "r99-release.txt"),
    "shape-records-99.log": read(W / "logs" / f"{LABEL}-shape.log"), "model-before-99.txt": read(W / "logs" / f"{LABEL}-model-before.txt"),
    "model-after-99.txt": read(W / "logs" / f"{LABEL}-model-after.txt"), "r99-write-99.log": read(W / "logs" / f"{LABEL}-r99-write.log"),
    "dry-runs-99.log": drylog, "rows-printed-99.txt": printed, "guard-args-99.txt": b"r72_guard.py <repo> <lab/RUN.lock> 99 97 2 27 0 0 62 23\n",
}
if agent.exists():
    copies["ledger-read-report-99.txt"] = agent.read_bytes()
copied = 0
for name, data in copies.items():
    if name == "prelock-99.log":
        data = re.sub(rb"keys: [A-Z_ ]+", b"keys: <names withheld>", data)
    if name == "preview-99.txt":
        assert f"ghi lúc {LABELS['AT']} ngày".encode() in data and b"problems 0" in data, name
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
TOOLS = []
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r99[a-z0-9_]*\.(py|txt)$", path.name):
        data = path.read_bytes()
        assert secret.encode() not in data, path.name
        (E / path.name).write_bytes(data)
        TOOLS.append(path.name)
        copied += 1
assert {"r99.py", "r99_spotcheck.py", "r99_hash_flow.py", "r99_evidence.py", "r99_prewrite.py", "r99_snippets.py", "r99_snippets2.py"} <= set(TOOLS), TOOLS
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
SPOT = (E / "spotcheck-99.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(" 0 failed"), SPOT
held = int(re.search(r"age=([0-9]+) minutes", (W / "logs" / f"{LABEL}-release.log").read_text(encoding="utf-8")).group(1))
scan = (E / "token-scan-99.txt").read_text(encoding="utf-8")
scanned = int(re.search(r"files scanned (\d+)", scan).group(1))
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
PREV = int(re.search(r"2\. \*\*Thời gian\.\*\* Tám lượt giữ khóa (\d+) phút \([\d,]+ giờ\): trung bình (\d+),", ARCHIVE[ARCHIVE.index("**Review quản trị sau tám lượt có tiến triển (lần thứ 11)"):]).group(1))
RUNS32 = len(F["windows"]["runs"]) - 1  # 32 journal rows of the window, one of them the failed run 71
out = [
    f"RUN {F['run']} ({LABEL}, item {F['item']} IN_PROGRESS): review 8 no. {N['review_no']} and the third 32-run review written at the head of the run (both were due at the start of run {N['failed_run']}, which failed by the clock); "
    f"took the lock {F['lock']} and released {LABELS['RELEASE']} ({held} minutes measured by the release tool); no code change, no test run (the code tree equals the floor tree `{FL['now'][0]}`: {FL['now'][1]} collected, {FL['now'][2]} passed, {FL['now'][3]} skipped), {F['calls']['calls']['after']} model calls. Records `{head}`.",
    f"review 8 no. {N['review_no']} (archive part A, {F['review_lines']} lines): runs 91 to 97 held the lock {W8['total']} minutes ({W8['hours']} h; mean {W8['mean']}, longest {W8['max']} at run 93, shortest {W8['min']} at run 92; over 60 minutes: runs {', '.join(str(n) for n in W8['over'])}) against {PREV} minutes for the eight runs of the previous window (mean 20); "
    f"items AD-60 x{I8['AD-60']}, AD-57 x{I8['AD-57']}; AD-57 closed at L3 in lab in run 91; AD-60 opened in run 92 and has the code of five parts since run 97 (5 migrations v2 to v6: 10 tables, 25 policies, 18 functions; 29 routes; 22 test functions); "
    f"default suite {FL['rec8'][1]} collected / {FL['rec8'][2]} passed / {FL['rec8'][3]} skipped (at the records commit of run 90) to {FL['now'][1]} / {FL['now'][2]} / {FL['now'][3]} (+{FL['grow8'][0]} passed, +{FL['grow8'][1]} skipped); "
    f"{F['model_runs']} most recent measured runs, 0 model calls in every one. Main remarks: the mean time of a run tripled; 29 routes without a page; the AI capability idle (XD-02 and G-10 wait for the owner); the full PostgreSQL suite not rerun since run {N['pg_run']}.",
    f"ra 32 no. {N['ra_no']} (ledger section 9, one block after the second one): {RUNS32} productive runs (66 to 97) held the lock {W32['total']} minutes ({W32['hours']} h, mean {W32['mean']}); 7 items closed at L3 in lab (AD-07, AD-08, AD-09, AD-19, AD-56, AD-58, AD-57); "
    f"items {sum(F['items']['t32'].values())} to {F['items']['total']}, DONE {F['items']['t32']['DONE']} to {F['items']['done']}; default suite {FL['rec32'][1]} collected / {FL['rec32'][2]} passed / {FL['rec32'][3]} skipped (records commit of run 65) to {FL['now'][1]} / {FL['now'][2]} / {FL['now'][3]}; lessons {F['lessons'][0]} to {F['lessons'][2]}; "
    f"roadmap order kept: finish AD-60 (page, module document, close at L3 in lab), then AD-59, then AD-61. Decisions (archive part B): the page `#/influence` built from one screen-route-role table for 29 routes, one part of the page a run; all browser journeys and the full PostgreSQL suite rerun at the closing of AD-60; a run that still has work at 60 minutes stops at a consistent state.",
    f"counters {CA} (before {CB}): both review counters reset; review 8 no. {N['next_review_no']} opens at the head of run {N['next_review_run']}, ra 32 no. {N['next_ra_no']} at the head of run {N['next_r32']} (each failed or lockless run moves them by one run).",
    f"stale rows corrected by asserted swaps, each printed verbatim by script in this run before the swap ({F['stale_rows']} rows): «Milestone» (close time of AD-36 00:11 to 00:10, checked against the run table, the M2 line and the AD-36 row; list of reviews); AGY-03 and SAA-05 rows of section 11 (AD-58 closed, AD-59 exists); "
    f"six old floor sentences in «Sàn test» pointing to the sheets AD-57 and AD-58 «ở mục 8» (now archive part E); the M3 block of section 9 (AD-55 no longer listed as remaining); the AD-05 row and the AD-05 bullet (line 5 has had tests since AD-56 closed); «Việc kế» (still promised review 12 at run 98). Three of the eight were found by the read-only agent of this run.",
    f"left unchanged, recorded in the review and the checkpoint for the owner or the next ra-32: AD-52 is `OPEN` while the whole item waits for the owner's decision; AD-29 asks for a verification «on GitHub main» while nothing is pushed until the owner asks.",
    f"records: ledger 17 rows changed and 2 lines inserted (a blank line and the ra-32 block), archive 16 lines (12 review lines, 1 blank, 2 decisions, 1 journal row), lesson {F['lessons'][2] + 1}; guard arguments 99 97 2 27 0 0 62 23; items {F['items']['total']}, DONE {F['items']['done']}.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"checks: spot check {SPOT[len('RESULT: '):]} (its own first run had 13 failed lines, all faults of the check: an ISO date against the Vietnamese date of the ledger, the order of the two decision rows, the bullet after the ra-32 block, the place of the run table, a typed count of 139 lessons as 137, a CRLF file compared after newline conversion); "
    f"guard clean; shape ok; token scan clean ({scanned} files); dry runs: {len(dry)} before the real write ({sum(1 for path in dry if 'problems 0' not in path.read_text(encoding='utf-8'))} stopped on checks of the script itself, {sum(1 for path in dry if 'problems 0' in path.read_text(encoding='utf-8'))} complete ones: after the first complete preview two sentences of the review and three passages were corrected before the write). NOT run in this run: the default suite, lab tests, journeys, mutations (no code changed).",
    f"ledger read: the whole ledger (413 non-empty wrapped lines of 490) was read by one read-only agent (report copied as ledger-read-report-99.txt); the session printed every row it changed by script (`rows-printed-99.txt`) and read `date` at every step; the agent returned when the lock was {F['agent_age']} minutes old; no scheduled activation arrived while the lock was held.",
    "slip of this run: the end-of-run model count was first written to the path of the before file (the command writes to its first argument), overwriting the first measurement, which had also read 0; the before file was rewritten with a note about the overwrite and the end-of-run measurement written to its own file (model-before-99.txt carries the note).",
]
assert not any(secret in line for line in out)
(E / "summary-lines-99.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines;", copied, "files copied;", len(TOOLS), "tools; agent report:", agent.exists())
