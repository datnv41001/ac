"""Run 131 (main session): the faults of the own red rehearsal, each written into the rehearsal workspace only.
  mutresult    the mutation log says «5 of 6» (one mutant survived): the facts step of part C must refuse before the dry run
  nomutlines   the mutation log keeps «RESULT: 6 of 6» but carries NO «mutation N: … KILLED» line (the shape of the typed
               placeholder of the records agent): the facts step must refuse (regression of finding C1)
  protected    the WORKSPACE copy of r131.py is patched so that the closing tool ITSELF appends a sentence to the first row
               of the protected ledger section 3: the write happens, the guard must refuse BEFORE the records commit
Usage: r131m_rehearse_tamper.py <workspace W> <mutresult|nomutlines|protected>"""
import sys
from pathlib import Path

WS, CASE = Path(sys.argv[1]), sys.argv[2]
if CASE in ("mutresult", "nomutlines"):
    p = WS / "logs" / "AD-61b-mut-lab-1.log"
    lines = p.read_text(encoding="utf-8").split("\n")
    if CASE == "mutresult":
        text = "\n".join(lines)
        assert text.count("RESULT: 6 of 6 mutations killed") == 1
        text = text.replace("RESULT: 6 of 6 mutations killed", "RESULT: 5 of 6 mutations killed")
        p.write_text(text, encoding="utf-8", newline="")
        print("fault written: the mutation log says 5 of 6")
    else:
        out, skip = [], False
        for ln in lines:
            if ln.startswith("mutation "):
                skip = True
                continue
            if skip and ln.startswith("   "):
                continue
            skip = False
            out.append(ln)
        assert not any(x.startswith("mutation ") for x in out) and any("RESULT: 6 of 6 mutations killed" in x for x in out)
        p.write_text("\n".join(out), encoding="utf-8", newline="")
        print(f"fault written: every «mutation N:» line removed ({len(lines) - len(out)} lines), RESULT still 6 of 6")
elif CASE == "protected":
    p = WS / "tmp" / "r131.py"
    text = p.read_text(encoding="utf-8")
    anchor = 'print("GUARD", RUN, NEW_COUNTERS[1]'
    assert text.count(anchor) == 1
    snippet = "\n".join([
        '_i3 = next(i for i, r in enumerate(c.rows) if r.startswith("## 3. "))',
        '_j3 = next(j for j in range(_i3 + 1, len(c.rows)) if c.rows[j].startswith("## "))',
        '_k3 = max(k for k in range(_i3 + 1, _j3) if c.rows[k].strip())  # the last non-empty line INSIDE section 3 (section 3 has no table: an earlier attempt hit the header row of the section-7 table, which is not protected)',
        'print("RED-FAULT: section 3 spans rows", _i3, "to", _j3, "; last non-empty row", _k3, repr(c.rows[_k3][:50]))',
        'c.rows[_k3] = c.rows[_k3].rstrip() + " (câu sửa bất hợp pháp của đường đỏ chính)"',
        'print("RED-FAULT: the closing tool itself changed protected row", _k3)',
        ""]) + "\n"
    text = text.replace(anchor, snippet + anchor)
    p.write_text(text, encoding="utf-8", newline="")
    print("fault armed: the workspace copy of r131.py appends a sentence to the first table row of protected section 3")
else:
    raise SystemExit("CASE WRONG")
