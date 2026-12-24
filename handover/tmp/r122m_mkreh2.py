# r122m_mkreh2.py — run 122 (main session): derive the rehearsal runner of the variant «one run without a lock since the
# last closing» from tmp/r122m_rehrun.sh: after the setup, one tally line and its note go into the REHEARSAL workspace only
# (tmp/r122-w; never the real logs/run-tally.log). Same steps otherwise; its own log name. Usage: r122m_mkreh2.py
import pathlib

T = pathlib.Path(__file__).resolve().parent
text = (T / "r122m_rehrun.sh").read_text(encoding="utf-8")
OLD_SETUP = 'rm -f "$WS-setup.log"\n'
NEW_SETUP = OLD_SETUP + (
    "# the variant «one run without a lock since the last closing»: a tally line and its note in the REHEARSAL workspace only\n"
    "echo \"$(date '+%Y-%m-%dT%H:%M:%S') BLOCKED AD-59\" >> \"$WS/logs/run-tally.log\"\n"
    "\"$PY\" -X utf8 \"$T/r122m_locknote.py\" \"$SM\" --rehearsal \"$(tail -1 \"$WS/logs/run-tally.log\")\" || { echo \"LOCKLESS SETUP FAILED\"; exit 1; }\n"
    "echo \"lockless variant: $(tail -1 \"$WS/logs/run-tally.log\") | folded before: $(cat \"$WS/logs/run-tally.folded\")\"\n")
OLD_LOG = 'r122m-reh-$MODE-$N${REAL:+-real}.log'
NEW_LOG = 'r122m-rehlock-$MODE-$N${REAL:+-real}.log'
assert text.count(OLD_SETUP) == 1 and text.count(OLD_LOG) == 1, (text.count(OLD_SETUP), text.count(OLD_LOG))
assert "$T/r122m_locknote.py" not in text
(T / "r122m_rehrun_lockless.sh").write_text("# VARIANT «one run without a lock» (made by r122m_mkreh2.py from r122m_rehrun.sh)\n" + text.replace(OLD_SETUP, NEW_SETUP).replace(OLD_LOG, NEW_LOG),
                                          encoding="utf-8", newline="\n")
print("written: r122m_rehrun_lockless.sh")
