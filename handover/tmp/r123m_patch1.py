"""Run 123, main session: patch 1 of r123.py after the records agent finished (16:56) —
(1) the block «Lượt trước» of the agent (usage files «not available at write time») is removed and rewritten after the checkpoint;
(2) the checkpoint block gains the repairs of the full read (blocker note, English word, doubled lab clause, start-with clause,
    template list, the clarification of the app's report at the head of run 121) — the new text is spliced from
    tmp/r123m_patch1_block.txt;
(3) FACTS gain the agents, the repairs and the carried reports.
Original: tmp/r123m-original-1712/r123.py. Applied once (marker tmp/r123m-patch1.marker). Line endings are kept.
Usage: r123m_patch1.py <W tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
P, MARK, BLOCK = T / "r123.py", T / "r123m-patch1.marker", T / "r123m_patch1_block.txt"
assert not MARK.exists(), "patch 1 was already applied"
raw = P.read_bytes()
CRLF = b"\r\n" in raw
lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")


def idx(prefix):
    hits = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, hits)
    return hits[0]


# (1) out with the agent's «Lượt trước» block (from AGENTS_TEXT up to the HD line, which stays)
a = idx('AGENTS_TEXT = ("Sổ đọc trọn của lượt này')
b = idx('HD = "| Hạng mục đang làm |"')
assert a < b and lines[b - 1].startswith('    + AGENTS_TEXT + f"ứng dụng báo lịch'), lines[b - 1][:70]
lines[a:b] = ["# «Lượt trước» is written after the checkpoint (below): it counts the rows the blocks here leave"]

# (2) the checkpoint block: from «CP = » up to the Milestone line (which stays)
a = idx('CP = "**Checkpoint cho lượt kế')
b = idx('MS = c.rows[c._line("| Milestone |")]')
assert a < b, (a, b)
block = BLOCK.read_text(encoding="utf-8").rstrip("\n").split("\n")
assert block[-1].startswith('          f"ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |")'), block[-1][:60]
lines[a:b] = block

# (3) FACTS
f = idx('         "lesson": LESSON_TEXT}')
lines[f:f + 1] = [
    '         "lesson": LESSON_TEXT,',
    '         "agents": {short: {"tokens": AG[short][f"ag_{short}_tokens"], "tool_uses": AG[short][f"ag_{short}_tools"]} for short in AG}, "agent_totals": AGTOTAL,',
    '         "repairs": {"places": FIXEDN, "repaired": REPAIRED, "sant_files": [SANT_BEFORE, SANT_AFTER], "blocker": BAD},',
    '         "carried_reports": DUP, "tool_compare_runs": TOCRUNS,',
    '         "findings_not_fixed": ["refund decision note accepted then dropped (no column, not in the audit event, not in the view) — field 15",',
    '                                "one intermediate red log of the fourth journey overwritten by the passing re-run (page agent workspace)"]}']

out = "\n".join(lines)
if CRLF:
    out = out.replace("\n", "\r\n")
P.write_bytes(out.encode("utf-8"))
MARK.write_text("patch 1 applied: r123.py (CRLF=%s)\n" % CRLF, encoding="utf-8")
print("patch 1 applied: r123.py lines", len(lines), "| CRLF", CRLF)
