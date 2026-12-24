"""Run 132: fill the TEXTS of the journal cell, of the checkpoint sentence and of the tail of the story of «Lượt trước» from the
texts file of the main session (W/tmp/r132-texts-for-fill.json, written by `r132.py --facts`: the variant of THIS shape under
the plain keys) and from the closing facts (W/tmp/r132-closing-facts.json). Placeholder grammar:
  {c.NAME}  — a key of the closing facts (a scalar: the run, a commit, a count, a number in words …)
  {AT}      — the writing time HH:MM (the clock at fill time, or the AT environment variable); the closing reads its stamp
              back from the filled file, so the texts and the rows name the same minute
  {DAY}     — the writing day DD/MM/YYYY
  {START}   — this run's lock start HH:MM, read from the masked lock copy <W>/logs/AD-61c-lock.txt (4th argument <W>)
A number may stand outside a placeholder only inside backticks or where a lint shape of the closing accepts it (a time, a
date, a commit, «review 8», «rà 32», «lần thứ 16», «trường 15», the identifier codes SAA-05 / AD-19 / G-9); every other digit
in the template refuses the fill, and so does a left brace that is not a placeholder or a key the facts do not have.
The tool refuses to fill when
  - a required key of the texts file is missing (journal, checkpoint_notes, story_tail),
  - a placeholder names a key the closing facts do not have, or its value is a list, a dict or null,
  - the TEMPLATE carries a stray brace, or a digit outside backticks that no lint shape covers (a number typed by hand — the
    lint of ``Closing`` refuses numbers that are not facts, so the texts carry numbers only as placeholders, inside backticks,
    or as lint shapes),
  - after filling a brace is left, or a filled text carries a digit outside backticks that is neither a filled value nor a
    lint shape,
  - the journal cell or the checkpoint notes carry a pipe (they are single cells of single rows).
The out JSON carries the filled texts and every filled value again under ``numbers`` (the closing registers each of them as
a fact).
Usage: r132_texts_fill.py <texts json> <closing facts json> <out json> <W>"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import NUMBER, SHAPES  # noqa: E402

# the identifier codes of the ledger whose digits are parts of names, not measurements, and the ordinals of past reviews
# («lần thứ 16») — fixed constants of the ledger, registered as facts by the closing
SHAPES = SHAPES + [r"\b(?:SAA|AGY|MKT|WF|XD|SOW)-\d+\b", r"\bG-\d+\b", r"lần thứ \d+", r"[Rr]à \d+", r"`[A-Za-z_./\\-]*\d+[A-Za-z_./\\-]*`"]
KEYS = ("journal", "checkpoint_notes", "story_tail")
texts_path, cfacts_path, out_path, WARG = (Path(a) for a in sys.argv[1:5])
PLACE = re.compile(r"\{c\.([A-Za-z_][A-Za-z0-9_]*)\}|\{(AT|DAY|START)\}")
BARE = {"AT": datetime.now().strftime("%H:%M"), "DAY": datetime.now().strftime("%d/%m/%Y"), "START": None}
if os.environ.get("AT"):
    assert re.fullmatch(r"\d\d:\d\d", os.environ["AT"]), os.environ["AT"]
    BARE["AT"] = os.environ["AT"]
lockcopy = (WARG / "logs" / "AD-61c-lock.txt").read_text(encoding="utf-8")
BARE["START"] = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d):\d\d", lockcopy).group(1)


def fail(message):
    print(f"r132_texts_fill: REFUSED — {message}")
    sys.exit(1)


texts = json.loads(texts_path.read_text(encoding="utf-8"))
for key in KEYS:
    if key not in texts:
        fail(f"the texts file has no key {key}")
    if not isinstance(texts[key], str) or not texts[key].strip():
        fail(f"{key} is not a non-empty string")
CF = json.loads(cfacts_path.read_text(encoding="utf-8"))
for key in ("this_run", "next_run"):
    if key not in CF:
        fail(f"the closing facts have no key {key}")

# --- lint the TEMPLATES: no stray brace, no digit outside backticks and outside a placeholder ----------------------------------------
numbers = {}
for name in KEYS:
    chunk = texts[name]
    if "|" in chunk:
        fail(f"{name} carries a pipe (it is a single cell of a single row)")
    if "  " in chunk or "\n" in chunk:
        fail(f"{name} carries a double space or a line break")
    residue = PLACE.sub("", chunk)
    for m in re.finditer(r"`[^`]*`", residue):  # code spans are skipped by the digit rule (a placeholder inside them was filled above)
        residue = residue.replace(m.group(0), "`»`", 1)
    for brace in re.finditer(r"[{}]", residue):
        fail(f"{name}: a stray brace stands at …{residue[max(0, brace.start() - 30):brace.end() + 10]}…")
    bad = []
    for m in NUMBER.finditer(residue):
        around = residue[max(0, m.start() - 24):m.end() + 12]
        if not any(re.search(shape, around) for shape in SHAPES):
            bad.append(f"…{residue[max(0, m.start() - 30):m.end() + 10]}…")
    if bad:
        fail(f"{name}: a digit that no lint shape covers stands outside backticks and outside a placeholder: " + " | ".join(bad[:3]))
    for m in PLACE.finditer(chunk):
        if m.group(1) and m.group(1) not in CF:
            fail(f"{name}: the placeholder {m.group(0)} is not a key of the closing facts")
        if m.group(1) and (isinstance(CF[m.group(1)], (list, dict)) or CF[m.group(1)] is None):
            fail(f"{name}: the closing fact {m.group(1)} is not a scalar")

# --- fill -----------------------------------------------------------------------------------------------------------------------------
filled = {}
numbers["at"], numbers["day"] = BARE["AT"], BARE["DAY"]  # the stamp of the fill is always recorded: the closing reads its writing time from here


def fill(chunk, where):
    out, last = [], 0
    for m in PLACE.finditer(chunk):
        out.append(chunk[last:m.start()])
        if m.group(2):  # a bare {AT} / {DAY} / {START}
            name = m.group(2)
            textv = BARE[name]
            numbers[name.lower()] = textv
        else:
            value = CF[m.group(1)]
            textv = str(value)
            if "{" in textv or "}" in textv:
                fail(f"{where}: the value of {m.group(0)} carries a brace")
            numbers["c." + m.group(1)] = value if isinstance(value, int) else textv
        out.append(textv)
        last = m.end()
    out.append(chunk[last:])
    return "".join(out)


for name in KEYS:
    filled[name] = fill(texts[name], name)

# --- lint the FILLED texts: no brace; every digit outside backticks is a filled value or a lint shape ---------------------------------
covered = set()
for v in numbers.values():
    covered.add(str(v).replace(" ", ""))
    covered.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(str(v)))
for name in KEYS:
    chunk = filled[name]
    last, uncovered = 0, []
    for m in re.finditer(r"`[^`]*`", chunk):
        plain = chunk[last:m.start()]
        last = m.end()
        for n in NUMBER.finditer(plain):
            value = n.group(0).replace(" ", "")
            around = plain[max(0, n.start() - 24):n.end() + 12]
            if value not in covered and not any(re.search(shape, around) for shape in SHAPES):
                uncovered.append(f"{value} in …{around}…")
    plain = chunk[last:]
    for n in NUMBER.finditer(plain):
        value = n.group(0).replace(" ", "")
        around = plain[max(0, n.start() - 24):n.end() + 12]
        if value not in covered and not any(re.search(shape, around) for shape in SHAPES):
            uncovered.append(f"{value} in …{around}…")
    if "{" in chunk or "}" in chunk:
        fail(f"{name}: a brace is left after filling")
    if uncovered:
        fail(f"{name}: digits that are neither filled placeholder values nor lint shapes: " + " | ".join(uncovered[:4]))

out = {name: filled[name] for name in KEYS}
out["numbers"] = numbers
out["sources"] = {"texts": str(texts_path), "closing_facts": str(cfacts_path)}
out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"r132_texts_fill: filled {len(numbers)} placeholders from {len(CF)} closing facts and the clock; "
      + ", ".join(f"{name} {len(filled[name])} chars" for name in KEYS) + f" -> {out_path.name}")
