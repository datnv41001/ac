"""Run 131 (main session, post-release): repair of the records agent's spot-check tool tmp/r131_spotcheck.py — it was written
against documents its author never saw written. Measured faults (own rehearsal, 16:09–16:22):
  S1  `arc_lines.index(REVIEW_ANCHOR)` looks a PREFIX up with list.index (ValueError on the real document) -> a startswith search;
  S2  the seed block stands TWICE (every fault was applied twice);
  S3  seed 7 wrote its fault into the mutation log of the workspace BEFORE judging «plantable» (so it always refused) and NEVER
      restored the file: on the real workspace that would corrupt logs/AD-61b-mut-lab-1.log -> judged on the original first,
      the original bytes put back at exit (atexit), the hash is compared by the caller after the seeds;
  S4  seed 3: the anchor says «ghi ở lượt» while the fourth block says «ghi lúc <time>» -> «… lần thứ tư; ghi»;
  S5  seed 4: the phrase «lần thứ 17 mở ở đầu lượt 139» stands in «Việc kế» (the checkpoint carries the texts of the main session);
  S6  the section-9 check expected newest-first order; the blocks stand in chronological order, the fourth right after the third.
Usage: r131m_fix_spotcheck.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131_spotcheck.py"
text = path.read_text(encoding="utf-8")

# ---- S2 + S3: one seed block, judged on the originals
start_mark = "if SEED:\n    assert SEED in MUTATIONS, SEED\n"
end_mark = "else:\n    led_lines, arc_lines = LED_LINES, ARC_LINES\n"
start = text.index(start_mark)
first_end = text.index(end_mark, start) + len(end_mark)
j = first_end
while text[j] in " \n":
    j += 1
assert text[j:j + len(start_mark)] == start_mark, "the second seed block is not where the rehearsal showed it"
second_end = text.index(end_mark, first_end) + len(end_mark)
old_block = text[start:second_end]
assert old_block.count('"7": lambda: HI and') == 2 and old_block.count("MUTLOGF.write_text") == 2, "unexpected seed block"
NEW_BLOCK = '''if SEED:
    assert SEED in MUTATIONS, SEED
    planted = {"1": lambda: COUNTER_LINE == "| Lượt đã lấy khóa, tính dồn | 131 | Không |",
               "2": lambda: sum(1 for r in ARC_LINES if r.startswith(REVIEW_ANCHOR)) == 1,
               "3": lambda: sum(1 for r in led.split("\\n") if r.startswith(RA32_ANCHOR)) == 1,
               "4": lambda: f"lần thứ 17 mở ở đầu lượt {NEXT_RR}" in VK_LINE,
               "5": lambda: HI and f"{facts['item']['floor']['collected']} phép thử thu thập" in FLOOR_LINE,
               "6": lambda: HI and sum(1 for r in mat.split("\\n") if r.startswith(f"| {RUN} | `")) == 3,
               "7": lambda: HI and f"RESULT: {facts['item']['mutations']['killed']} of {facts['item']['mutations']['total']} mutations killed" in log(facts["item"]["mutations"]["log"]),
               "8": lambda: RA32_NOTE_LINE.endswith("Chỉ sau một lần rà 32; review 8 không đổi số này |"),
               "9": lambda: not HI and FLOOR_LINE == row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\\n"), "| Sàn test |"),
               "10": lambda: cells(row(ARC_LINES, JOURNAL_ANCHOR)) == 6,
               "11": lambda: SCOPE_ANCHOR in next(r for r in ARC_LINES if r.startswith("Phạm vi:") and SCOPE_ANCHOR in r),
               "12": lambda: HI and CODE in KE_LINE}[str(SEED)]()  # judged on the ORIGINAL texts and logs, before the fault is planted
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    if SEED == 7:
        # the fault goes into the mutation LOG of the workspace: the original bytes are put back when the tool ends, whatever it prints
        MUTLOGF = W / "logs" / facts["item"]["mutations"]["log"]
        ORIGINAL = MUTLOGF.read_bytes()
        atexit.register(lambda: MUTLOGF.write_bytes(ORIGINAL))
        MUTLOGF.write_text(log(facts["item"]["mutations"]["log"]).replace(
            f"RESULT: {facts['item']['mutations']['killed']} of {facts['item']['mutations']['total']} mutations killed",
            f"RESULT: {facts['item']['mutations']['killed'] - 1} of {facts['item']['mutations']['total']} mutations killed", 1), encoding="utf-8")
    else:
        led, arc = MUTATIONS[SEED](led, arc)  # once
    led_lines, arc_lines = led.split("\\n"), arc.split("\\n")
else:
    led_lines, arc_lines = LED_LINES, ARC_LINES
'''
text = text[:start] + NEW_BLOCK + text[second_end:]

EDITS = [
    ("\nimport json\n", "\nimport atexit\nimport json\n"),
    ('RA32_ANCHOR = "**Rà 32 (lần thứ tư; ghi ở lượt"', 'RA32_ANCHOR = "**Rà 32 (lần thứ tư; ghi"'),
    ('KE_LINE = row(LED_LINES, "| Kế tiếp |")\n', 'KE_LINE = row(LED_LINES, "| Kế tiếp |")\nVK_LINE = row(LED_LINES, "| Việc kế |")\n'),
    ('CP_LINE.replace(f"lần thứ 17 mở ở đầu lượt {NEXT_RR}", f"lần thứ 17 mở ở đầu lượt {NEXT_RR + 1}", 1) if r == CP_LINE else r',
     'VK_LINE.replace(f"lần thứ 17 mở ở đầu lượt {NEXT_RR}", f"lần thứ 17 mở ở đầu lượt {NEXT_RR + 1}", 1) if r == VK_LINE else r'),
    ('sec9[0].startswith("**Rà 32 (lần thứ tư") and sec9[1].startswith("**Rà 32 (lần thứ ba")\n'
     '          and led_lines[led_lines.index(row(led_lines, "**Rà 32 (lần thứ ba")) + 1] == "")',
     'len(sec9) == 4 and sec9[0].startswith("**Rà 32 (ghi ở lượt ") and sec9[1].startswith("**Rà 32 (lần thứ hai") and sec9[2].startswith("**Rà 32 (lần thứ ba")\n'
     '          and sec9[3].startswith("**Rà 32 (lần thứ tư") and led_lines[led_lines.index(row(led_lines, "**Rà 32 (lần thứ ba")) + 1] == ""\n'
     '          and led_lines[led_lines.index(row(led_lines, "**Rà 32 (lần thứ ba")) + 2].startswith("**Rà 32 (lần thứ tư"))  # chronological order: the fourth block right after the third'),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert text.count(old) == 1, (n, text.count(old), old[:70])
    text = text.replace(old, new)
n_index = text.count("arc_lines.index(REVIEW_ANCHOR)")
assert n_index >= 1, n_index
text = text.replace("arc_lines.index(REVIEW_ANCHOR)", "next(i for i, r in enumerate(arc_lines) if r.startswith(REVIEW_ANCHOR))")
ast.parse(text)
path.write_text(text, encoding="utf-8", newline="\n")
print(f"r131_spotcheck.py repaired: seed block once ({len(old_block.splitlines())} -> {len(NEW_BLOCK.splitlines())} lines), 5 prefix lookups, anchors, section-9 order; {len(text.splitlines())} lines")
