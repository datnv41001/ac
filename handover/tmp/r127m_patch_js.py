"""Run 127 (main session): the page change of the run in app/static/billing-desk.js — the row of a request for a refund and its line
under the payment carry the note a decider wrote with the decision (the API field decision_note), as text after the state, and
nothing when none was written. One helper, two uses, one sentence of the header comment. Every old span must occur exactly once; the
file keeps its CRLF endings. Idempotent: a second run refuses when the helper is already there.
Usage: r127m_patch_js.py <repo>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
path = repo / "app" / "static" / "billing-desk.js"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n"), "the file must be CRLF throughout"
text = raw.decode("utf-8").replace("\r\n", "\n")
assert "decisionNote" not in text and "decision_note" not in text, "the page change is already in the file"

EDITS = [
    # the header comment of the file: what the lists of the refunds say about a decision
    ("   «Đang nợ» and «Chưa trả».\n   When the server refuses because the page is out of date, the page is read again before\n",
     "   «Đang nợ» and «Chưa trả». The row of a request for a refund and its line under the payment carry the note a decider wrote\n"
     "   with the decision, as text — in the row after the reference of the recording, in the line at its end; a decision without\n"
     "   a note says nothing about one.\n"
     "   When the server refuses because the page is out of date, the page is read again before\n"),
    # the helper, after the moment of the sections of part three
    ("  const refused=e=>'Không thực hiện được: '+e.message;\n",
     "  /* The note a decider wrote with the decision of a request for a refund: as text; nothing when none was written. */\n"
     "  const decisionNote=r=>r.decision_note ? ' · ghi chú của quyết định: '+r.decision_note : '';\n"
     "  const refused=e=>'Không thực hiện được: '+e.message;\n"),
    # the line of a request under its payment, in the list of the payments (the note closes the line)
    ("          for(const r of x.refunds)node(inner,'li','Hoàn tiền '+money(r.amount_minor)+' · '+refundStates[r.status]+' · '+r.reason\n"
     "            +(r.record_reference ? ' · mã tham chiếu '+r.record_reference : ''));\n",
     "          for(const r of x.refunds)node(inner,'li','Hoàn tiền '+money(r.amount_minor)+' · '+refundStates[r.status]+' · '+r.reason\n"
     "            +(r.record_reference ? ' · mã tham chiếu '+r.record_reference : '')+decisionNote(r));\n"),
    # the row of a request in the list of the refunds (the note stands between the reference and the moment of the decision,
    # so that the state and the reference of a recorded refund stay next to each other as before)
    ("      +' · '+r.reason+' · '+refundStates[r.status]\n"
     "      +(r.record_reference ? ' · mã tham chiếu '+r.record_reference : '')\n"
     "      +(r.decided_at ? ' · xét lúc '+momentUTC(r.decided_at)+' bởi '+who(r.decided_by) : '')\n",
     "      +' · '+r.reason+' · '+refundStates[r.status]\n"
     "      +(r.record_reference ? ' · mã tham chiếu '+r.record_reference : '')+decisionNote(r)\n"
     "      +(r.decided_at ? ' · xét lúc '+momentUTC(r.decided_at)+' bởi '+who(r.decided_by) : '')\n"),
]
for old, new in EDITS:
    assert text.count(old) == 1, ("the span was not found exactly once:", old[:90], text.count(old))
    text = text.replace(old, new)
assert text.count("decisionNote(r)") == 2 and text.count("const decisionNote=") == 1
path.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
print("written", path, "|", len(text), "chars | CRLF kept | helper once, uses twice")
