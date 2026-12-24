# r122m_mkreh.py — run 122 (main session): derive tmp/r122m_rehrun.sh from the records agent's tmp/r122_rehearse.sh so that
# the main session can rehearse (1) with the REAL item files of the code clone instead of the placeholder set and (2) in the
# finished mode, with the body of the REAL default-suite rehearsal log of the main session instead of the fictitious
# numbers, under its own log names (tmp/r122m-reh-<mode>-<n>[-real].log). Substitutions only; each must hit the number of
# times the source has it (asserted). Usage: r122m_mkreh.py   then: r122m_rehrun.sh <finished|running> <n> [1]
import pathlib

T = pathlib.Path(__file__).resolve().parent
text = (T / "r122_rehearse.sh").read_text(encoding="utf-8")


def swap(old, new, times=1):
    global text
    assert text.count(old) == times, (text.count(old), old[:60])
    text = text.replace(old, new)


swap('# Run 122: the records agent\'s rehearsal of the whole lock phase on a scratch clone',
     '# Run 122 (MAIN SESSION copy of r122_rehearse.sh, made by r122m_mkreh.py): the third argument 1 = REAL item files of\n'
     '# tmp/r122-clone instead of the placeholder set, and (finished mode) the body of the real default-suite rehearsal log\n'
     '# tmp/r122-main-w/logs/AD-59h-mainreh-2-default-1.log instead of the fictitious numbers. Below: the agent\'s header.\n'
     '# Run 122: the records agent\'s rehearsal of the whole lock phase on a scratch clone')
swap('exec > >(tee "$T/r122-reh-$MODE-$N.log") 2>&1\n',
     'REAL="${3:-}"; SRCDIR=""\nexec > >(tee "$T/r122m-reh-$MODE-$N${REAL:+-real}.log") 2>&1\n')
swap('rm -f "$WS-setup.log"\n',
     'rm -f "$WS-setup.log"\n'
     'SRCDIR="$PH"\n'
     'if [ "$REAL" = "1" ]; then\n'
     '  SRCDIR="$T/r122-clone"  # the REAL item files; the rehearsal clone records its own fingerprint\n'
     '  REALDEF="$T/r122-main-w/logs/AD-59h-mainreh-2-default-1.log"\n'
     '  if [ "$MODE" = "finished" ] && grep -q "^pytest exit=0" "$REALDEF" 2>/dev/null; then\n'
     '    { head -1 "$WS/logs/AD-59h-default-1.log"; tail -n +2 "$REALDEF"; } > "$WS/logs/AD-59h-default-1.new" \\\n'
     '      && mv "$WS/logs/AD-59h-default-1.new" "$WS/logs/AD-59h-default-1.log"\n'
     '    echo "default-suite placeholder body replaced by the REAL rehearsal log of the main session: $(tail -2 "$REALDEF" | head -1 | cut -c1-120)"\n'
     '  else\n'
     '    echo "the placeholder default log stands (mode $MODE, real log exit: $(tail -1 "$REALDEF" 2>/dev/null | cut -c1-40))"\n'
     '  fi\n'
     'fi\n'
     'echo "item files taken from: $SRCDIR"\n')
swap('SRC="$PH" REHEARSAL=1', 'SRC="$SRCDIR" REHEARSAL=1', 2)
out = T / "r122m_rehrun.sh"
out.write_text(text, encoding="utf-8", newline="\n")
print("written", out.name, "| lines", text.count("\n"))
