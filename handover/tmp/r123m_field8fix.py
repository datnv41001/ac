# r123m_field8fix.py — run 123 (main session): the page supplement names its three containers as «ô `billing-…`»; «ô» is the
# word of the ledger for a table cell, so the three become «khối `#billing-…`» (count asserted). Idempotent.
# Usage: r123m_field8fix.py <field8-page.txt>
import sys
p = sys.argv[1]
t = open(p, encoding="utf-8").read()
pairs = [("«Thanh toán giả định» (ô `billing-payments`)", "«Thanh toán giả định» (khối `#billing-payments`)"),
         ("«Hoàn tiền» (ô `billing-refunds`)", "«Hoàn tiền» (khối `#billing-refunds`)"),
         ("«Nhắc nợ» (ô `billing-dunning`)", "«Nhắc nợ» (khối `#billing-dunning`)")]
if "khối `#billing-payments`" in t:
    print("field 8 page text: already fixed")
else:
    for old, new in pairs:
        assert t.count(old) == 1, (old, t.count(old))
        t = t.replace(old, new)
    assert t.count("ô `billing-") == 0
    open(p, "w", encoding="utf-8", newline="\n").write(t)
    print("field 8 page text: three containers renamed;", len(t), "chars")
t = open(p, encoding="utf-8").read()
print("start:", t[:96]); print("end:  ", t[-230:])
print("field 11 chars:", len(open(sys.argv[1].replace("field8", "field11"), encoding="utf-8").read().strip()))
