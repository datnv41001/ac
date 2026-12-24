"""Run 116: three repairs of the development records that the full read of the ledger of this run asked for (tmp/r116-ledger-read.txt).
Each one is proved by its own assertions on the real rows; nothing is typed from memory — the clauses come from the row itself.
  dedupe_checkpoint(c)  the checkpoint paragraph had collected standing clauses twice (the reader found four sentences twice, an
                        orphan marker «(4) quy tắc giữ nguyên:» and two more repeated sentences): every clause of at least 40
                        characters that stands more than once loses its later occurrences; the orphan marker loses its number.
  repair_m3(c)          section 9 still said «Sau M2: M3 … Ghi tiêu chí vào đây trước khi bắt đầu.» although the criteria were
                        written below it and M3 closed; the sentence gains what the two lines below it already state.
  erratum_review14(c)   review 8 no. 14 wrote «dài nhất 78 (lượt 109)»; run 113 held the lock 78 minutes too (the review's own
                        facts file holds both), so an erratum row of the journal says both runs tie.
Standalone proof (dry, nothing written): r116_fixes.py <repo at 462654e> <W>"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path


def dedupe_checkpoint(c):
    i = c._line("**Checkpoint cho lượt kế")
    row = c.rows[i]
    clauses = re.split(r"(?<=[.;])", row)
    assert "".join(clauses) == row, "the clause split must rebuild the paragraph"
    seen, keep, removed = set(), [], []
    for clause in clauses:
        key = clause.strip(" .;")
        if len(key) >= 40 and key in seen:
            removed.append(clause)
            continue
        seen.add(key)
        keep.append(clause)
    new = "".join(keep)
    assert "  " not in new, "a removed clause takes its leading space with it, so no double space can appear"
    # the sentence «`AD-60` đóng … ở lượt 114.» without its date repeated the fuller sentence of the first part
    short = "`AD-60` đóng ở mức L3 trong lab ở lượt 114."
    short_removed = 0
    if new.count(short) == 1 and new.count("`AD-60` đóng ở mức L3 trong lab ở lượt 114 (") == 1:
        assert new.count(" " + short) == 1
        new = new.replace(" " + short, "", 1)
        short_removed = 1
    markers = new.count("(4) quy tắc giữ nguyên:")
    new = new.replace("(4) quy tắc giữ nguyên:", "Quy tắc giữ nguyên:")
    assert new != row and "  " not in new, (len(row), len(new))
    keys_after = [part.strip(" .;") for part in re.split(r"(?<=[.;])", new)]
    for clause in removed:
        assert keys_after.count(clause.strip(" .;")) == 1, clause[:60]  # the first occurrence stays, and only it
    assert len(row) - len(new) == sum(len(x) for x in removed) + short_removed * (len(short) + 1) + 4 * markers, (len(row), len(new))
    c.rows[i] = new
    return c.fact(dupes_removed=len(removed) + short_removed, orphan_markers=markers, checkpoint_before=len(row), checkpoint_after=len(new))


def repair_m3(c):
    c.swap("Sau M2: M3 · bảo mật bắt buộc", "Ghi tiêu chí vào đây trước khi bắt đầu.",
           "Ghi tiêu chí vào đây trước khi bắt đầu — đã ghi ở đoạn ngay dưới đây (lượt 00:22 ngày 12/12/2026); M3 chốt lúc 01:00 ngày 13/12/2026 (đoạn «M3 chốt» ở dưới).")


def erratum_review14(c, facts_path, day, at):
    """The erratum row goes on top of the journal (the library inserts above); `day` is YYYY-MM-DD and `at` HH:MM of the write."""
    facts = json.loads(Path(facts_path).read_text(encoding="utf-8"))
    holds = facts["hold_minutes"]
    longest = sorted(k for k, v in holds.items() if v == facts["minutes_longest"])
    assert longest == ["AD-60p", "AD-60t"] and facts["minutes_total"] == 299 and facts["mean"] == 37, (longest, facts["minutes_total"], facts["mean"])
    f = c.fact(ride1=holds["AD-60p"], ride2=holds["AD-60t"], total=facts["minutes_total"], mean=facts["mean"], runs=[109, 113], review=[14, 115, 116])
    assert f["ride1"] == f["ride2"] == 78, f
    c.journal(f"| {day}, {at} (dòng đính chính ghi kèm sổ của lượt {f['review'][2]}) | AD-59 (đính chính một câu của review 8 lần thứ {f['review'][0]} ở phần A và của dòng lượt {f['review'][1]} ngay dưới đây) | "
              f"Review {f['review'][0]} viết «dài nhất 78 (lượt {f['runs'][0]})»; lượt {f['runs'][1]} cũng giữ khóa {f['ride2']} phút, nên hai lượt bằng nhau (lượt {f['runs'][0]} và lượt {f['runs'][1]}); "
              f"tổng {f['total']} phút, trung bình {f['mean']} và mọi số khác của review không đổi — tệp số liệu của review đã có cả hai dòng (`hold_minutes`). "
              f"Bản đọc trọn sổ của lượt {f['review'][2]} tìm ra; không sửa dòng đã commit của lưu trữ. | — | — | — |")


if __name__ == "__main__":
    repo, W = Path(sys.argv[1]), Path(sys.argv[2])
    sys.path.insert(0, str(W / "tmp"))
    import run_close
    from run_close import Closing
    c = Closing(repo, W, True, "r116fx")
    trust = next(row for row in c.rows if row.startswith("**Checkpoint cho lượt kế"))
    c.trusted.update(m.group(0).replace(" ", "") for m in run_close.NUMBER.finditer(trust))
    print("dedupe:", dedupe_checkpoint(c))
    print("m3:", repair_m3(c))
    erratum_review14(c, W / "evidence" / "AD-60" / "review14-facts.json", datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%H:%M"))
    print(c.write())
