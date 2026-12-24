"""Run 116, under the lock: repair the indentation r116_patch4.py left in tests/test_billing_invoicing.py (the assert of the
55000 expectation lost its indentation inside the else branch; pytest could not import the module).
Usage: r116_patch5.py <repo or clone>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_billing_invoicing.py"
text = path.read_text(encoding="utf-8")
lines = text.split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith('    assert raw_sqlstate(bind, owner, owner["tenant"], "UPDATE billing_invoices SET tax_minor = 0 WHERE id=:inv", names) == "55000"')]
assert len(hits) == 1, hits
lines[hits[0]] = "    " + lines[hits[0]]
before = lines[hits[0] - 1]
assert before.strip().startswith("# Not a move") and before.startswith("        "), before
compile("\n".join(lines), str(path), "exec")
path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print(f"indentation repaired at line {hits[0] + 1} of {path}")
