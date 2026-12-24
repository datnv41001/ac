# r122m_patch5.py — run 122 (main session): the invoice list is newest first, so the draft of period 2 comes before the
# open invoice of period 1; the assertion names the numbers. The anchor must match exactly once (asserted).
# Usage: r122m_patch5.py <clone>
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_billing_payments.py"
text = path.read_text(encoding="utf-8")
old = '''    assert [one["status"] for one in drafts(api, base, owner)] == ["open", "draft"]
'''
new = '''    # The invoice list is newest first: the draft of period 2, then the open invoice of period 1.
    assert [(one["number"], one["status"]) for one in drafts(api, base, owner)] == [(2, "draft"), (1, "open")]
'''
assert text.count(old) == 1, text.count(old)
path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
print("patched the invoice-list assertion")
