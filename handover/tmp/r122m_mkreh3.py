# r122m_mkreh3.py — run 122 (main session): derive the rehearsal runner of the variant «TWO runs without a lock since the
# last closing» (the real situation after arrival 2 of 2026-12-16) from r122m_rehrun_lockless.sh: after the setup, TWO tally
# lines one second apart and a note for each go into the REHEARSAL workspace only. Usage: r122m_mkreh3.py
import pathlib

T = pathlib.Path(__file__).resolve().parent
text = (T / "r122m_rehrun_lockless.sh").read_text(encoding="utf-8")
OLD = 'echo "lockless variant: $(tail -1 "$WS/logs/run-tally.log") | folded before: $(cat "$WS/logs/run-tally.folded")"\n'
NEW = ('sleep 1; echo "$(date \'+%Y-%m-%dT%H:%M:%S\') BLOCKED AD-59" >> "$WS/logs/run-tally.log"\n'
       '"$PY" -X utf8 "$T/r122m_locknote.py" "$SM" --rehearsal "$(tail -1 "$WS/logs/run-tally.log")" || { echo "LOCKLESS SETUP FAILED"; exit 1; }\n'
       'echo "lockless variant 2: $(tail -n 2 "$WS/logs/run-tally.log" | tr "\\n" ";") | folded before: $(cat "$WS/logs/run-tally.folded")"\n')
OLD_LOG = "r122m-rehlock-$MODE-$N${REAL:+-real}.log"
NEW_LOG = "r122m-rehlock2-$MODE-$N${REAL:+-real}.log"
assert text.count(OLD) == 1 and text.count(OLD_LOG) == 1, (text.count(OLD), text.count(OLD_LOG))
(T / "r122m_rehrun_lockless2.sh").write_text("# VARIANT «TWO runs without a lock» (made by r122m_mkreh3.py)\n" + text.replace(OLD, OLD + NEW).replace(OLD_LOG, NEW_LOG),
                                            encoding="utf-8", newline="\n")
print("written: r122m_rehrun_lockless2.sh")
