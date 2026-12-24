# r121m_patch9.py — run 121, main session, patch 9 (applied once, marker file): the subject of the item commit said «N new
# lab-only test functions» for every new function; only the functions whose first fixture is `lab` are lab-only. The real
# commit of run 121 was amended right after it was made (tmp/r121m_amend.py: same tree); the tool now writes the same subject.
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch9.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)
path = T / "r121_item_message.py"
text = path.read_bytes().decode("utf-8")
old = 'text = f"""AD-59 part two tests and mutations: {len(NEWFUNCS)} new lab-only test functions in {FILES[0]}\n'
new = ('LABONLY = [n for n in NEWFUNCS if re.search(rf"^def {re.escape(n)}\\(lab[,)]", "\\n".join(added), re.M)]  # first fixture `lab`: skips on SQLite\n'
       'text = f"""AD-59 part two tests and mutations: {len(NEWFUNCS)} new test functions ({len(LABONLY)} of them lab-only) in {FILES[0]}\n')
assert text.count(old) == 1, text.count(old)
path.write_bytes(text.replace(old, new).encode("utf-8"))
MARK.write_text("patch 9 applied: the subject of the item message counts the lab-only functions\n", encoding="utf-8")
print("patch 9 applied")
