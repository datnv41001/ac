"""Run 129 (main session): the ONE fault of a red-path rehearsal of part DOC, planted only inside the own temporary workspace
tmp/r129m-own-w (the real repository, the real logs and the real document clone tmp/r129-clone are never touched).
  field10 <own W posix>                       one progress char of the FIRST journey of tests/browser_billing.py in the placeholder
                                              journeys arm log of the workspace is turned from «.» to «F» (the id is read from the real
                                              collect list tmp/r128-journey-collected.txt the same way the setup pairs it)
  doc <private copy of docs/IMPLEMENTATION_STATUS.md>   the bold head of the SAA-05 paragraph calls AD-59 open again (edit D4 undone);
                                              the path must sit under r129m-own-w/docsrc/
Usage: r129m_own_tamper.py field10|doc ..."""
import sys
from pathlib import Path

mode = sys.argv[1]
if mode == "field10":
    W = Path(sys.argv[2])
    assert W.name == "r129m-own-w" and W.parent.name == "tmp", W
    ids = [l.strip().replace("\\", "/") for l in (Path(sys.argv[0]).parent / "r128-journey-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n")
           if "::" in l and l.strip().startswith("tests/")]
    assert len(ids) == 60, len(ids)
    index = next(i for i, t in enumerate(ids) if t.startswith("tests/browser_billing.py::"))
    log = W / "logs" / "AD-59n-journeys-lab-1.log"
    lines = log.read_text(encoding="utf-8").split("\n")
    prog_lines = [i for i, l in enumerate(lines) if l and set(l) <= set(".Fs")]
    prog = "".join(lines[i] for i in prog_lines)
    assert len(prog) == 60 and prog[index] == ".", (len(prog), prog[index])
    k = next(n for n, i in enumerate(prog_lines) if sum(len(lines[j]) for j in prog_lines[:n + 1]) > index)
    offset = index - sum(len(lines[j]) for j in prog_lines[:k])
    lines[prog_lines[k]] = lines[prog_lines[k]][:offset] + "F" + lines[prog_lines[k]][offset + 1:]
    new = "".join(lines[i] for i in prog_lines)
    assert len(new) == 60 and new[index] == "F" and new.count("F") == prog.count("F") + 1
    log.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"tampered the workspace arm log: progress char {index} (id {ids[index]}) turned from «.» to «F»")
elif mode == "doc":
    p = Path(sys.argv[2])
    assert p.parts[-4:] == ("r129m-own-w", "docsrc", "docs", "IMPLEMENTATION_STATUS.md"), p
    raw = p.read_bytes()
    old = "mục `AD-59` đóng ở mức L3 trong lab (ngày 18/12/2026).**".encode("utf-8")
    new = "mục `AD-59` đang làm, chưa đóng.**".encode("utf-8")
    assert raw.count(old) == 1, raw.count(old)
    p.write_bytes(raw.replace(old, new))
    print("tampered the private copy of docs/IMPLEMENTATION_STATUS.md: the bold head of the SAA-05 paragraph calls AD-59 open again")
else:
    raise SystemExit("mode field10 or doc")
