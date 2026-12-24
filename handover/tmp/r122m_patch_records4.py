# r122m_patch_records4.py — run 122 (main session): the sentence on the runs without a lock groups equal causes. While the
# loop is in its STOP STATE every arriving prompt adds one tally line with the same short cause; the closing must not
# repeat that cause once per line but name the times together: «t1, t2, t3, `BLOCKED`: cause». For distinct causes the
# text is exactly what the earlier rehearsals produced. Applied once. Usage: r122m_patch_records4.py
import pathlib
import shutil

T = pathlib.Path(__file__).resolve().parent
BEFORE = T / "r122m-original-before-patch4"
BEFORE.mkdir(exist_ok=True)
path = T / "r122.py"
text = path.read_text(encoding="utf-8")
MARKER = "lockless_groups=len(GROUPS)"
if MARKER in text:
    print("r122.py: already applied")
    raise SystemExit(0)
OLD = 'LOCKLESS_LIST = "; ".join(f"{note[\'at\']}, {note[\'kind\']}: {note[\'cause\']}" for line in NEW_TALLY for note in NOTES if note["tally"] == line)\n'
NEW = ('GROUPS = []  # the runs without a lock in the order of their tally lines; an equal cause shares one bracket (the times together)\n'
       'for line in NEW_TALLY:\n'
       '    note = next(n for n in NOTES if n["tally"] == line)\n'
       '    if GROUPS and (GROUPS[-1]["kind"], GROUPS[-1]["cause"]) == (note["kind"], note["cause"]):\n'
       '        GROUPS[-1]["at"].append(note["at"])\n'
       '    else:\n'
       '        GROUPS.append({"at": [note["at"]], "kind": note["kind"], "cause": note["cause"]})\n'
       'LOCKLESS_LIST = "; ".join(f"{\', \'.join(g[\'at\'])}, {g[\'kind\']}: {g[\'cause\']}" for g in GROUPS)\n'
       'c.fact(lockless_groups=len(GROUPS), lockless_lines=len(NEW_TALLY))\n')
assert text.count(OLD) == 1, text.count(OLD)
if not (BEFORE / "r122.py").exists():
    shutil.copyfile(path, BEFORE / "r122.py")
path.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
print("patched r122.py: 1 replacement applied")
