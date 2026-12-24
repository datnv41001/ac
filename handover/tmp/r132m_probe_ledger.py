"""Run 132 (main session): READ-ONLY probe of the real ledger at HEAD (nothing is written to the repo). Prints the spans
the closing script of run 132 will anchor on, exactly as they stand now, so that every anchor of the new tools is copied
from this output (never from memory or from a tool of run 131). Output: tmp/r132m-probe-ledger.out
Usage: r132m_probe_ledger.py"""
import json
import re
import subprocess
from pathlib import Path

W = Path(__file__).resolve().parent.parent
REPO = W / "main"
LED = "docs/AMC-AUTO-DEV-LEDGER.md"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout


head = git("rev-parse", "--short", "HEAD").strip()
raw = git("show", f"HEAD:{LED}")
text = raw.replace("\r\n", "\n")
rows = text.split("\n")
print(f"HEAD {head} | branch {git('rev-parse', '--abbrev-ref', 'HEAD').strip()} | status «{git('status', '--porcelain').strip()}» | ledger lines {len(text.rstrip(chr(10)).split(chr(10)))}")


def row(prefix):
    hits = [r for r in rows if r.startswith(prefix)]
    print(f"\n=== {prefix!r}: {len(hits)} row(s), length {len(hits[0]) if hits else None}")
    return hits[0] if hits else ""


def segments(r, keywords, width=None):
    """the «;»-separated segments of the row that hold a keyword"""
    for seg in r.split(";"):
        if any(k in seg for k in keywords):
            print("  SEG[" + str(len(seg)) + "]: " + (seg if width is None else seg[:width]))


print("\n--- section 0 counters")
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
              "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    hits = [r for r in rows if r.startswith(f"| {label} |")]
    print(f"  {label}: {hits[0] if hits else 'MISSING'}")

for name in ("| Sàn test |", "| Kiểm thử |", "| Fingerprint runtime |", "| Bộ đầy đủ có PostgreSQL |"):
    r = row(name)
    print("  ROW: " + r[:1500])

r = row("| Lịch |")
segments(r, ["liên tiếp báo hoạt động trở lại", "lần kiểm gần nhất", "review 8 gần nhất", "lượt định kỳ có khóa tính đến lượt này", "lượt không có khóa", "đi qua lần dừng"])
row("| Milestone |")
segments(rows[[i for i, x in enumerate(rows) if x.startswith("| Milestone |")][0]], ["Review quản trị sau tám lượt có tiến triển"])
r = row("| Việc kế |")
segments(r, ["r131.py", "Việc kế:", "lần rà 32 lần thứ hai ở đầu lượt 65", "Review quản trị lần thứ 16 viết ở đầu lượt"])
r = row("| Kế tiếp |")
segments(r, ["Rà 32 lần thứ nhất", "Lượt 131 ("])
r = row("**Checkpoint cho lượt kế")
print("  HEAD200: " + r[:260])
segments(r, ["Việc ưu tiên:", "Lịch: ứng dụng báo", "automation_check.py", "bộ PostgreSQL đầy đủ", "Lần review 8 kế", "Bắt đầu bằng:", "trước khi viết mã"])
print(f"  count r78.py: {r.count('r78.py')}")
r = row("| Hạng mục đang làm |")
print("  ROW: " + r[:1800])
r = row("| Lượt trước |")
i = r.index("Chỉ báo, chưa sửa")
print("  STORY: " + r[:r.index("Chỉ báo, chưa sửa")][:1200])
print("  SEG-HEAD: " + r[i:i + 400])
k = r.index("Ứng dụng báo lịch")
print("  SEG-TAIL: " + r[k - 200:k + 200])
segments(r, ["chưa nói đến lần chạy lại ở lượt"], width=300)
r = row("| AD-61 |")
print("  ROW: " + r)
r = row("| T-03 ·")
print("  TAIL: " + r[-520:])
r = row("| T-06 ·")
print("  ROW: " + r)

print("\n--- sheet AD-61 (section 8)")
start = next(i for i, x in enumerate(rows) if x.startswith("### AD-61 · "))
end = next(i for i in range(start + 1, len(rows)) if rows[i].startswith(("### ", "## ")))
print(f"  lines {start + 1}..{end} (1-based); heading: {rows[start][:120]}")
for i in range(start, end):
    m = re.match(r"^\| (\d+)\. ", rows[i])
    if m:
        n = m.group(1)
        if n in ("5", "6", "8", "10", "11", "14", "15"):
            print(f"  FIELD {n} [{len(rows[i])}]: {rows[i]}")
        else:
            print(f"  FIELD {n} [{len(rows[i])}]: {rows[i][:90]}")

print("\n--- items")
items = [x for x in rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", x)]
tb = {}
for x in items:
    last = x.rstrip().split("|")[-2].strip()
    tb[last] = tb.get(last, 0) + 1
print(f"  items {len(items)} {tb}")

print("\n--- other inputs")
tally = [x for x in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if x.strip()]
folded = (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip()
print(f"  run-tally lines {len(tally)} | folded {folded}")
lock = json.loads((REPO / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lock["fingerprints"])
print(f"  fingerprints {len(keys)} | last {keys[-1][:12]}")
rel = (W / "logs" / "AD-61b-release.log").read_text(encoding="utf-8", errors="replace")
m = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
print(f"  previous release stamp: {m.group(0) if m else 'MISSING'}")
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()
print(f"  backup HEAD.txt {backup[:7]} | lock present: {(W / 'lab' / 'RUN.lock').exists()}")
print(f"  logs of the label AD-61c: {sorted(p.name for p in (W / 'logs').glob('AD-61c-*'))}")
print(f"  files changed between 45abeb3 and HEAD outside docs/: {[n for n in git('diff', '--name-only', '45abeb3', 'HEAD').split() if not n.startswith('docs/')]}")
print(f"  diff --name-only 45abeb3..HEAD: {git('diff', '--name-only', '45abeb3', 'HEAD').split()}")
mat = (REPO / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes()
print(f"  matrix CRLF {mat.count(b'\r\n')} LF {mat.count(b'\n')} | last rows of the AD-19 section:")
ml = mat.decode("utf-8").split("\r\n")
s = [i for i, x in enumerate(ml) if x.startswith("## Dòng thêm bởi AD-19")][0]
e = next(i for i in range(s + 1, len(ml)) if ml[i].startswith("## "))
for x in [y for y in ml[s:e] if y.startswith("| ")][-3:]:
    print("    " + x[:330])
print(f"  clone commit: {subprocess.run(['git', '-C', str(W / 'tmp' / 'r132-clone'), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()}")
print(f"  clone subject: {subprocess.run(['git', '-C', str(W / 'tmp' / 'r132-clone'), 'log', '-1', '--format=%s'], capture_output=True, text=True).stdout.strip()}")
print("PROBE END")
