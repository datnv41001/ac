"""Run 95: the fee amount is written in digits, with an optional decimal part and no thousands separators (an unambiguous
number on every market); the tests and the route say so. Usage: r95_patch_fee.py <repo>"""
from pathlib import Path
import sys

repo = Path(sys.argv[1])
test = repo / "tests" / "test_influence_execution.py"
s = test.read_text(encoding="utf-8")
head, tail = s.split("# --- Part three: the agreement file", 1)
before = {old: tail.count(old) for old in ("12,000,000", "15,000,000", "20,000,000", "10,000,000")}
assert all(before.values()), before
for old, new in (("12,000,000", "12000000"), ("15,000,000", "15000000"), ("20,000,000", "20000000"), ("10,000,000", "10000000")):
    tail = tail.replace(old, new)
old = '    # The fee is a number, its currency three capital letters, the digest of the consent form a digest, the form not blank.\n    for broken in ({"fee_amount": "twelve million"}, {"fee_currency": "dong"}, {"consent_digest": "not a digest"}, {"consent_form": "   "}):\n'
assert tail.count(old) == 1
tail = tail.replace(old, '    # The fee is written in digits, without separators; its currency is three capital letters; the digest of the consent form\n'
                         '    # is a digest; the form is not blank.\n'
                         '    for broken in ({"fee_amount": "twelve million"}, {"fee_amount": "12,000,000"}, {"fee_currency": "dong"},\n'
                         '                    {"consent_digest": "not a digest"}, {"consent_form": "   "}):\n')
test.write_text(head + "# --- Part three: the agreement file" + tail, encoding="utf-8", newline="")
print("fee amounts without separators:", before)

route = repo / "app" / "influence_execution.py"
r = route.read_text(encoding="utf-8")
old = ('    """What a revision of an agreement line says; in the sandbox the consent form and the fee are synthetic. The form itself\n'
       '    is not stored here: a revision names it and the digest of the copy the client was shown."""\n')
assert r.count(old) == 1, r.count(old)
r = r.replace(old, '    """What a revision of an agreement line says; in the sandbox the consent form and the fee are synthetic. The form itself\n'
                   '    is not stored here: a revision names it and the digest of the copy the client was shown. The fee is written in digits, with\n'
                   '    an optional decimal part and no thousands separators, so it reads the same on every market."""\n')
old = '    fee_amount: str = Field(max_length=40, pattern=r"^[0-9]+([.,][0-9]{1,4})?$")\n'
assert r.count(old) == 1, r.count(old)
r = r.replace(old, '    fee_amount: str = Field(max_length=40, pattern=r"^[0-9]+(\\.[0-9]{1,2})?$")\n')
route.write_text(r, encoding="utf-8", newline="")
print("route patched")
