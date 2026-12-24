# r122m_patch_records5b.py — run 122 (main session): three follow-ups to patch 5, found by the rehearsals 5–8 of 2026-12-17.
#   a) the head of «Lịch» must name the enabled flag of the NEW state when the state changed (the row used to keep the flag of
#      the previous state: «Ứng dụng báo `enabled` 0, trạng thái `active` …»);
#   b) (applied by hand before this script, kept here for the record) the rebuild's migrate log is labrebuild-1-migrate.out; the
#      «public tables» line of the versions file is the third line; the enabled flag printed with the previous status is the one
#      of the LATEST previous state (EN_PREV), not the one of the state before it.
# Idempotent. Usage: r122m_patch_records5b.py
import pathlib

T = pathlib.Path(__file__).resolve().parent
p = T / "r122.py"
text = p.read_text(encoding="utf-8")
NEW = '''if not SAME:  # patch 5b: the head of the row names the enabled flag of the NEW state (it used to keep the flag of the previous state)
    assert lich.count(SENT_PREFIX) == 1 and (" " + SENT_PREFIX) in lich, (lich.count(SENT_PREFIX), lich[:60])  # the sentence follows the sentence of the check
    c.swap("| Lịch |", SENT_PREFIX, f"Ứng dụng báo `enabled` {EN}, ")
'''
ANCHOR = "assert STATUS in STREAK_OF and PREV_STATUS in STREAK_OF, (STATUS, PREV_STATUS)\n"
if "patch 5b: the head of the row names the enabled flag of the NEW state" in text:
    print("patch 5b: already applied")
else:
    assert text.count(ANCHOR) == 1, text.count(ANCHOR)
    # after the tie of patch 5 (which stands right under the anchor)
    i = text.index(ANCHOR) + len(ANCHOR)
    j = text.index("\n", i) + 1  # the end of the patch-5 tie line
    assert text[i:j].startswith("assert (EN, STATUS) == (STOPF["), text[i:j][:60]
    text = text[:j] + NEW + text[j:]
    compile(text, "r122.py", "exec")
    p.write_text(text, encoding="utf-8", newline="\n")
    print("patch 5b applied to r122.py")
