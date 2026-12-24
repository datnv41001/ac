"""Run 131 (main session, post-release): read-only probe before repairing tmp/r131_evidence.py, tmp/r131m_post.py and
tmp/r131m_usage_evidence.py — what the tools assume vs what the real workspace holds. Prints NO id, NO token, NO lock content:
only key names, regex groups, sizes, statuses and event names.
Usage: r131m_probe_e.py <W>"""
import json
import re
import subprocess
from pathlib import Path

W = Path(sys.argv[1]) if False else Path(__import__("sys").argv[1])
E, T, L, REPO = W / "evidence" / "AD-61", W / "tmp", W / "logs", W / "main"
facts = json.loads((E / "closing-facts-131.json").read_text(encoding="utf-8"))
print("1. closing facts: top keys:", sorted(facts))
for key in ("item", "floor", "reader", "agents", "calls", "mutations"):
    if key in facts:
        v = facts[key]
        print(f"   {key}:", sorted(v) if isinstance(v, dict) else v)
if "item" in facts:
    for key in ("floor", "mutations", "sqlite", "lab"):
        if key in facts["item"]:
            v = facts["item"][key]
            print(f"   item.{key}:", sorted(v) if isinstance(v, dict) else v)
for key in ("has_item", "shape", "head", "prev", "lesson"):
    print(f"   {key} =", facts.get(key, "<<ABSENT>>"))
print("2. tmp sources r131_evidence.py reads:")
for name in ("r131_preview.txt", "r131-commit-msg-item.txt", "r131-commit-msg-records.txt", "r131-release-title.txt", "r131-release-text.txt",
             "r131-review-facts.json", "r131-ra32-facts.json", "r131-review-filled.json", "r131-texts.json", "r131-item-commit.txt"):
    p = T / name
    print(f"   {name}: {'%d bytes' % p.stat().st_size if p.exists() else 'ABSENT'}")
print("3. logs of the label (names only):", sorted(p.name for p in L.glob("AD-61b-*") if "run-begin" not in p.name))
print("   (run-begin files present:", sum(1 for p in L.glob("AD-61b-*") if "run-begin" in p.name), "- not read)")
print("4. the evidence tool's regexes on the real files (groups only):")
ledger = subprocess.run(["git", "-C", str(REPO), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-61`", ledger)
print("   ledger row groups:", m.groups() if m else None)
lock = (L / "AD-61b-lock.txt").read_bytes().decode("utf-8", errors="replace")
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
print("   masked lock copy: %d bytes, started groups: %s, lines mentioning token: %d (content not printed)" % (len(lock), lk.groups() if lk else None, sum(1 for r in lock.split("\n") if "token" in r.lower())))
release = (L / "AD-61b-release.log").read_bytes().decode("utf-8", errors="replace")
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release)
print("   release log: %d bytes, release groups: %s" % (len(release), rel.groups() if rel else None))
for name in ("AD-61b-release.log", "AD-61b-write.out", "AD-61b-backup.log", "AD-61b-facts.out", "AD-61b-docshape.out", "AD-61b-dupecheck.log", "AD-61b-automation.log"):
    p = L / name
    if p.exists():
        txt = p.read_bytes().decode("utf-8", errors="replace")
        print("   %s: %d bytes, lines with 'token' (any case): %d, hex32 runs: %d" % (name, len(txt), sum(1 for r in txt.split("\n") if "token" in r.lower()), len(re.findall(r"\b[0-9a-f]{32,}\b", txt))))
    else:
        print("   %s: ABSENT" % name)
print("5. the records agent (application metadata; no id printed):")
agents = json.loads((T / "r131m-usage-agents.json").read_text(encoding="utf-8"))
for role, spec in agents.items():
    print(f"   role {role}: spec keys {sorted(spec)}")
    meta_path = Path(spec["meta"])
    meta = json.loads(meta_path.read_bytes().decode("utf-8"))
    out = meta_path.with_name("output.txt")
    print("     status=%s tokens=%s toolUses=%s durationMs=%s createdAt=%s completedAt=%s | output.txt: %s" % (
        meta.get("status"), meta.get("totalTokens"), meta.get("totalToolUseCount"), meta.get("totalDurationMs"), meta.get("createdAt"), meta.get("completedAt"),
        ("%d bytes" % out.stat().st_size) if out.exists() else "ABSENT"))
    print("     meta keys:", sorted(k for k in meta if k not in ("agentId", "prompt", "parentSessionId", "sessionId")))
print("6. the application log's events of the records agent (event names, stamps, context key names):")
Z = Path(r"C:\Users\PC\.zcode\cli\log")
log = Z / "zcode-2026-12-18.jsonl"
rid = json.loads((T / "r131m-roles.json").read_text(encoding="utf-8"))["records"][1]
seen = {}
rows = []
for raw in log.read_bytes().decode("utf-8", errors="replace").split("\n"):
    if not raw.strip() or rid not in raw:
        continue
    try:
        ev = json.loads(raw)
    except ValueError:
        continue
    name = ev.get("event", "?")
    seen[name] = seen.get(name, 0) + 1
    if name not in ("model.request.completed", "model.request.started", "tool.call.started", "tool.call.completed", "model_io") or "subagent" in name:
        rows.append((ev.get("timestamp", "?"), name, ev.get("sessionId", "") == "sess_subagent_" + rid, sorted((ev.get("context") or {}).keys())))
for name, n in sorted(seen.items()):
    print("   ", name, n)
for row in rows[:40]:
    print("   ", row)
if len(rows) > 40:
    print("    … %d more" % (len(rows) - 40))
