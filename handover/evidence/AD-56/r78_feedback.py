"""Run 78: the feedback memory on browser journeys gets what run 78 taught (the file keeps its line endings), and the index line of
that memory gets one clause.
Usage: r78_feedback.py <feedback file> <index file> [--write]"""
import sys
from pathlib import Path

path, index_path = Path(sys.argv[1]), Path(sys.argv[2])
WRITE = "--write" in sys.argv
raw = path.read_bytes()
assert b"\r" not in raw, "the file was read as LF; look again before writing"
lines = raw.decode("utf-8").split("\n")
index_raw = index_path.read_bytes()
assert b"\r" not in index_raw
itext = index_raw.decode("utf-8")
assert not any("run 78" in line for line in lines), "the file already speaks of run 78"


def swap_once(text, old, new):
    assert text.count(old) == 1, (old[:70], text.count(old))
    return text.replace(old, new)


last = [n for n, line in enumerate(lines) if line.startswith("`page.get_by_label(")]
why = [n for n, line in enumerate(lines) if line.startswith("**Why:**")]
desc = [n for n, line in enumerate(lines) if line.startswith("description: ")]
assert len(last) == 1 and len(why) == 1 and last[0] + 2 == why[0] and lines[last[0] + 1] == "" and len(desc) == 1, (last, why, desc)
NEW = [
    "For a member who was invited into an agency, the workspace of the deep link is the tenant of that agency — `?workspace=<tenant of the owner>` — and not `actor[\"tenant\"]`: every registered account owns an agency of their own, so with `actor[\"tenant\"]` the page opens the member's own empty agency and the journey reads empty lists (run 78, 2026-12-13: one red attempt). The journey of the brief page already does it right; copy its `open_desk`, not the account dict.",
    "The first sign-in of a cold server and browser can need more than the 5 s that `expect` waits by default: give the first `expect` after a sign-in `timeout=20000` (run 78: one red attempt). The app also keeps no session across a reload — the access token lives in memory and the refresh serves a living page only — so a step «after a reload» starts at the sign-in form: sign in again and say so in the test (run 78: one red attempt).",
    "The reflow and contrast checks pass on a page whose column is squeezed to a few characters a line (run 78: the facts of the secret panel at 390 px, found by opening the picture). Before a commit that changes a screen, open at least one picture at the narrowest width; give each pair of term and value a track of its own (a wrapper per pair in a grid of `repeat(auto-fit,minmax(min(100%,N),1fr))`).",
    "Write the files of a page after the red run of its journey. In run 78 the two page files were drafted first and had to be moved out of the tree so that the red run measured a tree without the page; a red run is honest only when nothing of the page is registered.",
]
lines = lines[:last[0] + 1] + [""] + NEW + lines[last[0] + 1:]
lines[desc[0]] = swap_once(lines[desc[0]], "misses a select wrapped in its label", "misses a select wrapped in its label; the workspace of an invited member; a cold sign-in; no session across a reload; open the narrowest picture before a commit")
text = "\n".join(lines)
entry = [line for line in itext.split("\n") if line.startswith("- [AMC browser journeys: import the file client fixture](")]
assert len(entry) == 1 and "run 78" not in entry[0] and entry[0].endswith("misses a select wrapped in its label (look it up inside its form)"), entry[0][-120:]
tail = "; run 78: the workspace of an invited member is the inviting agency's tenant, a cold sign-in can exceed the default 5 s, the app keeps no session across a reload, and the narrowest picture must be opened before a commit"
itext = swap_once(itext, entry[0], entry[0] + tail)
if WRITE:
    path.write_bytes(text.encode("utf-8"))
    index_path.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | feedback {len(raw)} -> {len(text.encode('utf-8'))} bytes, {len(raw.split(b'\n'))} -> {len(lines)} lines (LF kept) | index {len(index_raw)} -> {len(itext.encode('utf-8'))} bytes")
print("NEW PARAGRAPHS OF THE FEEDBACK FILE")
for line in NEW:
    print(line)
print("DESCRIPTION LINE")
print(lines[desc[0]])
print("INDEX LINE (the added clause onward)")
print(itext[itext.index(tail):][:len(tail) + 40])
