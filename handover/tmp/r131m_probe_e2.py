"""Run 131 (main session, post-release): does the run's token stand in any file the evidence tool would copy, or in any evidence
file? The token value is read IN MEMORY from the run-begin output (the file that holds it), never printed; only counts, file
names and shapes with every hex run masked come out. Also: the failed event of the records agent (context keys and numbers),
the token counters of its last requests, and the reader report's headings.
Usage: r131m_probe_e2.py <W>"""
import json
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
E, T, L = W / "evidence" / "AD-61", W / "tmp", W / "logs"
HEX = re.compile(r"[0-9A-Za-z_\-]{16,}")
begin = (L / "AD-61b-run-begin.out").read_bytes().decode("utf-8", errors="replace")  # holds the token: read in memory only
cands = set(re.findall(r"token=([0-9A-Za-z_\-]{8,})", begin))
print("1. token candidates in the run-begin output (values never printed):", [len(c) for c in cands])
assert len(cands) == 1, "the run-begin output does not hold exactly one token= value"
TOKEN = next(iter(cands))


def has_token(path):
    data = path.read_bytes()
    return data.count(TOKEN.encode("utf-8")) + data.count(TOKEN.upper().encode("utf-8"))


print("2. files under logs/ with the label that hold the token VALUE (names + counts):")
for p in sorted(L.glob("AD-61b-*")):
    n = has_token(p)
    if n or "run-begin" in p.name or "lock" in p.name:
        print("   %s: %d occurrence(s)" % (p.name, n))
print("3. token VALUE in the tmp sources the evidence tool copies, and in every evidence file:")
for p in sorted(E.iterdir()):
    if p.is_file():
        n = has_token(p)
        if n:
            print("   EVIDENCE %s: %d" % (p.name, n))
for name in ("r131_preview.txt", "r131-commit-msg-item.txt", "r131-commit-msg-records.txt", "r131-release-title.txt", "r131-release-text.txt",
             "r131-review-facts.json", "r131-ra32-facts.json", "r131-review-filled.json", "r131-texts.json", "r131-item-commit.txt"):
    n = has_token(T / name)
    print("   tmp/%s: %d" % (name, n))
print("   (files under evidence/AD-61 holding the token value: %d)" % sum(1 for p in E.iterdir() if p.is_file() and has_token(p)))
print("4. the release log's lines with «token», every hex run masked:")
for i, line in enumerate((L / "AD-61b-release.log").read_bytes().decode("utf-8", errors="replace").split("\n"), 1):
    if "token" in line.lower():
        print("   L%d: %s" % (i, HEX.sub(lambda m: "<hex%d>" % len(m.group(0)), line)[:260]))
print("5. the masked lock copy's token line, hex runs masked:")
for line in (L / "AD-61b-lock.txt").read_bytes().decode("utf-8", errors="replace").split("\n"):
    if "token" in line.lower():
        print("   %s" % HEX.sub(lambda m: "<hex%d>" % len(m.group(0)), line)[:200])
print("6. the write.out line with «token», masked:")
for line in (L / "AD-61b-write.out").read_bytes().decode("utf-8", errors="replace").split("\n"):
    if "token" in line.lower():
        print("   %s" % HEX.sub(lambda m: "<hex%d>" % len(m.group(0)), line)[:260])
print("7. the records agent's failed event and its last token counters (numbers only):")
Z = Path(r"C:\Users\PC\.zcode\cli\log")
log = Z / "zcode-2026-12-18.jsonl"
rid = json.loads((T / "r131m-roles.json").read_text(encoding="utf-8"))["records"][1]
last = []
for raw in log.read_bytes().decode("utf-8", errors="replace").split("\n"):
    if not raw.strip() or rid not in raw:
        continue
    try:
        ev = json.loads(raw)
    except ValueError:
        continue
    name = ev.get("event", "?")
    ctx = ev.get("context") or {}
    if name in ("subagent.background.failed", "turn.failed", "model.request.failed", "subagent.background.notification.enqueued"):
        print("   %s %s keys=%s" % (ev.get("timestamp"), name, sorted(k for k in ctx if k not in ("agentId", "parentSessionId", "agentType", "parentToolCallId"))))
        nums = {k: ctx[k] for k in ctx if isinstance(ctx[k], (int, float)) and k not in ("agentId",)}
        print("      numbers:", nums)
        for k in ("error", "errorMessage", "message", "reason", "code"):
            if k in ctx and isinstance(ctx[k], (str, int)):
                print("      %s: %s" % (k, HEX.sub(lambda m: "<hex%d>" % len(m.group(0)), str(ctx[k]))[:200]))
        if "error" in ctx and isinstance(ctx["error"], dict):
            print("      error dict keys:", sorted(ctx["error"]))
    if name == "model.request.completed" and isinstance(ctx.get("totalTokens"), int):
        last.append((ev["timestamp"], ctx.get("totalTokens"), ctx.get("totalToolUseCount"), ctx.get("totalDurationMs")))
print("   model.request.completed events with an int totalTokens:", len(last), "| last three:", last[-3:])
meta = json.loads(Path(json.loads((T / "r131m-usage-agents.json").read_text(encoding="utf-8"))["records"]["meta"]).read_bytes().decode("utf-8"))
print("   metadata: status=%s, error=%s, usage=%s" % (meta.get("status"), HEX.sub(lambda m: "<hex%d>" % len(m.group(0)), str(meta.get("error")))[:200], meta.get("usage")))
out = Path(meta["outputFile"]) if meta.get("outputFile") else Path(meta["metadataFile"]).with_name("output.txt")
if out.exists():
    print("   output.txt (%d bytes), masked: %s" % (out.stat().st_size, HEX.sub(lambda m: "<hex%d>" % len(m.group(0)), out.read_bytes().decode("utf-8", errors="replace")).replace("\n", " | ")[:300]))
print("8. the reader report's headings (agent-131-read.txt):")
for i, line in enumerate((T / "agent-131-read.txt").read_bytes().decode("utf-8", errors="replace").split("\n"), 1):
    if line.startswith("#") or line.startswith("**") and line.rstrip().endswith("**") and len(line) < 140:
        print("   L%d %s" % (i, line[:130]))
