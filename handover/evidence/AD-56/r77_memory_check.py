"""Run 77, before the memory write: two sentences of the new state bullet are checked against their sources — the claim that
section 10 of the ledger already holds the owner's row about turning the schedule back on, and the sentence about the last full
PostgreSQL suite (which must be the wording of the state bullet of the run before, or be dropped).
Usage: r77_memory_check.py <note of the run before> <ledger> <dry file>"""
import sys
from pathlib import Path

old = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
state = [line for line in old if line.startswith("- Current state after run 76 (")]
assert len(state) == 1
state = state[0]
dry = Path(sys.argv[3]).read_text(encoding="utf-8").split("\n\n===== INDEX =====\n")
new = [line for line in dry[0].split("\n") if line.startswith("- Current state after run 77 (")]
assert len(new) == 1
new = new[0]
print("== OLD STATE: sentences with the words looked for")
for key in ("full PostgreSQL suite", "section 10", "Automations", "shifts it by one", "review 10"):
    for sentence in state.split(". "):
        if key in sentence:
            print(f"[old | {key}] {sentence[:420]}")
print("== NEW STATE: the same words")
for key in ("full PostgreSQL suite", "section 10", "Automations", "shifts it by one"):
    for sentence in new.split(". "):
        if key in sentence:
            print(f"[new | {key}] {sentence[:420]}")
ledger = Path(sys.argv[2]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
heads = [n for n, line in enumerate(ledger) if line.startswith("## ")]
print("== LEDGER SECTIONS", [(n, ledger[n][:60]) for n in heads][:14])
start = next(n for n in heads if ledger[n].startswith("## 10."))
stop = min(n for n in heads if n > start)
rows = [line for line in ledger[start:stop] if line.startswith("| ") and not line.startswith("|---")]
print(f"== SECTION 10 rows: {len(rows)}")
for row in rows:
    print(f"[10] {row[:300]}")
hits = [line[:300] for line in ledger if "Bật lại lịch" in line]
print(f"== LINES OF THE WHOLE LEDGER WITH «Bật lại lịch»: {len(hits)}")
for line in hits[:12]:
    print("[ledger] " + line)
index = dry[1]
pointer = [line for line in index.split("\n") if line.startswith("- [AMC project location & env caveats](")]
assert len(pointer) == 1
at = pointer[0].index("placeholder facts")
print("== INDEX POINTER from «placeholder facts» to the end")
print(pointer[0][at:])
