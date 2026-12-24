"""Run 127: build the temporary workspace `$W/tmp/r127-agent-w` for the records rehearsal (a fresh copy every time; nothing
outside it and the given clone is touched). It copies the tools the closing script imports and every r127 tool of the records
agent (byte-identical, hashes printed; the main session's r127_copy.sh / r127m_doccheck.py / r127_item_message.py are run from
the REAL $W/tmp by the rehearsal commands and are only hashed as inputs), the public logs the closing reads (the release log
and the automation log of run 126, the run tally with its folded marker), the reader report and the usage record of run 127's
agents, the sheet texts and the page texts, the red journey log of the page agent, and writes FICTITIOUS logs for this run:
a masked lock copy with a fictitious start ten minutes before the rehearsal (after the release of run 126 at 01:04:49), a
run-begin with a fictitious token, the model measures (`before: 0`, `after: 0`), the runtime check placeholders copied from
the real logs/AD-59l-fpcheck-head.out and AD-59l-fpcheck-committed.out of run 126 (same fingerprint 8102935b98cf; both
placeholders are overwritten by the REAL checks of the rehearsal clone in part A and in the item-commit step), a PLACEHOLDER
green journey log (first/last lines of the real shape, «5 passed in 0.01s», marked REHEARSAL; its first line is re-stamped
with the rehearsal item commit by r127rec_rehrun.sh after the item commit exists), twelve placeholder note-*.png files and a
placeholder browser-observations-refund-note.json INSIDE the workspace evidence, and the finished default-suite log of the
main session's rehearsal (tmp/r127m-w0/logs/AD-59m-reh-default-1.log) with its .done marker (its tree line is re-stamped by
r127rec_rehrun.sh too). The doccheck logs, the dry logs and the write log come from the REAL rehearsal steps. NO browser run,
no suite run, no migrate, no Docker, no model call. Usage: r127_rehearse_setup.py <W> <clone>"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r127-agent-w"
PREV = "38ab5ce"
LB = "AD-59m"
RELEASE_RUN126 = "01:04:49"  # asserted below against the copied release log (never trusted blind)


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


out = []
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59/screens-127", "tmp/r127-page", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 1. the tools, byte-identical (run_close imports its sibling run_docs_lib)
TOOLS = ["run_close.py", "run_docs_lib.py", "r127.py", "r127_messages.py", "r127_spotcheck.py", "r127_evidence.py",
         "r127_title.py", "r127_previewdiff.py", "r127_a.sh", "r127_c.sh", "r127_sheet.sh", "r127_sheet.py"]
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")

# 2. the inputs the tools of this run read from <W>/tmp
for name in ("r127-item-files.txt", "r127-journey-red.log", "agent-127-read.txt", "r127m-usage-agents.json"):
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"input copy {name}: sha256[:16] {sha(SRC / name)}")
# r127-texts.json: copied BYTE-IDENTICALLY. The real file was repaired by the main session after the records agent's report
# (tmp/r127m_field11_fix.py): the note of field 11 dropped the clause «; không đổi tệp Python nên không chạy lại nhóm phép thử
# phần ba» (63 characters) — it filled to 245/246 characters and, with the sheet amendment of field 11 (+271), breached the
# review-12 cap of 500 for the whole run (the limit itself stays in the ledger through luottruoc_limits). The rehearsal asserts
# the repaired input: the clause is absent and the filled note is at most 220 characters.
import json as _json
_txts = _json.loads((SRC / "r127-texts.json").read_text(encoding="utf-8"))
_drop = "; không đổi tệp Python nên không chạy lại nhóm phép thử phần ba"
assert _drop not in _txts["field11_note"], "the real tmp/r127-texts.json still carries the long note of field 11 (run tmp/r127m_field11_fix.py first)"
assert "không đổi tệp Python nên nhóm phép thử phần ba không chạy lại ở lượt này" in _txts["luottruoc_limits"], "the limit left the «Lượt trước» row"
_filled = _txts["field11_note"].replace("{RUN}", "127").replace("{JGREEN}", "5 đạt, 75,17 s").replace(
    "{FLOORTXT}", "1319 thu thập (798 đạt, 521 bỏ qua, 43 subtest)").replace("{CODE}", "0000000")
assert len(_filled) <= 220, len(_filled)
shutil.copyfile(SRC / "r127-texts.json", WS / "tmp" / "r127-texts.json")
assert sha(SRC / "r127-texts.json") == sha(WS / "tmp" / "r127-texts.json")
out.append(f"input copy r127-texts.json: sha256[:16] {sha(WS / 'tmp' / 'r127-texts.json')} (the REPAIRED file, byte-identical; "
           f"the note of field 11 fills to {len(_filled)} characters)")
shutil.copyfile(SRC / "r127-page" / "texts.json", WS / "tmp" / "r127-page" / "texts.json")
out.append(f"input copy r127-page/texts.json: sha256[:16] {sha(SRC / 'r127-page' / 'texts.json')}")

# 3. the public logs the closing reads
shutil.copyfile(LOGS / "AD-59l-release.log", WS / "logs" / "AD-59l-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
rel = (WS / "logs" / "AD-59l-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)
assert RELEASE == RELEASE_RUN126, RELEASE

# 4. the automation log COPIED from the real log of run 126; the runtime check placeholders (overwritten by the real checks)
assert (LOGS / "AD-59l-automation.log").exists(), "the real automation log of run 126 is missing"
shutil.copyfile(LOGS / "AD-59l-automation.log", WS / "logs" / f"{LB}-automation.log")
out.append("automation log: COPIED from the REAL logs/AD-59l-automation.log of run 126")
assert (LOGS / "AD-59l-fpcheck-head.out").exists() and (LOGS / "AD-59l-fpcheck-committed.out").exists(), "the real runtime check logs of run 126 are missing"
shutil.copyfile(LOGS / "AD-59l-fpcheck-head.out", WS / "logs" / f"{LB}-fpcheck-head.out")
shutil.copyfile(LOGS / "AD-59l-fpcheck-committed.out", WS / "logs" / f"{LB}-fpcheck-committed.out")
for name in (f"{LB}-fpcheck-head.out", f"{LB}-fpcheck-committed.out"):
    text = (WS / "logs" / name).read_text(encoding="utf-8", errors="replace")
    assert "RESULT: APPROVED" in text and "8102935b98cf" in text, name
out.append("runtime check placeholders copied from run 126 (same fingerprint; part A and the item-commit step overwrite them with the REAL checks of the clone)")

# 5. the fictitious logs of this run: the lock ten minutes ago on TODAY, after the release of run 126
NOW = datetime.now()
LOCK_S = max(int((NOW - timedelta(minutes=10)).timestamp()), 0)
LOCK_DT = datetime.fromtimestamp(LOCK_S)
LOCKDAY, LOCK_AT = LOCK_DT.strftime("%Y-%m-%d"), LOCK_DT.strftime("%H:%M:%S")
y, m_, d = map(int, LOCKDAY.split("-"))
gap = int((LOCK_DT - datetime(y, m_, d, *map(int, RELEASE.split(":")))).total_seconds() // 60)
if not 0 <= gap <= 600:  # past midnight: the release of run 126 was the day before
    gap = int((LOCK_DT - (datetime(y, m_, d, *map(int, RELEASE.split(":"))) - timedelta(days=1))).total_seconds() // 60)
assert 0 < gap <= 600, gap
TOKEN = hashlib.sha256(b"r127 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-59\nstarted={LOCKDAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={LOCKDAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={LOCKDAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / f"{LB}-model-before.txt").write_text("model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-after.txt").write_text("model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
for name in (f"{LB}-doccheck-working.out", f"{LB}-doccheck-committed.out", f"{LB}-sheet-write.out", f"{LB}-fp-check.out", f"{LB}-fp-check-committed.out"):
    assert not (WS / "logs" / name).exists(), name
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")
out.append(f"lock of this run: item=AD-59 started {LOCKDAY}T{LOCK_AT} (release of run 126 at {RELEASE}: gap {gap} minutes)")
out.append("model logs: placeholders `before: 0` / `after: 0`; no lab/sqlite/migrate placeholder: this run runs no lab suite and no migrate")

# 6. the placeholder GREEN journey log (marked REHEARSAL; the first line is re-stamped with the rehearsal item commit later)
(WS / "logs" / f"{LB}-journey-1.log").write_text(
    "tree REHEARSAL-ITEM-COMMIT-PLACEHOLDER uncommitted=0 | browser journey tests/browser_billing.py (five journeys), AMC_TEST_PG unset, "
    f"started {LOCK_DT.strftime('%H:%M:%S')} on {LOCKDAY} (REHEARSAL placeholder: no browser run in the records rehearsal)\n"
    "5 passed in 0.01s\npytest exit=0\n", encoding="utf-8", newline="\n")
out.append("journey-1 placeholder log written (REHEARSAL, «5 passed in 0.01s»); r127rec_rehrun.sh re-stamps its tree line after the item commit")

# 7. the placeholder screenshots and the observation file of the fifth journey (INSIDE the workspace evidence)
for n in range(1, 13):
    (WS / "evidence" / "AD-59" / "screens-127" / f"note-{n:02d}.png").write_bytes(b"")
(WS / "evidence" / "AD-59" / "screens-127" / "browser-observations-refund-note.json").write_text(
    json.dumps({"browser": "rehearsal placeholder", "steps": {}, "readings": []}, indent=1) + "\n", encoding="utf-8", newline="\n")
out.append("screens-127 placeholders: 12 note-*.png (empty) + browser-observations-refund-note.json (placeholder)")

# 8. the finished default-suite log of the main session's rehearsal, with its .done marker (tree line re-stamped later)
REH_DEF = SRC / "r127m-w0" / "logs" / "AD-59m-reh-default-1.log"
assert REH_DEF.exists(), "the main session's rehearsal default log is missing"
shutil.copyfile(REH_DEF, WS / "logs" / f"{LB}-default-1.log")
assert "pytest exit=" in (WS / "logs" / f"{LB}-default-1.log").read_text(encoding="utf-8"), "the default log carries no exit line"
(WS / "logs" / f"{LB}-default-1.done").write_text(f"{LOCK_DT.strftime('%H:%M:%S')} done (rehearsal marker)\n", encoding="utf-8", newline="\n")
out.append("default-suite log: COPIED from the main session's rehearsal log tmp/r127m-w0/logs/AD-59m-reh-default-1.log (finished; .done written)")
print("\n".join(out))
print(f"r127-agent-w ready under {WS} (item files: CURRENT from tmp/r127-clone via the main session's r127_copy.sh)")
