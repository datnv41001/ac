"""Run 131 (records agent): fill the TEXTS of management review 8 no. 16, of the fourth ra 32, of the journal cell and of
the checkpoint sentences from the texts file of the main session (W/tmp/r131-texts.json) and from the two facts files
written under the lock (review16-facts.json, ra32-4-facts.json). Placeholder grammar:
  {r.PATH}  — a path into review16-facts.json: KEY or KEY[i] or KEY[i].SUB[j] (negative indexes allowed, hyphenated keys
              allowed, the leaf must be a scalar), e.g. {r.lock_total_min}, {r.runs[0].start}, {r.items_head.BLOCKED-OWNER}
  {a.PATH}  — the same into ra32-4-facts.json
  {AT}      — the writing time HH:MM (the clock at fill time, or the AT environment variable)
  {DAY}     — the writing day DD/MM/YYYY
  {START}   — this run's lock start HH:MM, read from the masked lock copy <W>/logs/AD-61b-lock.txt (5th argument <W>)
A number may stand outside a placeholder only inside backticks or where a lint shape of the closing accepts it (a time, a
date, a commit, «review 8», «rà 32», «mục 9», the identifier codes SAA-05 / AGY-03 / MKT-14 / G-9); every other digit in
the template refuses the fill, and so does a left brace that is not a placeholder, a missing key, a null or a nested value.
Numbers in words («một trăm ba mươi mốt») need no marker: they carry no digit; the closing derives and asserts them.
The tool refuses to fill when
  - a required key of the texts file is missing (review16.heading, review16.scope, review16.points == 10 strings,
    ra32_4, journal, checkpoint_notes),
  - a placeholder names a key the facts file does not have,
  - the TEMPLATE carries a left brace that is not a placeholder, or a digit that is neither inside backticks nor part of a
    placeholder (a number typed by hand — the lint of ``Closing`` refuses numbers that are not facts, so the texts may
    carry numbers only as placeholders, inside backticks, or as lint shapes),
  - after filling a brace is left, or a filled text carries a digit outside backticks that is neither one of the filled
    placeholder values nor a lint shape,
  - the journal cell or the checkpoint notes carry a pipe (they are single cells of single rows).
The out JSON carries the filled texts, every filled value again under ``numbers`` (the closing registers each of them as a
fact, as r123.py does) and the review as a list of 12 lines.
Usage: r131_review_text.py <texts json> <review facts json> <ra32 facts json> <out json> [<W>]"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import NUMBER, SHAPES  # noqa: E402

# the identifier codes of the ledger whose digits are parts of names, not measurements (the lint of the closing
# registers them as facts; here they are accepted as shapes for the same reason), and the ordinals of past
# reviews/rà-32 («lần thứ 12») — fixed historical constants of the ledger, registered as facts by the closing
SHAPES = SHAPES + [r"\b(?:SAA|AGY|MKT|WF|XD|SOW)-\d+\b", r"\bG-\d+\b", r"lần thứ \d+", r"[Rr]à \d+", r"`[A-Za-z_./\\-]*\d+[A-Za-z_./\\-]*`"]

texts_path, review_path, ra32_path, out_path = (Path(a) for a in sys.argv[1:5])
WARG = Path(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5] not in ("-",) else None  # the workspace: {START} comes from its masked lock copy
CFACTS = Path(sys.argv[6]) if len(sys.argv) > 6 else None  # the closing-facts JSON: the {c.PATH} namespace resolves against it
# a placeholder names a path into the facts JSON: ``r.KEY``, ``r.KEY[i]``, ``r.KEY[i].SUB``, negative indexes allowed;
# a segment may carry a hyphen (the tally uses BLOCKED-OWNER) — quoted in the texts as {r.items_head.BLOCKED-OWNER};
# the bare names {AT} (writing time HH:MM), {DAY} (DD/MM/YYYY) and {START} (this run's lock start, HH:MM) are filled
# from the clock and from the masked lock copy ``<W>/logs/AD-61b-lock.txt``, never typed anywhere
PLACE = re.compile(r"\{([rac])\.([A-Za-z_][A-Za-z0-9_-]*(?:\[-?\d+\])?(?:\.[A-Za-z_][A-Za-z0-9_-]*(?:\[-?\d+\])?)*)\}|\{(AT|DAY|START)\}")
from datetime import datetime  # noqa: E402
BARE = {"AT": datetime.now().strftime("%H:%M"), "DAY": datetime.now().strftime("%d/%m/%Y"), "START": None}
if os.environ.get("AT"):
    assert re.fullmatch(r"\d\d:\d\d", os.environ["AT"]), os.environ["AT"]
    BARE["AT"] = os.environ["AT"]
if WARG is not None:
    lockcopy = (WARG / "logs" / "AD-61b-lock.txt").read_text(encoding="utf-8")
    BARE["START"] = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d):\d\d", lockcopy).group(1)
else:
    BARE["START"] = BARE["AT"]  # a rehearsal without a workspace argument: the lock copy of the caller stands in


def resolve(facts, path):
    cur = facts
    for part in path.split("."):
        m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_-]*)(?:\[(-?\d+)\])?", part)
        if not m or m.group(1) not in cur:
            return None, f"no key {m.group(1) if m else part!r}"
        cur = cur[m.group(1)]
        if m.group(2) is not None:
            if not isinstance(cur, list):
                return None, f"{m.group(1)} is not a list"
            i = int(m.group(2))
            if i < 0:
                i += len(cur)
            if not 0 <= i < len(cur):
                return None, f"index {m.group(2)} out of range for {m.group(1)}"
            cur = cur[i]
    return cur, None


def fail(message):
    print(f"r131_review_text: REFUSED — {message}")
    sys.exit(1)


texts = json.loads(texts_path.read_text(encoding="utf-8"))
for key in ("review16", "ra32_4", "journal", "checkpoint_notes"):
    if key not in texts:
        fail(f"the texts file has no key {key}")
for key in ("heading", "scope", "points"):
    if key not in texts["review16"]:
        fail(f"review16 has no key {key}")
points = texts["review16"]["points"]
if not isinstance(points, list) or len(points) != 10 or not all(isinstance(p, str) for p in points):
    fail(f"review16.points must be a list of exactly 10 strings (got {type(points).__name__}, len {len(points) if isinstance(points, list) else '?'})")
FACTS = {"r": json.loads(review_path.read_text(encoding="utf-8")), "a": json.loads(ra32_path.read_text(encoding="utf-8"))}
FACTS["c"] = json.loads(CFACTS.read_text(encoding="utf-8")) if CFACTS is not None and CFACTS.exists() else {}
PARTS = dict(texts["review16"])
PARTS["ra32_4"], PARTS["journal"], PARTS["checkpoint_notes"] = texts["ra32_4"], texts["journal"], texts["checkpoint_notes"]

# --- lint the TEMPLATES: no stray brace, no digit outside backticks and outside a placeholder ----------------------------------------
numbers = {}
for name in PARTS:
    chunks = points if name == "points" else [PARTS[name]]
    for ci, chunk in enumerate(chunks):
        where = f"{name}[{ci}]" if name == "points" else name
        if "|" in chunk and name in ("journal", "checkpoint_notes"):
            fail(f"{where} carries a pipe (it is a single cell of a single row)")
        # the digit rule applies outside code spans only; a placeholder inside backticks is refused (its fill is code)
        code_spans, plain_spans, last = [], [], 0
        for m in re.finditer(r"`[^`]*`", chunk):
            plain_spans.append((last, m.start()))
            code_spans.append((m.start(), m.end()))
            last = m.end()
        plain_spans.append((last, len(chunk)))
        # a placeholder inside backticks is fine (its fill is code-formatted, e.g. `{r.app_status}` -> `active`)
        residue = "".join(chunk[a:b] for a, b in plain_spans)
        residue = PLACE.sub("", residue)
        for brace in re.finditer(r"[{}]", residue):
            fail(f"{where}: a stray brace stands at …{residue[max(0, brace.start() - 30):brace.end() + 10]}…")
        # a digit survives in the template only when the closing's lint would accept it as a shape («rà 32», a time, a date,
        # «mục 9», «(1)» …); every other typed number must be a placeholder or stand in backticks
        bad = []
        for m in NUMBER.finditer(residue):
            around = residue[max(0, m.start() - 24):m.end() + 12]
            if not any(re.search(shape, around) for shape in SHAPES):
                bad.append(f"…{residue[max(0, m.start() - 30):m.end() + 10]}…")
        if bad:
            fail(f"{where}: a digit that no lint shape covers stands outside backticks and outside a placeholder: " + " | ".join(bad[:3]))

# --- fill -----------------------------------------------------------------------------------------------------------------------------
filled = {}


def fill(chunk, where):
    out, last = [], 0
    for m in PLACE.finditer(chunk):
        out.append(chunk[last:m.start()])
        if m.group(3):  # a bare {AT} / {DAY} / {START}
            name = m.group(3)
            textv = BARE[name]
            numbers[name.lower()] = textv
            out.append(textv)
            last = m.end()
            continue
        kind, path = m.group(1), m.group(2)
        value, why = resolve(FACTS[kind], path)
        if why:
            fail(f"{where}: the placeholder {m.group(0)} does not resolve in the {kind} facts file ({why})")
        if isinstance(value, (dict, list)):
            fail(f"{where}: the value of {m.group(0)} is a {type(value).__name__}, not a scalar")
        if value is None:
            fail(f"{where}: the value of {m.group(0)} is null — never write None into a text")
        textv = str(value)
        if "{" in textv or "}" in textv:
            fail(f"{where}: the value of {m.group(0)} carries a brace")
        numbers[f"{kind}.{path}"] = textv
        out.append(textv)
        last = m.end()
    out.append(chunk[last:])
    return "".join(out)


for name in PARTS:
    if name == "points":
        filled[name] = [fill(p, f"points[{i}]") for i, p in enumerate(points)]
    else:
        filled[name] = fill(PARTS[name], name)

# --- lint the FILLED texts: no brace; every digit outside backticks is a filled value or a lint shape ---------------------------------
covered = set()
for v in numbers.values():
    covered.add(v.replace(" ", ""))
    covered.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(str(v)))  # a filled list («165, 140 … và 171») covers each of its numbers
review_lines = [filled["heading"], filled["scope"]] + filled["points"]
for name, chunk in [("ra32_4", filled["ra32_4"]), ("journal", filled["journal"]), ("checkpoint_notes", filled["checkpoint_notes"])] + \
                   [(f"review[{i}]", line) for i, line in enumerate(review_lines)]:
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

# --- the shapes the closing and the library's schedule check rely on ------------------------------------------------------------------
headm = re.search(r"\*\*Review quản trị sau tám lượt có tiến triển \(lần thứ (\d+)\) · viết lúc (\d\d:\d\d) ngày (\d\d)/(\d\d)/(\d{4}) ở đầu lượt (\d+)", filled["heading"])
if not headm:
    fail("the heading does not carry «(lần thứ N) · viết lúc HH:MM ngày DD/MM/YYYY ở đầu lượt N» — the library's schedule check reads this shape")
if headm.group(1) != "16" or headm.group(6) != "131":
    fail(f"the heading names review {headm.group(1)} at run {headm.group(6)}; this run writes review 16 at the head of run 131")
if not filled["scope"].startswith("Phạm vi:"):
    fail("the scope does not start with «Phạm vi:»")
if "Chiến lược đã ghi ở lần rà 32 lần thứ tư (cùng lượt này, ở mục 9)." not in filled["scope"]:
    fail("the scope does not say «Chiến lược đã ghi ở lần rà 32 lần thứ tư (cùng lượt này, ở mục 9).»")
for n, para in enumerate(filled["points"], start=1):
    if not para.startswith(f"{n}. **"):
        fail(f"point {n} does not start with «{n}. **»")
if not filled["ra32_4"].startswith("**Rà 32 (lần thứ tư; ghi"):
    fail("ra32_4 does not start with «**Rà 32 (lần thứ tư; ghi …» (ghi ở lượt or ghi lúc, the stamp the texts carry)")
if "chi tiết ở review 8 lần thứ 16 của lưu trữ phần A).**" not in filled["ra32_4"][:200]:
    fail("ra32_4 does not name review 8 no. 16 of archive part A right after its stamp")

out = {"review16": {"heading": filled["heading"], "scope": filled["scope"], "points": filled["points"]},
       "ra32_4": filled["ra32_4"], "journal": filled["journal"], "checkpoint_notes": filled["checkpoint_notes"],
       "review_lines": review_lines, "numbers": numbers,
       "sources": {"texts": str(texts_path), "review_facts": str(review_path), "ra32_facts": str(ra32_path)}}
out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"r131_review_text: filled {len(numbers)} placeholders from {len(FACTS['r'])} r-keys and {len(FACTS['a'])} a-keys; "
      f"review 12 lines ({len(filled['heading'])}+{len(filled['scope'])}+{sum(len(p) for p in filled['points'])} chars), "
      f"ra32_4 {len(filled['ra32_4'])} chars, journal {len(filled['journal'])} chars, checkpoint_notes {len(filled['checkpoint_notes'])} chars -> {out_path.name}")
