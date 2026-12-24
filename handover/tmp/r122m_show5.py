# r122m_show5.py — run 122 (main session): print for proofreading, from the ledger of a rehearsal clone, the passages the
# second patch changed: the whole «Lịch» row, the journal row, the sentence with «Giữa lượt» of «Lượt trước», the passage
# around «cả nhóm tệp phép thử» of the AD-59 row and of «Kế tiếp», the tail of field 11 from «Bổ sung ở lượt 122», and the
# six counters. Usage: r122m_show5.py <clone> <out>
import pathlib
import re
import sys

CLONE, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
lines = (CLONE / "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
archive = (CLONE / "docs/AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
out = []


def row(prefix):
    hits = [line for line in lines if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def arow(prefix):
    hits = [line for line in archive if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def around(text, needle, before=160, after=260):
    assert text.count(needle) == 1, (needle, text.count(needle))
    i = text.index(needle)
    return text[max(0, i - before): i + after]


out.append("##### «Lịch»\n" + row("| Lịch |"))
out.append("##### journal row (archive)\n" + arow("| 2026-12-16, 10:31 đến"))
prev = row("| Lượt trước |")
out.append("##### «Lượt trước»: the sentence on the runs without a lock\n" + (around(prev, "Giữa lượt 121") if "Giữa lượt 121" in prev else "(none)"))
out.append("##### AD-59 row (section 7): passage\n" + around(row("| AD-59 |"), "cả nhóm tệp phép thử", 420, 200))
ke = [line for line in lines if line.startswith("| Kế tiếp |")]
assert len(ke) == 1
out.append("##### «Kế tiếp»: tail\n" + ke[0][-760:])
f11s = [line for line in lines if line.startswith("| 11. Test requirements |") and "Bổ sung ở lượt 122" in line]
assert len(f11s) == 1, len(f11s)  # the active sheet of AD-59 (closed sheets of part E carry the same heading without this run's sentence)
f11 = f11s[0]
out.append("##### field 11: tail\n" + f11[f11.index("Bổ sung ở lượt 122"):])
out.append("##### counters\n" + "\n".join(row(f"| {label} |")[:150] for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")))
# the review targets must stand unchanged in all three places
REVIEW_AT = re.compile(r"lần thứ 15 mở ở đầu lượt (\d+)")
RA_AT = re.compile(r"lần kế ở đầu lượt (\d+)")
RA_AT_CP = re.compile(r"lần thứ tư\) ở đầu lượt (\d+)")
for name, text in (("Lịch", row("| Lịch |")), ("Việc kế", row("| Việc kế |")), ("checkpoint", [l for l in lines if l.startswith("**Checkpoint cho lượt kế")][0])):
    review_at, ra_at = REVIEW_AT.findall(text), (RA_AT.findall(text) or RA_AT_CP.findall(text))
    out.append(f"targets in {name}: review {review_at} rà 32 {ra_at}" + ("  (as before the run: 123 and 131)" if review_at == ["123"] and ra_at == ["131"] else "  (CHANGED)"))
OUT.write_text("\n\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(f"written {OUT.name}: {len(out)} passages, {sum(len(p) for p in out)} chars")
