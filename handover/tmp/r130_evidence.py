"""Run 130: collect the evidence of the opening run into $W/evidence/AD-61/: labels-130.txt (from the masked lock copy and
the release log — never from a *run-begin* file), the hashes of every tool of run 130 and of every file of the evidence
folder, and copies of the automation log and the dupe check when they hold no secret-like text. The facts file
closing-facts-130.json and guard-130.log are already in the folder (written by r130.py and r130_c.sh). The token of the
lock is never read or printed; the masked lock copy holds «token=<masked N chars>» only.
Usage: r130_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-61"
RUN = 130
LB = "AD-61a"
SECRET_RX = re.compile(r"(?i)password|bearer |authorization|postgres(ql)?://\S+:\S+@|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|token[=:\s\"']+[0-9a-f]{16,}")
F = json.loads((E / "closing-facts-130.json").read_text(encoding="utf-8"))
assert F["run"] == RUN and F["item"] == "AD-61", (F["run"], F["item"])
assert F["calls"]["used"] == 0 and F["fingerprint"]["no_append"] is True and F["fingerprint"]["count"] == 223, (F["calls"], F["fingerprint"])
assert F["counters_after"] == [130, 128, 2, 45, 7, 31] and F["items"]["total"] == 62 and F["items"]["done"] == 26, (F["counters_after"], F["items"])


def text(path):
    return Path(path).read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    data = text(source)
    assert not SECRET_RX.search(data), f"secret-like text in {source}"
    if (E / name).exists():
        assert (E / name).read_bytes() == Path(source).read_bytes(), f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_bytes(Path(source).read_bytes())
    return name


def fresh(name, content):
    assert not SECRET_RX.search(content)
    if (E / name).exists():
        assert text(E / name) == content, f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_text(content, encoding="utf-8", newline="\n")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


REC = git("rev-parse", "--short", "HEAD")
PARENT = git("rev-parse", "--short", "HEAD~1")
assert git("log", "-1", "--format=%s").startswith("AD-61 run 130 records"), git("log", "-1", "--format=%s")
assert PARENT == F["head"] == "7dbd3be", (PARENT, F["head"])
lock = text(W / "logs" / f"{LB}-lock.txt")
lk = re.search(r"^started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)$", lock, re.M)
assert lk and f"item=AD-61" in lock, lock[:120]
rel = ""
relp = W / "logs" / f"{LB}-release.log"
if relp.exists():
    mm = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", text(relp))
    rel = mm.group(1) if mm else ""
HOLD = (int(rel[0:2]) * 3600 + int(rel[3:5]) * 60 + int(rel[6:8])) - (int(lk.group(2)[0:2]) * 3600 + int(lk.group(2)[3:5]) * 60 + int(lk.group(2)[6:8])) if rel else None
WRITTEN = F["at"]
FILES = len([l for l in git("show", "--name-only", "--format=", "HEAD").split("\n") if l.strip()])
assert FILES == 2, FILES
labels = [f"RUN={RUN}", f"LABEL={LB}", f"ITEM=AD-61", f"HEAD={REC}", f"PARENT={PARENT}", f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}",
          f"WRITTEN={WRITTEN}", f"FILES={FILES} record documents", f"COLLECTED_AT={__import__('time').strftime('%Y-%m-%d %H:%M:%S')}"]
if rel:
    labels += [f"RELEASE={rel}", f"HOLD_SECONDS={HOLD}"]
else:
    labels.append("RELEASE=(not yet: this rehearsal did not release)")
fresh("labels-130.txt", "\n".join(labels) + "\n")
COPIES = {"automation-130.log": W / "logs" / f"{LB}-automation.log", "dupecheck-130.log": W / "logs" / f"{LB}-dupecheck.log"}
copied = ["labels-130.txt"]
for name, source in COPIES.items():
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
dries = sorted((W / "logs").glob(f"{LB}-dry-*.out"))
if dries:
    fresh("dry-runs-130.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in dries))
    copied.append("dry-runs-130.log")
for name, source in (("preview-130.txt", W / "tmp" / "r130_preview.txt"), ("commit-message-records-130.txt", W / "tmp" / "r130-commit-msg-records.txt"),
                     ("release-title-130.txt", W / "tmp" / "r130-release-title.txt"), ("release-text-130.txt", W / "tmp" / "r130-release-text.txt"),
                     ("write-130.log", W / "logs" / f"{LB}-write.out"), ("doc-shape-130.txt", W / "logs" / f"{LB}-docshape.out")):
    if Path(source).exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({Path(source).name} absent)")
usage = {}
meta = W / "tmp" / "r130m-usage-agents.json"
if meta.exists():
    raw = json.loads(meta.read_text(encoding="utf-8"))
    for k in ("reader", "facts"):  # a role whose per-request file was rotated away has no per_request block (main session finding F14)
        if k in raw and isinstance(raw[k].get("per_request"), dict):
            usage[k] = {"tokens": raw[k]["per_request"].get("tokens"), "requests": raw[k]["per_request"].get("requests"), "tool_uses": raw[k].get("tool_uses")}
        elif k in raw:
            usage[k] = {"tokens": raw[k].get("meta_total_tokens"), "requests": None, "tool_uses": raw[k].get("tool_uses")}
if usage:
    fresh("agent-130-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-130-metadata.json")
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r130[_a-z0-9]*\.(py|sh|json)$", p.name) and not p.name.startswith("r130m"))
assert {"r130.py", "r130_sheet.py", "r130_messages.py", "r130_spotcheck.py", "r130_evidence.py", "r130_a.sh", "r130_c.sh"} <= set(tools), sorted(set(["r130.py", "r130_sheet.py", "r130_messages.py", "r130_spotcheck.py", "r130_evidence.py", "r130_a.sh", "r130_c.sh"]) - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
listed = sorted(p for p in E.iterdir() if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in listed))
print(f"evidence of run {RUN}: {len([x for x in copied if not x.startswith('skip')])} files incl. labels-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {len(listed) + 1}; dry logs: {len(dries)}")
print("skipped:", [x for x in copied if x.startswith('skip')])
