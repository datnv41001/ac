"""Run 98, read-only: second fact set for the reviews — sizes of the ledger and the archive at each records commit, the floor
chain of «Sàn test», the commits since the records commit of run 90, lessons and DONE counts.
Usage: r98_review_facts2.py <repo> <out>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
res = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def show(commit, path):
    return subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{path}"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n")


res.append("== SIZES at each commit that touched the ledger or the archive since 2026-12-14 00:00")
log = [l.split("\x1f") for l in git("log", "--since=2026-12-14 00:00", "--format=%x1f%h%x1f%ad%x1f%s", "--date=format:%m-%d %H:%M", "--", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n") if l.strip()]
for h, when, subject in reversed(log):
    led, arc = show(h, "docs/AMC-AUTO-DEV-LEDGER.md"), show(h, "docs/AMC-AUTO-DEV-ARCHIVE.md")
    ns = [l.split("\t") for l in git("show", "--numstat", "--format=", h, "--", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n") if l.strip()]
    res.append(f"   {h} {when} ledger {len(led)} arc {len(arc)} | numstat " + "; ".join(f"{p.split('/')[-1][:12]} +{a}/-{d}" for a, d, p in ns) + f" | {subject[:48]}")
res.append("== FLOOR CHAIN (newest first) from «Sàn test»")
led = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
san = next(l for l in led.split("\n") if l.startswith("| Sàn test |"))
for m in list(re.finditer(r"lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây (?:sạch )?`([0-9a-f]{7})` \(([^:]{0,80}): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", san))[:12]:
    res.append(f"   {m.group(1)} {m.group(2)} {m.group(3)} {m.group(5)}/{m.group(6)}/{m.group(7)} | {m.group(4)[:60]}")
res.append("== COMMITS after the records commit of run 90 (oldest first)")
first = next(h for h, when, s in reversed(log) if s.startswith("Record run 90"))
commits = [l.split("\x1f") for l in git("log", "--reverse", "--format=%x1f%h%x1f%ad%x1f%s", f"{first}..HEAD", "--date=format:%m-%d %H:%M").split("\n") if l.strip()]
kinds = {}
for h, when, subject in commits:
    files = git("show", "--name-only", "--format=", h).split()
    ns = [l.split("\t") for l in git("show", "--numstat", "--format=", h).split("\n") if l.strip()]
    added = sum(int(a) for a, d, p in ns if a.isdigit())
    kind = "records" if all(p.startswith("docs/AMC-AUTO-DEV") for p in files) else "code" if any(p.startswith(("app/", "migrations/")) for p in files) else "tests only" if all(p.startswith("tests/") for p in files) else "docs/other"
    areas = sorted({"tests" if p.startswith("tests/") else "app" if p.startswith("app/") and not p.startswith("app/static") else "static" if p.startswith("app/static") else "migrations" if p.startswith("migrations/") else "docs" for p in files})
    kinds[kind] = kinds.get(kind, 0) + 1
    res.append(f"   {h} {when} {kind:<10} files {len(files):>2} +{added:>4} [{','.join(areas)}] | {subject[:62]}")
res.append(f"   kinds: {kinds} | total {len(commits)}")
arc_now = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
les_now = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
les_then = show(first, "docs/AMC-AUTO-DEV-LESSONS.md")
led_then = show(first, "docs/AMC-AUTO-DEV-LEDGER.md")
ITEM = re.compile(r"^\| (?:AD|XD)-\d+[a-z]? \| ")


def tally(text):
    c = {}
    for line in text.split("\n"):
        if ITEM.match(line):
            s = line.rstrip().split("|")[-2].strip()
            c[s] = c.get(s, 0) + 1
    return c


res.append(f"== at the records commit of run 90 ({first}): ledger {len(led_then)} chars, archive {len(show(first, 'docs/AMC-AUTO-DEV-ARCHIVE.md'))}, lessons {len(les_then)} chars / {sum(1 for l in les_then.split(chr(10)) if re.match(r'^[0-9]+[.] ', l))} numbered; items {tally(led_then)}")
res.append(f"== now: ledger {len(led)} chars, archive {len(arc_now)}, lessons {len(les_now)} chars / {sum(1 for l in les_now.split(chr(10)) if re.match(r'^[0-9]+[.] ', l))} numbered; items {tally(led)}")
h60 = led.index("### AD-60 · ")
e60 = led.index("\n## 9. ", h60)
fields = re.findall(r"(?m)^\| (\d+)\. [^|]*\|(.*)$", led[h60:e60])
res.append("== AD-60 sheet now: " + ", ".join(f"field {n}: {len(b)}" for n, b in fields))
res.append(f"   sheet total {e60 - h60} chars")
res.append("== ARCHIVE sections now (chars)")
secs = [(n, l) for n, l in enumerate(arc_now.split("\n")) if l.startswith("## ")]
for i, (n, l) in enumerate(secs):
    end = secs[i + 1][0] if i + 1 < len(secs) else len(arc_now.split("\n"))
    res.append(f"   {l[:40]}: {sum(len(x) for x in arc_now.split(chr(10))[n:end])}")
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines")
