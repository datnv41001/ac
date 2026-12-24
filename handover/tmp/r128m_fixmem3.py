"""Run 128 (main session): fixes of tmp/r128m_memory_patch.py after the first rehearsal on a copy (exact replacements, counts asserted):
the literal `{PG['skipped']}` of a non-f segment, an unbalanced parenthesis of the journeys verdict, the verdict repeated in «Limits»,
the attribution of the rehearsals, the numbers of the previous measurement typed by hand (now parsed from the committed row),
thousands separators of the token counts. The first fixer (r128m_fixmem.py) stopped before writing on a wrong needle; this one is
complete. Usage: r128m_fixmem3.py <tmp dir>"""
import sys
from pathlib import Path

p = Path(sys.argv[1]) / "r128m_memory_patch.py"
text = p.read_text(encoding="utf-8")
PREV_OLD = "The measurement before: run 113 on 15/12 — 1229 passed, 3 failed, 6 skipped (3843,49 s)."
PREV_NEW = "The measurement before: {PREVTXT}."
REGEX_LINE = r'''_pm = re.search(r"Trước đó, chạy ở lượt (\d\d:\d\d) đến (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) đạt, (\d+) lỗi, (\d+) bỏ qua, (\d+) xfail, (\d+) subtest đạt \(([\d,]+) s theo pytest, (\d+) s theo đồng hồ", _row)'''
INSERT = ('# the previous measurement, parsed from the committed row (never typed)\n'
          '_row = next(r for r in git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\\r\\n", "\\n").split("\\n") if r.startswith("| Bộ đầy đủ có PostgreSQL |"))\n'
          + REGEX_LINE + '\n'
          'assert _pm and _pm.group(4) == "ec7f755", _pm and _pm.groups()\n'
          'PREVTXT = (f"run 113 on {_pm.group(3).split(\'/\')[1]}/{_pm.group(3).split(\'/\')[0]} (tree `{_pm.group(4)}`) — {_pm.group(5)} passed, {_pm.group(6)} failed, {_pm.group(7)} skipped, "\n'
          '           f"{_pm.group(9)} subtests ({_pm.group(10)} s by pytest)")\n'
          '\n'
          '\n'
          'def n(value):  # thousands separated by spaces, the ledger\'s way\n'
          '    return f"{int(value):,}".replace(",", " ")\n'
          '\n'
          '# the journeys that were red already in run 113')
PAIRS = [
    ("""+ "), {PG['skipped']} skipped"
              if not NEW""", """+ f"), {PG['skipped']} skipped"
              if not NEW"""),
    ("""    J_VERDICT = (f"{J['passed']} passed, {J['skipped']} skipped, {J['failed']} failed — all contrast audits of the shared accessibility helper in journeys of OTHER "
                 f"modules: {len(J_OLD_RED)} red already in run 113 ({NAMES(J_OLD_RED)}; the other {3 - len(J_OLD_RED)} of those three passed this time)"
                 + (f" and {len(J_NEW)} NEW since run 113 ({NAMES(J_NEW)})" if J_NEW else "") + ")")""",
     """    J_VERDICT = f"{J['passed']} passed, {J['skipped']} skipped, {J['failed']} failed ({J_LIMIT})\""""),
    ("""if J["failed"] == 0:
    J_VERDICT = f"{J['passed']} passed, {J['skipped']} skipped, 0 failed\"""",
     """J_LIMIT = (f"all contrast audits of the shared accessibility helper in journeys of OTHER modules: {len(J_OLD_RED)} red already in run 113 "
           f"({NAMES(J_OLD_RED)}; the other {3 - len(J_OLD_RED)} of those three passed this time)"
           + (f" and {len(J_NEW)} NEW since run 113 ({NAMES(J_NEW)})" if J_NEW else "") + ")") if J["failed"] and J["audit_red"] == J["failed"] else \\
          f"{J['audit_red']} contrast audits; " + NAMES(J["failed_ids"])
if J["failed"] == 0:
    J_VERDICT = f"{J['passed']} passed, {J['skipped']} skipped, 0 failed\""""),
    ("""the contrast audits of other modules' journeys: {J_VERDICT}; the new one {NAMES(J_NEW)} is red""",
     """the contrast audits of other modules' journeys: {J_LIMIT}; the new one {NAMES(J_NEW)} is red"""),
    ("""the records agent in two passes with {REH} rehearsals on its own clones; then the main session read every tool line by line, found five faults and rehearsed the chain again in three variants)""",
     """the records agent in two passes); {REH} rehearsal attempts of the records chain in all on fresh clones (the agent's, then the main session's after it had read every tool line by line, found five faults and run three variants))"""),
    (PREV_OLD, PREV_NEW),
    ("# the journeys that were red already in run 113", INSERT),
    ("""the ledger reader {U['READER_TOKENS']} tokens / {U['READER_REQUESTS']} model requests / {U['READER_TOOL_USES']} tool uses; the facts agent {U['FACTS_TOKENS']} tokens / {U['FACTS_REQUESTS']} model requests / {U['FACTS_TOOL_USES']} tool uses; the records agent {U['RECORDS_TOKENS']} tokens / {REC_REQ} model requests / {REC_TOOLS} tool uses""",
     """the ledger reader {n(U['READER_TOKENS'])} tokens / {U['READER_REQUESTS']} model requests / {U['READER_TOOL_USES']} tool uses; the facts agent {n(U['FACTS_TOKENS'])} tokens / {U['FACTS_REQUESTS']} model requests / {U['FACTS_TOOL_USES']} tool uses; the records agent {n(U['RECORDS_TOKENS'])} tokens / {REC_REQ} model requests / {REC_TOOLS} tool uses"""),
    ("""subagents together {U['SUBAGENT_TOKENS']} tokens / {U['SUBAGENT_REQUESTS']} model requests / {U['SUBAGENT_TOOL_USES']} tool uses; the main session {U['MAIN_TOKENS']} tokens over""",
     """subagents together {n(U['SUBAGENT_TOKENS'])} tokens / {U['SUBAGENT_REQUESTS']} model requests / {U['SUBAGENT_TOOL_USES']} tool uses; the main session {n(U['MAIN_TOKENS'])} tokens over"""),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (old[:70], text.count(old))
    text = text.replace(old, new)
p.write_text(text, encoding="utf-8", newline="\n")
print("memory patch fixed:", len(PAIRS), "replacement(s)")
