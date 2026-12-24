"""Run 131 (main session): builds the Vietnamese texts file of run 131 (tmp/r131-texts.json) from the three drafts of the main
session, written directly in the placeholder grammar of the filler r131_review_text.py:
  tmp/r131m-texts-draft.json    review16 (heading, scope, ten points) and ra32_4
  tmp/r131m-texts-draft-2.json  journal and checkpoint_notes (the ITEM shape)
  tmp/r131m-texts-draft-3.json  journal_noitem and checkpoint_notes_noitem (the NO-ITEM shape)
A marker «@@name@@» may still stand in a draft only while a key is being requested: MAP (name -> placeholder) maps it; the
write mode refuses any marker that is not mapped.
Checks before anything is written: no marker left; review16 has exactly ten points whose bold titles are those of review 15;
no double space, no line break, no pipe in the journal cells; every digit outside backticks and outside a placeholder
matches a shape the filler accepts (run_close.SHAPES plus the identifier shapes of r131_review_text.py); and — when the two
facts files are given — every {r.PATH} and {a.PATH} resolves to a scalar in them (the same path rule as the filler: at most
two segments, each optionally indexed). {c.PATH} is listed for the closing (r131.py provides it under the lock).
Usage:
  r131m_texts_make.py <tmp dir> placeholders <review facts json> <ra32 facts json>   list + resolve every placeholder
  r131m_texts_make.py <tmp dir> check                                               all checks, prints the texts (writes nothing)
  r131m_texts_make.py <tmp dir> write                                               all checks, writes tmp/r131-texts.json (refuses to overwrite)
"""
import json
import re
import sys
from pathlib import Path

T = Path(sys.argv[1])
MODE = sys.argv[2] if len(sys.argv) > 2 else "check"
sys.path.insert(0, str(T))
import run_close  # noqa: E402  (SHAPES of the lint)

SHAPES = run_close.SHAPES + [r"\b(?:SAA|AGY|MKT|WF|XD|SOW)-\d+\b", r"\bG-\d+\b", r"lần thứ \d+", r"[Rr]à \d+", r"`[A-Za-z_./\\-]*\d+[A-Za-z_./\\-]*`"]
MAP = {}  # name -> placeholder text (only for markers still waiting for a key)
TITLES = ["Giá trị đã tạo.", "Thời gian.", "Vấn đề lặp lại.", "Quá phức tạp.", "Đào sâu một trường hợp.", "Chức năng quan trọng đang bị bỏ.",
          "Test chỉ chứng minh fixture.", "Đơn giản hóa.", "Chuyển trọng tâm.", "Đổi cách làm từ lượt này."]
MARKER = re.compile(r"@@((?:[ca]:)?[A-Za-z0-9_]+)@@")
# the filler's grammar: {r.PATH} / {a.PATH} with at most two segments, each optionally indexed; the bare {AT} {DAY} {START}; the
# closing's own {c.name}
PLACE = re.compile(r"\{([ra])\.([A-Za-z_][A-Za-z0-9_-]*(?:\[-?\d+\])?(?:\.[A-Za-z_][A-Za-z0-9_-]*(?:\[-?\d+\])?)*)\}|\{(AT|DAY|START|c\.[A-Za-z_][A-Za-z0-9_]*)\}")
BACKTICK = re.compile(r"`[^`]*`")


def map_text(text):
    def sub(m):
        name = m.group(1)
        assert name in MAP, f"a marker is not mapped: @@{name}@@ (request the key or map it)"
        return MAP[name]
    return MARKER.sub(sub, text)


def outside_spans(text):
    """The text without its backtick spans and without its placeholders (digits there are filled facts or path indexes)."""
    return BACKTICK.sub("`»`", PLACE.sub("{}", text))


def resolve(facts, path):
    """The filler's path rule, repeated here for the check."""
    cur = facts
    for part in path.split("."):
        m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_-]*)(?:\[(-?\d+)\])?", part)
        if not m or not isinstance(cur, dict) or m.group(1) not in cur:
            return None
        cur = cur[m.group(1)]
        if m.group(2) is not None:
            if not isinstance(cur, list):
                return None
            i = int(m.group(2))
            i += len(cur) if i < 0 else 0
            if not 0 <= i < len(cur):
                return None
            cur = cur[i]
    return cur if not isinstance(cur, (dict, list)) and cur is not None else None


def shape_ok(line):
    return [line[max(0, m.start() - 24):m.end() + 12] for m in run_close.NUMBER.finditer(line)
            if not any(re.search(shape, line[max(0, m.start() - 24):m.end() + 12]) for shape in SHAPES)]


d1 = json.loads((T / "r131m-texts-draft.json").read_text(encoding="utf-8"))
d2 = json.loads((T / "r131m-texts-draft-2.json").read_text(encoding="utf-8"))
d3 = json.loads((T / "r131m-texts-draft-3.json").read_text(encoding="utf-8"))
out = {"review16": {"heading": map_text(d1["review16"]["heading"]), "scope": map_text(d1["review16"]["scope"]), "points": [map_text(p) for p in d1["review16"]["points"]]},
       "ra32_4": map_text(d1["ra32_4"]), "journal": map_text(d2["journal"]), "checkpoint_notes": map_text(d2["checkpoint_notes"]),
       "journal_noitem": map_text(d3["journal_noitem"]), "checkpoint_notes_noitem": map_text(d3["checkpoint_notes_noitem"])}
NAMES = ["heading", "scope", *[f"point {i}" for i in range(1, 11)], "ra32_4", "journal", "checkpoint_notes", "journal_noitem", "checkpoint_notes_noitem"]
TEXTS = [out["review16"]["heading"], out["review16"]["scope"], *out["review16"]["points"], out["ra32_4"], out["journal"], out["checkpoint_notes"],
         out["journal_noitem"], out["checkpoint_notes_noitem"]]
if MODE == "placeholders":
    seen, unresolved, ckeys = {}, [], {}
    for name, t in zip(NAMES, TEXTS):
        for m in PLACE.finditer(t):
            seen[m.group(0)] = seen.get(m.group(0), 0) + 1
    if len(sys.argv) > 4:
        FR, FA = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")), json.loads(Path(sys.argv[4]).read_text(encoding="utf-8"))
        for ph in sorted(seen):
            m = PLACE.fullmatch(ph)
            if m.group(1) and resolve(FR if m.group(1) == "r" else FA, m.group(2)) is None:
                unresolved.append(ph)
    for ph in sorted(seen):
        m = PLACE.fullmatch(ph)
        if m.group(3) and m.group(3).startswith("c."):
            ckeys[m.group(3)] = True
        if m.group(1) and len(sys.argv) > 4:
            v = resolve(FR if m.group(1) == "r" else FA, m.group(2))
            print(f"  {ph:48s} x{seen[ph]}  -> {json.dumps(v, ensure_ascii=False)[:60] if v is not None else 'UNRESOLVED'}")
    print(f"{len(seen)} different placeholders in {len(TEXTS)} texts; unresolved: {len(unresolved)} {unresolved}")
    print(f"closing keys ({len(ckeys)}): {' '.join(sorted(ckeys))}")
    raise SystemExit(1 if unresolved else 0)

problems = []
for name, t in zip(NAMES, TEXTS):
    if "@@" in t:
        problems.append((name, "a marker is left: " + t[max(0, t.find("@@") - 30):t.find("@@") + 30]))
    if "  " in t:
        problems.append((name, "double space"))
    if "\n" in t:
        problems.append((name, "a line break"))
    if name.startswith(("journal", "checkpoint_notes")) and "|" in t:
        problems.append((name, "a pipe in a single-cell text"))
    for bad in shape_ok(outside_spans(t)):
        problems.append((name, "digit outside backticks and shapes: …" + bad + "…"))
assert len(out["review16"]["points"]) == 10
for i, (p, title) in enumerate(zip(out["review16"]["points"], TITLES), 1):
    if not p.startswith(f"{i}. **{title}** "):
        problems.append((f"point {i}", "title differs from review 15: " + p[:60]))
for name, why in problems:
    print(f"PROBLEM in {name}: {why}")
if MODE == "check":
    print(f"RESULT: {len(problems)} problem(s)" + ("" if problems else "; nothing written"))
    for name, t in zip(NAMES, TEXTS):
        print(f"--- {name} ({len(t)} chars, {len(PLACE.findall(t))} placeholders)")
        print(t)
    raise SystemExit(1 if problems else 0)
if MODE == "write":
    assert not problems, problems
    target = T / "r131-texts.json"
    assert not target.exists(), f"{target} exists: remove it by hand after re-reading what changed"
    target.write_text(json.dumps({k: v for k, v in out.items() if not k.startswith("_")}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"written {target} ({target.stat().st_size} bytes)")
    raise SystemExit(0)
raise SystemExit("unknown mode")
