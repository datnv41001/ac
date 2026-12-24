# r122m_patch_reh.py — run 122 (main session): the rehearsal runners copy the REAL tally log into the rehearsal workspace
# (setup, line 132) but not the real notes of the unfolded lines (tmp/r122-lockless.json of the REAL workspace): since
# arrival 1 ended lockless the real log holds unfolded lines, so the dry run refused («every unfolded tally line needs one
# note»). The runners now copy the real notes file after the setup, before any synthetic line. Idempotent. Usage: r122m_patch_reh.py
import pathlib

T = pathlib.Path(__file__).resolve().parent
ANCHOR = 'rm -f "$WS-setup.log"\n'
COPY = ('# the real notes of the real unfolded tally lines (the setup copied the real tally log): without them the closing refuses\n'
        '[ -f "$W/tmp/r122-lockless.json" ] && cp "$W/tmp/r122-lockless.json" "$WS/tmp/r122-lockless.json"\n')
for name in ("r122m_rehrun.sh", "r122m_rehrun_lockless.sh", "r122m_rehrun_lockless2.sh"):
    path = T / name
    text = path.read_text(encoding="utf-8")
    if "r122-lockless.json" in text and "the real notes of the real unfolded tally lines" in text:
        print(f"{name}: already patched")
        continue
    assert text.count(ANCHOR) == 1, (name, text.count(ANCHOR))
    path.write_text(text.replace(ANCHOR, ANCHOR + COPY), encoding="utf-8", newline="\n")
    print(f"{name}: patched")
# r122m_mkreh2.py / r122m_mkreh3.py derive the variant runners from r122m_rehrun.sh: a regeneration keeps the copy line when
# it starts from the patched r122m_rehrun.sh; when in doubt, run this script again (idempotent).
