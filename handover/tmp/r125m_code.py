"""Run 125 (main session), on the code clone: remove the two copies of the guard of write_run that run 122 wrote three times
(app/billing_payments.py: the same `if attempt.state != "scheduled": ... continue` block stands three times in a row since
c054c7b; behaviour does not change, but a mutation of the guard is masked by its copies). Nothing else changes.
`check` only asserts and prints; without it the clone file is rewritten with CRLF kept.
Usage: r125m_code.py <clone> [check]"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "app" / "billing_payments.py"
raw = path.read_bytes().decode("utf-8")
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")
BLOCK = ('        if attempt.state != "scheduled":\n'
         '            # An attempt this run stopped already (its invoice was paid by an earlier attempt) is not run again.\n'
         '            continue\n')
TRIPLE = BLOCK * 3
print("file", path, "| CRLF" if crlf else "| LF", "| chars", len(text))
# (reconcile reads `all(attempt.state != "scheduled" for attempt in attempts)` — no `if`, so it is not counted here)
print("guard lines `if attempt.state != \"scheduled\":`:", text.count('if attempt.state != "scheduled":'),
      "| triple block count:", text.count(TRIPLE), "| single block count:", text.count(BLOCK))
assert text.count(TRIPLE) == 1, "the triple block must stand exactly once"
assert text.count('if attempt.state != "scheduled":') == 3, "the three copies of write_run"
head = "    for attempt in due:\n" + TRIPLE
assert text.count(head) == 1
new = text.replace(TRIPLE, BLOCK)
assert new.count(head) == 0 and new.count("    for attempt in due:\n" + BLOCK) == 1
assert new.count('if attempt.state != "scheduled":') == 1, "the one guard"
removed = len(text.split("\n")) - len(new.split("\n"))
assert removed == 6, removed
compile(new, "app/billing_payments.py", "exec")
print("after: lines removed", removed, "| compiles")
if len(sys.argv) > 2 and sys.argv[2] == "check":
    print("CHECK ONLY — nothing written")
    sys.exit(0)
path.write_bytes((new.replace("\n", "\r\n") if crlf else new).encode("utf-8"))
print("WRITTEN", path)
