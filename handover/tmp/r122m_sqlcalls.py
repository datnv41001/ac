# r122m_sqlcalls.py — run 122 (main session, read-only): list the call sites of the amc_acl functions of part three in the
# Python layer and the tests of the code clone, with the statement text, so that the contract SQL <-> Python can be compared
# without the lab. Usage: r122m_sqlcalls.py <clone> <out>
import pathlib
import re
import sys

C = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
FUNCS = ["billing_covered", "billing_reconcile", "payment_add", "refund_add", "refund_decide", "refund_record", "dunning_policy_set",
         "dunning_run", "invoice_void", "billing_invoice_step", "subscription_step", "subscription_period_first", "work_grant_open"]
pattern = re.compile(r"\b(" + "|".join(FUNCS) + r")\s*\(", re.S)
out = []
for folder in ("app", "tests"):
    for path in sorted((C / folder).rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for m in pattern.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            # the enclosing string literal: from the previous quote before the call to the next quote after it
            before = text[max(0, m.start() - 700):m.start()]
            after = text[m.end(): m.end() + 700]
            opens = [(before.rfind(q), q) for q in ('"""', "'''", '"', "'")]
            start, quote = max(opens, key=lambda t: t[0])
            end = after.find(quote if len(quote) == 1 else quote) if quote else -1
            if len(quote) == 3:
                end = after.find(quote)
            literal = (before[start + len(quote):] + m.group(0) + after[:end] if end >= 0 else before[start + len(quote):] + m.group(0)) if start >= 0 else m.group(0)
            literal = " ".join(literal.split())
            out.append(f"##### {path.relative_to(C).as_posix()}:{line} | {m.group(1)}\n{literal[:900]}\n")
OUT.write_text("\n".join(out), encoding="utf-8", newline="\n")
print(f"call sites: {len(out)} -> {OUT.name}")
for name in FUNCS:
    print(f"  {name}: {sum(1 for o in out if ('| ' + name + '\n') in o)}")
