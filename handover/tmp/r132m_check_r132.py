"""Run 132 (main session): independent, READ-ONLY checks of the closing script r132.py against the REAL documents at
HEAD 88b5a33, the own logs, the texts file and the shared closing library. Prints; writes tmp/r132m-check-r132.txt.
 - every constant regex pattern of r132.py (ast) is searched in every ledger row, archive row and matrix line;
 - every constant string given to .count / .index / .rindex is counted in the ledger rows;
 - the lock/release log patterns against the masked copy and the release log of run 131 (content never printed);
 - the ra-32 blocks of section 9, the AD-61 sheet fields, c.brief, the mutation-log regexes on the own log, the texts.
Usage: r132m_check_r132.py <W>"""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

W = Path(sys.argv[1]); T = W / "tmp"; REPO = W / "main"
PREV = "88b5a33"
OUT = []


def p(*a):
    line = " ".join(str(x) for x in a)
    OUT.append(line)
    print(line[:600])


def git(*a):
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, check=True).stdout.decode("utf-8")


led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
arc = git("show", f"{PREV}:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
mat = git("show", f"{PREV}:docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").replace("\r\n", "\n")
L, A, M = led.split("\n"), arc.split("\n"), mat.split("\n")
p(f"ledger {len(L)} lines, archive {len(A)} lines, matrix {len(M)} lines at {PREV}")

src = (T / "r132.py").read_text(encoding="utf-8")
tree = ast.parse(src)
REG = ("search", "match", "findall", "fullmatch", "finditer")
p("\n=== A. constant regex patterns of r132.py (line: pattern | ledger rows matching [matches in first row] first row head | archive rows | matrix lines)")
for node in ast.walk(tree):
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in REG):
        continue
    if not (isinstance(node.func.value, ast.Name) and node.func.value.id == "re" and node.args):
        continue
    a0 = node.args[0]
    if not (isinstance(a0, ast.Constant) and isinstance(a0.value, str)):
        p(f"  L{node.lineno}: NOT A CONSTANT PATTERN ({type(a0).__name__})")
        continue
    pat = a0.value
    try:
        rx = re.compile(pat, re.M)
    except re.error as e:
        p(f"  L{node.lineno}: COMPILE ERROR {e}")
        continue
    ml = [(i, len(rx.findall(r)), r[:46]) for i, r in enumerate(L) if rx.search(r)]
    ma = [(i, len(rx.findall(r)), r[:46]) for i, r in enumerate(A) if rx.search(r)]
    mm = [(i, len(rx.findall(r))) for i, r in enumerate(M) if rx.search(r)]
    head = f"ledger {len(ml)} row(s)" + (f" [{ml[0][1]} match(es) in row {ml[0][0]}: {ml[0][2]!r}]" if ml else "")
    head += f" | archive {len(ma)} row(s)" + (f" [{ma[0][1]} in row {ma[0][0]}: {ma[0][2]!r}]" if ma else "")
    head += f" | matrix {len(mm)} line(s)"
    p(f"  L{node.lineno}: {head}  ::  {pat[:110]}")

p("\n=== B. constant strings given to .count / .index / .rindex (line: ledger rows containing [max in one row] :: string)")
for node in ast.walk(tree):
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("count", "index", "rindex")):
        continue
    if not (node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
        continue
    s = node.args[0].value
    rows = [(i, r.count(s), r[:40]) for i, r in enumerate(L) if s in r]
    arows = [(i, r.count(s)) for i, r in enumerate(A) if s in r]
    mx = max([n for _i, n, _h in rows] + [0])
    p(f"  L{node.lineno} {node.func.attr}: ledger {len(rows)} row(s) [max {mx}] archive {len(arows)} row(s) :: {s[:100]!r}")

p("\n=== C. the log patterns of lines 118 and 122 against the run-131 files (content never printed)")
lock = (W / "logs" / "AD-61b-lock.txt").read_text(encoding="utf-8", errors="replace")
m = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
p(f"  lock pattern on AD-61b-lock.txt: {'MATCH ' + m.group(1) + ' ' + m.group(2) + ' ' + m.group(3) if m else 'NO MATCH'}; token line present: {any(x.startswith('token') for x in lock.splitlines())}")
rel = (W / "logs" / "AD-61b-release.log").read_text(encoding="utf-8", errors="replace")
m = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
p(f"  release pattern on AD-61b-release.log: {'MATCH ' + m.group(1) if m else 'NO MATCH'}")

p("\n=== D. ra-32 blocks in the ledger (index: head), then the rows after the third one")
idx = [i for i, r in enumerate(L) if r.startswith("**Rà 32")]
for i in idx:
    p(f"  row {i}: {L[i][:120]!r}")
third = [i for i in idx if L[i].startswith("**Rà 32 (lần thứ ba")]
if third:
    i = third[0]
    for j in range(i - 2, min(i + 5, len(L))):
        p(f"    {j}{'>>' if j == i else '  '} len {len(L[j])}: {L[j][:110]!r}")
    nxt = next((j for j in range(i + 1, len(L)) if L[j].strip()), None)
    p(f"  next non-empty row after the third block: {nxt}: {L[nxt][:140]!r}" if nxt else "  none")

p("\n=== E. the AD-61 sheet at HEAD: field number, length; fields 10 and 11 in full (cut 900)")
start = next(i for i, r in enumerate(L) if r.startswith("### AD-61 · "))
end = next(i for i in range(start + 1, len(L)) if L[i].startswith(("### ", "## ")))
p(f"  sheet rows {start}..{end - 1}")
for i in range(start, end):
    mm = re.match(r"^\| (\d+)\. ", L[i])
    if mm:
        p(f"  field {mm.group(1)}: len {len(L[i])}")
        if mm.group(1) in ("10", "11"):
            p(f"     TEXT: {L[i][:900]}")
        if mm.group(1) == "11":
            p(f"     TAIL: {L[i][-500:]}")

p("\n=== F. c.brief and c.swap in tmp/run_close.py")
rc = (T / "run_close.py").read_text(encoding="utf-8").split("\n")
for name in ("def brief", "def swap", "def after", "def review", "def tail"):
    k = next((i for i, r in enumerate(rc) if r.strip().startswith(name)), None)
    if k is None:
        p(f"  {name}: NOT FOUND")
        continue
    j = k + 1
    while j < len(rc) and not (rc[j].startswith("    def ") or rc[j].startswith("def ") or rc[j].strip().startswith("@")):
        j += 1
    p(f"  --- {name} (lines {k + 1}..{j})")
    for r in rc[k:min(j, k + 45)]:
        p("    " + r[:170])
    if j - k > 45:
        p(f"    … ({j - k - 45} more lines)")

p("\n=== G. the mutation-log regexes of r132.py on the own log tmp/r132m-mutate-own1.log")
own = (T / "r132m-mutate-own1.log").read_text(encoding="utf-8", errors="replace")
mr = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", own)
p(f"  RESULT: {mr.groups() if mr else 'NO MATCH'}")
ml = re.findall(r"^mutation \d+[:(] ([^|)]*?):? [^|]*\| *(KILLED)", own, re.M)
if not ml:
    ml = [(m.group(1), "KILLED") for m in re.finditer(r"^mutation \d+[:(] (.*?):? (?:\d+\.\d+s)?\s*\|\s*(KILLED)", own, re.M)]
p(f"  MUTLINES: {len(ml)} entries: {[n.strip()[:70] for n, _v in ml]}")
p(f"  author clause {sum('author clause' in n for n, _v in ml)}, overwrite {sum('overwrite' in n for n, _v in ml)}, guard {sum('guard' in n for n, _v in ml)}")
p(f"  tree line: {bool(re.search(r'^tree before the mutations: \[\] \| after: \[\]$', own, re.M))}; exit=0 line: {bool(re.search(r'^exit=0$', own, re.M))}")
lm = re.search(r"(?:databases? left|left under amc_test_r132%?): (\d+)", own)
p(f"  LEFT: {lm.group(0) if lm else 'NO MATCH'}")
for r in own.splitlines():
    if r.startswith("mutation ") or r.startswith("control ") or r.startswith("tree before") or r.startswith("RESULT") or "left" in r.lower():
        p(f"    LOG: {r[:230]}")

p("\n=== H. first-line templates of the lab and default scripts (what r132.py asserts)")
for name in ("r132_lab.sh", "r132_default.sh", "r132_a.sh"):
    for r in (T / name).read_text(encoding="utf-8").splitlines():
        if "FIRST=" in r or "started " in r or "fpcheck" in r or "evidence" in r or "verify" in r:
            p(f"  {name}: {r.strip()[:260]}")

p("\n=== I. the reader report and the usage file")
rd = (T / "agent-132-read.txt").read_text(encoding="utf-8", errors="replace")
m = re.search(r"LINES READ: (\d+) of (\d+)", rd)
n_prev = len(led.rstrip("\n").split("\n"))
p(f"  reader LINES READ: {m.groups() if m else 'NO MATCH'}; ledger lines at {PREV} (rstripped, split): {n_prev}; stop sentence present: {'No owner request to stop, pause or not do something was found anywhere' in rd}")
us = json.loads((T / "r132m-usage-agents.json").read_text(encoding="utf-8"))
p(f"  usage roles: {sorted(us)}")
for role in sorted(us):
    mm = us[role]
    pr = mm.get("per_request")
    p(f"    {role}: per_request {'yes' if pr else 'no'}; tokens {pr['tokens'] if pr else mm.get('meta_total_tokens')}; tool_uses {mm.get('tool_uses')}; requests {pr['requests'] if pr else None}")

p("\n=== J. the texts file tmp/r132-texts.json")
tx = json.loads((T / "r132-texts.json").read_text(encoding="utf-8"))
p(f"  keys: {sorted(tx)}")
for k in sorted(tx):
    v = tx[k]
    if isinstance(v, list):
        p(f"  {k}: list of {len(v)}")
    elif isinstance(v, dict):
        p(f"  {k}: dict with keys {sorted(v)}")
        for kk, vv in v.items():
            if isinstance(vv, list):
                p(f"     {kk}: list of {len(vv)}; heads {[x[:60] for x in vv][:14]}")
            else:
                p(f"     {kk}: {len(vv)} chars; head {vv[:170]!r}")
    else:
        p(f"  {k}: {len(v)} chars; head {v[:150]!r}")

p("\n=== J2. the real rows behind the three anchors that match nothing (verbatim)")
vk = L[15]
k = vk.find("Việc kế: lượt 132")
p(f"  «Việc kế» (row 15) from «Việc kế: lượt 132»: {vk[k:k + 620]!r}")
pg = [r for r in L if r.startswith("| Bộ đầy đủ có PostgreSQL |")]
p(f"  rows starting «| Bộ đầy đủ có PostgreSQL |»: {len(pg)}; heads of rows containing «PostgreSQL»: {[r[:44] for r in L if 'PostgreSQL' in r][:12]}")
for r in pg:
    p(f"  ROW: {r[:900]!r}")
ad61 = next(r for r in L if r.startswith("| AD-61 |"))
t = ad61.rindex("mở bằng phiếu")
p(f"  AD-61 row (len {len(ad61)}) from its LAST «mở bằng phiếu»: {ad61[t - 160:]!r}")
drv = (T / "q132_mutate.py").read_text(encoding="utf-8").split("\n")
for i, r in enumerate(drv):
    if "mutation" in r and ("print" in r or "f\"" in r or "f'" in r):
        p(f"  driver L{i + 1}: {r.strip()[:220]}")
for i, r in enumerate(drv):
    if "scratch copies left" in r or "tree before the mutations" in r:
        p(f"  driver L{i + 1}: {r.strip()[:220]}")
p(f"  'phần một' in journal: {'phần một' in tx.get('journal', '')}; '132' in journal_noitem: {'132' in tx.get('journal_noitem', '')}")
for k in ("journal_noitem", "checkpoint_notes_noitem"):
    for m in re.finditer(r"[^.;]*(?:sẵn sàng|chưa commit|không commit)[^.;]*[.;]", tx.get(k, "")):
        p(f"  {k} reason fragment: {m.group(0).strip()[:300]!r}")

p("\n=== K. tally")
tl = [x for x in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if x.strip()]
folded = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
p(f"  tally lines {len(tl)}, folded {folded}, delta {len(tl) - folded}")

(T / "r132m-check-r132.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
