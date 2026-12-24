"""Run 120 (main session): second patch of the records tools, so that the rehearsal can run with the REAL four item files
of the page (then every assert of the real run is exercised: the page needles, the one removed line, the byte-identical old
journeys). The gates that were tied to REHEARSAL=1 are tied to PLACEHOLDER=1 instead: only a rehearsal with the placeholder
journey file (no third journey) takes the old branches. Applied once (marker file) on top of r120m_patch1.py.
Usage: r120m_patch2.py <tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r120m-patch2.done"
assert not MARK.exists() and (T / "r120m-patch1.done").exists(), "patch 1 must come first, patch 2 runs once"


def once(text, old, new):
    assert text.count(old) == 1, (old[:90], text.count(old))
    return text.replace(old, new)


def patch(name, apply):
    path = T / name
    raw = path.read_bytes()
    assert b"\r" not in raw, name
    text = apply(raw.decode("utf-8"))
    path.write_bytes(text.encode("utf-8"))
    print(f"patched {name}: {len(raw)} -> {len(text.encode('utf-8'))} bytes")


def r120(text):
    return once(text, "if REHEARSAL:\n    assert JOURNEYS == 2, JOURNEYS  # the placeholder journey file is the committed one plus a comment: no third journey yet\n",
                'if os.environ.get("PLACEHOLDER") == "1":  # only the rehearsal with the placeholder journey file (the committed one plus a comment): the real files run the real asserts\n'
                "    assert JOURNEYS == 2, JOURNEYS  # no third journey yet\n")


def item_message(text):
    return once(text, 'REHEARSAL = os.environ.get("REHEARSAL") == "1"  # the rehearsal copies the placeholder journey file (unchanged): the real-run asserts are gated',
                'REHEARSAL = os.environ.get("PLACEHOLDER") == "1"  # only the rehearsal with the placeholder journey file (unchanged): the real files run the real asserts')


def rehearse(text):
    text = once(text, "with a PLACEHOLDER set of item files ($W/tmp/r120-placehold: the four paths",
                "with the REAL item files of the page by default (SRC=tmp/r120-clone; the placeholder set tmp/r120-placehold only when SRC names it, PLACEHOLDER=1: the four paths")
    text = once(text, 'C="$T/r120-records-clone"; WS="$T/r120-w"; PH="$T/r120-placehold"\n',
                'C="$T/r120-records-clone"; WS="$T/r120-w"; PH="$T/r120-placehold"\n'
                'SRC="${SRC:-$T/r120-clone}"; PLACEHOLDER=0; case "$SRC" in */r120-placehold) PLACEHOLDER=1 ;; esac  # the real page files by default\n')
    text = once(text, '[ -d "$PH/app" ] || { echo "THE PLACEHOLDER ITEM FILES ARE MISSING ($PH)"; exit 1; }\n',
                '[ "$PLACEHOLDER" = 0 ] || [ -d "$PH/app" ] || { echo "THE PLACEHOLDER ITEM FILES ARE MISSING ($PH)"; exit 1; }\n')
    text = once(text, 'SRC="$PH" REHEARSAL=1 REDLOG=', 'SRC="$SRC" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 REDLOG=')
    text = once(text, 'SRC="$PH" REHEARSAL=1 bash "$T/r120_copy.sh"', 'SRC="$SRC" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 bash "$T/r120_copy.sh"')
    text = once(text, 'R="$C" WS="$WS" REHEARSAL=1 bash "$T/r120_commit.sh"', 'R="$C" WS="$WS" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 bash "$T/r120_commit.sh"')
    text = once(text, 'env $MODEARG R="$C" WS="$WS" REHEARSAL=1 bash "$T/r120_c.sh"', 'env $MODEARG R="$C" WS="$WS" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 bash "$T/r120_c.sh"')
    return once(text, 'env $MODEARG R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r120_c.sh"', 'env $MODEARG R="$C" WS="$WS" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 WRITE=1 bash "$T/r120_c.sh"')


for name, apply in (("r120.py", r120), ("r120_item_message.py", item_message), ("r120_rehearse.sh", rehearse)):
    patch(name, apply)
MARK.write_text("applied\n", encoding="utf-8")
print("patch 2 applied once; marker", MARK.name)
