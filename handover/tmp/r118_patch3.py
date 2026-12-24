"""Run 118: second patch of the records agent's tools, after it was stopped (applied by the main session).
(a) r118.py: the number of wrapped lines the reader read comes from the reader's report in evidence («READ N LINES: yes»), not
    from a file of tmp; the «Lượt trước» row says that the closing script was written by an agent that was stopped before its
    rehearsal ended (no usage totals exist for it) and that the main session reviewed, patched and rehearsed it.
(b) r118_messages.py: the same fact in the body of the records commit message.
(c) r118_rehearse_setup.py: the reader's report is copied into the rehearsal workspace's evidence folder.
Usage: r118_patch3.py <W/tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
PAIRS = {
    "r118.py": [
        ('READLINES = c.fact(read_lines=len((W / "tmp" / "r118-ledger-w.txt").read_text(encoding="utf-8").splitlines()))["read_lines"]',
         'REPORT = W / "evidence" / "AD-59" / "agent-118-read.txt"  # the reader\'s report, saved verbatim\n'
         'READLINES = c.fact(read_lines=int(re.search(r"^READ (\\d+) LINES: yes$", REPORT.read_text(encoding="utf-8"), re.M).group(1)))["read_lines"]'),
        ('''if RECORDER:
    AGENTS_TEXT += f"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); "
''',
         '''if RECORDER:
    AGENTS_TEXT += f"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += "script chốt của lượt do một tác tử viết trên bản sao và bị dừng trước khi xong tập dượt (tệp sử dụng của nó không có số token vì bị dừng giữa chừng); phiên chính đọc script đó, vá và tập dượt lại trước khi lấy khóa; "
'''),
    ],
    "r118_messages.py": [
        ('if F["mode"] == "finished":\n    D = F["default"]',
         'if not A.get("records"):\n    agents_body = agents_body + ("The closing script was written by an agent on a scratch copy and stopped before its rehearsal ended (its usage file has no totals); "\n'
         '                                "the main session reviewed, patched and rehearsed that script before the lock. ")\n'
         'if F["mode"] == "finished":\n    D = F["default"]'),
    ],
    "r118_rehearse_setup.py": [
        ('out.append("placeholder lab/mutate logs and per-mutant logs+traces written;',
         '(WS / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)\n'
         'shutil.copyfile(SRC.parent / "evidence" / "AD-59" / "agent-118-read.txt", WS / "evidence" / "AD-59" / "agent-118-read.txt")  # the reader\'s report for READNOTE\n'
         'out.append("placeholder lab/mutate logs and per-mutant logs+traces written;'),
    ],
}
for name, pairs in PAIRS.items():
    path = T / name
    text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        old = old.replace("\r\n", "\n")
        new = new.replace("\r\n", "\n")
        assert text.count(old) == 1, (name, text.count(old), old[:70])
        text = text.replace(old, new)
    compile(text, name, "exec")
    path.write_bytes(text.encode("utf-8"))
    print(f"{name}: {len(pairs)} replacements")
