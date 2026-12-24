"""Run 125 (main session), on the code clone, after the first mutation rehearsal: the existing test that refuses a refund on a
failed payment looked for the word «thành công», which the OTHER refusal («Số hoàn tiền không vượt số đã ghi là thành công của
lần thanh toán») carries too — so mutation 25 (the refusal of a failed payment swapped for the other one) survived. The test
now looks for the words only the first refusal has («chỉ hoàn tiền cho»). The code is not touched: the test was too weak.
`check` only asserts; without it the clone file is rewritten with CRLF kept.
Usage: r125m_tests2.py <clone> [check]"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_billing_payments.py"
raw = path.read_bytes().decode("utf-8")
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")
OLD = 'json={"amount_minor": 1, "reason": "Trả lại lần thất bại", "request_key": key("on-failed")}), 409, "thành công")'
NEW = ('json={"amount_minor": 1, "reason": "Trả lại lần thất bại", "request_key": key("on-failed")}), 409, "chỉ hoàn tiền cho")\n'
       '    # The two refusals of a refund share the word «thành công»: the words looked for are the ones of the first alone (run 125).')
assert text.count(OLD) == 1, text.count(OLD)
assert text.count('"thành công")') == 1, "no other test looks for the word alone"
new = text.replace(OLD, NEW, 1)
compile(new, "tests/test_billing_payments.py", "exec")
if len(sys.argv) > 2 and sys.argv[2] == "check":
    print("CHECK ONLY — the anchor stands once; compiles")
    sys.exit(0)
path.write_bytes((new.replace("\n", "\r\n") if crlf else new).encode("utf-8"))
print("WRITTEN", path, "| lines", text.count("\n"), "->", new.count("\n"))
