# GENERATED FILE — do not edit: tmp/r129m_gen_own.py regenerates it from the records agent's setup tool (name substitution only).
"""Run 129 (records agent): build the rehearsal material — the temporary workspace `$W/tmp/r129m-own-w` and a document
clone `$W/tmp/r129m-own-w/docclone-placeholder` at 253e07b whose three documents carry PLACEHOLDER edits (the eight OLD anchors of
tmp/agent-129-brief-docs.txt replaced by short REHEARSAL placeholder sentences), and write PLACEHOLDER logs of the exact
shapes (marked REHEARSAL in their text) plus the REAL green logs and inputs. Nothing outside the workspace, the document
clone and the given records clone is touched; the real repo, evidence and logs are only READ. The red logs (the two arms,
the two probe logs A/B) are never copied: the arm placeholders pair with the real collect lists (F at the three known
failures, s at the six known skips — all found by command), and the probe placeholders hold only the verdict lines; the
three instrumented probe JSON files and the summary ARE copied (green audit numbers). A stub document check is written
into the workspace (DOCCHECK override) that prints the exact shape of a passing check.
Usage: r129_rehearse_setup.py <W> <clone>"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
SRC, LOGS, EVID = W / "tmp", W / "logs", W / "evidence" / "AD-59"
WS = W / "tmp" / "r129m-own-w"
DCLONE = W / "tmp" / "r129m-own-w" / "docclone-placeholder"
PREV, LB = "253e07b", "AD-59o"
SECRET_RX = re.compile(r"(?i)password|bearer |authorization|postgres(ql)?://\S+:\S+@|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|token[=:\s\"']+[0-9a-f]{16,}")


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def secrets(path):
    data = Path(path).read_bytes().decode("utf-8", errors="replace")
    assert not SECRET_RX.search(data), f"secret-like text in {path}"
    return data


out = []
for base in (WS, DCLONE):
    if base.exists():
        shutil.rmtree(base)
for sub in ("logs", "backup", "evidence/AD-59", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)
# 1. the tools and inputs of the records agent, byte-identical (run_close imports its sibling run_docs_lib)
TOOLS = ["run_close.py", "run_docs_lib.py", "r129.py", "r129_field10.py", "r129_messages.py", "r129_title.py", "r129_previewdiff.py",
         "r129_item_message.py", "r129_spotcheck.py", "r129_evidence.py", "r129_a.sh", "r129_doc.sh", "r129_c.sh", "r129-texts.json",
         "r76.py", "r114.py", "r126.py", "r128.py", "r72_guard.py", "r117_dupecheck.py", "doc_shape_check.py"]
for name in TOOLS:
    assert (SRC / name).exists(), f"tool missing: {name}"
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")
INPUTS = ["r128-full-collected.txt", "r128-journey-collected.txt", "r129m-usage-agents.json", "r129-ledger-wrapped.txt",
          "agent-129-read.txt", "agent-129-facts.txt",
          "r129m-probe-seq-1.json", "r129m-probe-seq-2.json", "r129m-probe-seq-3.json", "r129m-probe-summary.txt"]
for name in INPUTS:
    assert (SRC / name).exists(), f"input missing: {name}"
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    out.append(f"input copy {name}: sha256[:16] {sha(SRC / name)}")
for name in tuple(f"closing-facts-{r}.json" for r in range(116, 129)) + ("labels-128.txt",):
    assert (EVID / name).exists(), name
    shutil.copyfile(EVID / name, WS / "evidence" / "AD-59" / name)
    out.append(f"evidence copy {name}")
# the two documents-agent inputs, as WORKSPACE stand-ins only (never created under the shared tmp/):
# the item file list is fixed by the documents brief; the patch-write placeholder says what the rehearsal documents are.
(WS / "tmp" / "r129-item-files.txt").write_text("docs/BILLING-OPERATIONS.md\ndocs/IMPLEMENTATION_STATUS.md\ndocs/PR9-TRACEABILITY.md\n", encoding="utf-8", newline="\n")
(WS / "tmp" / "r129-patch-write.out").write_text(
    "REHEARSAL placeholder: the real output comes from tmp/r129_patch_docs.py --write in the document clone (another agent's tool).\n"
    "RESULT: 8 edits written\n", encoding="utf-8", newline="\n")
out.append("workspace stand-ins written: r129-item-files.txt (the three paths), r129-patch-write.out (RESULT: 8 edits written)")
# 2. the REAL green logs (scanned for secrets before copying) and the public logs the closing reads
GREEN = ["AD-59d-ruff.log", "AD-59g-ruff.log", "AD-59k-ruff.log", "AD-59k-default-1.log"]
for name in GREEN:
    text = secrets(LOGS / name)
    shutil.copyfile(LOGS / name, WS / "logs" / name)
    out.append(f"green log copy {name} ({len(text.splitlines())} lines, secret scan clean)")
for name in ("AD-59n-release.log", "run-tally.log", "run-tally.folded", "AD-59n-automation.log"):
    assert (LOGS / name).exists(), name
    shutil.copyfile(LOGS / name, WS / "logs" / name)
# the automation log of THIS run: in rehearsal part A skips the automation check, so the real green log of run 128
# stands in under this run's label (the closing only reads enabled/status/IDENTICAL from it)
shutil.copyfile(LOGS / "AD-59n-automation.log", WS / "logs" / f"{LB}-automation.log")
out.append("automation log of this run: COPIED from the REAL logs/AD-59n-automation.log of run 128 as the rehearsal stand-in")
rel = (WS / "logs" / "AD-59n-release.log").read_text(encoding="utf-8")
RELEASE = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel).group(1)
assert RELEASE == "06:02:01", RELEASE
# 3. PLACEHOLDER arm logs marked REHEARSAL: the progress line pairs with the real collect lists (F/s found by command)
F128 = json.loads((EVID / "closing-facts-128.json").read_text(encoding="utf-8"))
PGIDS = [l.strip().replace("\\", "/") for l in (SRC / "r128-full-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n") if "::" in l and l.strip().startswith("tests/")]
JIDS = [l.strip().replace("\\", "/") for l in (SRC / "r128-journey-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n") if "::" in l and l.strip().startswith("tests/")]
KNOWN_F, SKIPS = sorted(F128["pg"]["known_failed"]), sorted(F128["pg"]["skipped_ids"])
JF, JS = sorted(F128["journeys"]["failed_ids"]), sorted(F128["journeys"]["skipped_ids"])
assert len(PGIDS) == 1319 and len(JIDS) == 60 and len(KNOWN_F) == 3 and len(SKIPS) == 6 and len(JF) == 2 and len(JS) == 4
prog = "".join("F" if t in KNOWN_F else ("s" if t in SKIPS else ".") for t in PGIDS)
assert prog.count("F") == 3 and prog.count("s") == 6 and len(prog) == 1319
pg_lines = ["tree 253e07b uncommitted=0 | full PostgreSQL suite (REHEARSAL placeholder: the red real log is never copied; F/s at the ids of closing-facts-128.json)", ""]
for i in range(0, len(prog), 100):
    pg_lines.append(prog[i:i + 100])
pg_lines += [f"FAILED {t}" for t in KNOWN_F] + [f"SKIPPED {t} - Skipped: rehearsal placeholder (lab only)" for t in SKIPS]
pg_lines += ["3 failed, 1310 passed, 6 skipped, 43 subtests passed in 1.00s (0:00:01)", "pytest exit=1"]
(WS / "logs" / "AD-59n-pg-full-1.log").write_text("\n".join(pg_lines) + "\n", encoding="utf-8", newline="\n")
out.append(f"placeholder PG arm log: progress {len(prog)} chars (F 3, s 6) pairing with r128-full-collected.txt")
jprog = "".join("F" if t in JF else ("s" if t in JS else ".") for t in JIDS)
assert jprog.count("F") == 2 and jprog.count("s") == 4 and len(jprog) == 60
jl_lines = ["tree 253e07b uncommitted=0 | browser journeys, lab branch (REHEARSAL placeholder: the red real log is never copied)", "files:37"]
for i in range(0, len(jprog), 60):
    jl_lines.append(jprog[i:i + 60])
jl_lines += [f"FAILED {t}" for t in JF] + [f"SKIPPED {t} - Skipped: rehearsal placeholder (needs a running server)" for t in JS]
jl_lines += ["2 failed, 54 passed, 4 skipped in 1.00s (0:00:01)", "pytest exit=1", "journeys end 00:00:01"]
(WS / "logs" / "AD-59n-journeys-lab-1.log").write_text("\n".join(jl_lines) + "\n", encoding="utf-8", newline="\n")
out.append(f"placeholder journeys arm log: progress {len(jprog)} chars (F 2, s 4) pairing with r128-journey-collected.txt")
# the placeholder probe logs hold only the two verdict lines; the real red probe logs are NOT copied
for name in ("r129m-probe-A.log", "r129m-probe-B.log"):
    src = (SRC / name).read_text(encoding="utf-8", errors="replace")
    verdict = [l for l in src.split("\n") if l.startswith("FAILED ") or re.match(r"^\d+ failed in ", l) or l.startswith("pytest exit=")]
    assert len(verdict) >= 3 and any("test_guide_in_live_studio" in l for l in verdict), (name, verdict)
    (WS / "tmp" / name).write_text("\n".join(["REHEARSAL placeholder: only the verdict lines of the red probe log (the log itself is not copied)"] + verdict) + "\n", encoding="utf-8", newline="\n")
    out.append(f"placeholder probe {name}: {len(verdict)} verdict lines")
# the three mutation placeholders hold only the RESULT lines of the real (green) mutation logs
for name in ("AD-59d-mutate.log", "AD-59g-mut-lab-1.log", "AD-59k-mut-lab-1.log"):
    m = re.search(r"^RESULT: .*$", (LOGS / name).read_text(encoding="utf-8", errors="replace"), re.M)
    assert m, name
    (WS / "logs" / name).write_text(f"REHEARSAL placeholder (only the RESULT line of the real green log)\n{m.group(0)}\n", encoding="utf-8", newline="\n")
    out.append(f"placeholder mutation log {name}: {m.group(0)[:60]}…")
# 4. the fictitious masked lock, model measures, and the workspace backup pointer at PREV
NOW = datetime.now()
LOCK_S = max(int((NOW - timedelta(minutes=10)).timestamp()), 0)
LOCK_DT = datetime.fromtimestamp(LOCK_S)
LOCKDAY, LOCK_AT = LOCK_DT.strftime("%Y-%m-%d"), LOCK_DT.strftime("%H:%M:%S")
TOKEN = hashlib.sha256(b"r129 records rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
y, m_, d = map(int, LOCKDAY.split("-"))
gap = int((LOCK_DT - datetime(y, m_, d, *map(int, RELEASE.split(":")))).total_seconds() // 60)
if not 0 <= gap <= 600:
    gap = int((LOCK_DT - (datetime(y, m_, d, *map(int, RELEASE.split(":"))) - timedelta(days=1))).total_seconds() // 60)
assert 0 < gap <= 600, gap
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-59\nstarted={LOCKDAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={LOCKDAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-before.txt").write_text("model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-after.txt").write_text("model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
out.append(f"fictitious run-begin token never written (no *run-begin* file is created or read); lock {LOCKDAY}T{LOCK_AT} (release of run 128 at {RELEASE}: gap {gap} minutes)")
# 5. the DOCCHECK stub of the workspace: the exact shape of a passing check
STUB = '''"""REHEARSAL stub of the document check of run 129 (the real tmp/r129_doccheck.py is another agent's tool).
Writes the exact shape of a passing check for the records tools; exits 0.
Usage: doccheck_stub.py <repo> <W posix> <out file>"""
import subprocess, sys
from pathlib import Path
repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
dirty = len([l for l in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, encoding="utf-8", check=True).stdout.splitlines() if l.strip()])
lines = [f"tree {head} uncommitted={dirty} | document check of AD-59 (REHEARSAL stub: the real check is tmp/r129_doccheck.py by the documents agent)",
         "REHEARSAL: every name of the three documents is asserted to be found by the real check; the stub writes the passing shape only.",
         "RESULT: names 311 of 311 names found; statement checks 32 ok, 0 failed"]
out.write_text("\\n".join(lines) + "\\n", encoding="utf-8", newline="\\n")
print(lines[-1])
'''
(WS / "tmp" / "doccheck_stub.py").write_text(STUB, encoding="utf-8", newline="\n")
out.append("doccheck stub written to the workspace (DOCCHECK override for the rehearsal)")
# 6. the document clone with the PLACEHOLDER edits (the eight OLD anchors of the documents brief, replaced by short sentences)
subprocess.run(["git", "clone", "-q", "--shared", str(W / "main"), str(DCLONE)], check=True)
subprocess.run(["git", "-C", str(DCLONE), "reset", "-q", "--hard", PREV], check=True)
brief = (SRC / "agent-129-brief-docs.txt").read_text(encoding="utf-8")
olds = re.findall(r"^OLD: (.*)$", brief, re.M)
assert len(olds) == 8, len(olds)
PLACE = "Phần sandbox của AD-59: mức đã đóng L3 trong lab theo bản vá thật của lượt 129 (câu giữ chỗ của bản tập dượt, nội dung thật do công cụ tài liệu viết)."
files = {}
for name in ("docs/BILLING-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"):
    raw = (DCLONE / name).read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    hits = 0
    for old in olds:
        if old in text:
            assert text.count(old) == 1, name
            text = text.replace(old, PLACE)
            hits += 1
    files[name] = (hits, eol)
    (DCLONE / name).write_bytes(text.replace("\n", eol).encode("utf-8"))
    out.append(f"document clone {name}: {hits} anchor(s) replaced by the placeholder sentence")
assert sum(h for h, _ in files.values()) == 8, files
assert subprocess.run(["git", "-C", str(DCLONE), "status", "--porcelain"], capture_output=True, encoding="utf-8").stdout.count(" M docs/") == 3
out.append(f"document clone ready: three documents modified, placeholders applied ({sum(h for h, _ in files.values())} anchors); no commit")
print("\n".join(out))
print(f"r129m-own-w ready under {WS}; document clone (SRC for part DOC) under {DCLONE}")
