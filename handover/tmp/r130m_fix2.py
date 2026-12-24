"""Run 130 (main session): the two precision points found by the SECOND full reading of the final records tools, applied by exact
match (each old string must be found EXACTLY ONCE; nothing else changes). Idempotent.
  F21  tests/agency_fixtures.py holds no raw_sqlstate / raw_update: both are defined per test FILE (raw_sqlstate in six test
       files of the influence and billing families, raw_update only in tests/test_influence_execution.py; git grep at 7dbd3be).
       Field 4 of the sheet now says where they are, and r130.py pins it by command.
  F22  «dòng 3, dòng 8» of the matrix meant the matrix ROWS numbered 3 and 8 (file lines 13 and 19); file line 3 is the intro
       paragraph and file line 8 is blank. The archive source row and the journal row now say both.
Usage: r130m_fix2.py"""
from pathlib import Path

T = Path(__file__).resolve().parent

FIXES = {
    "r130_sheet.py": [
        ("`tests/test_body_identifier_inventory.py` (bảng kiểm kê ghim). |",
         "`tests/test_body_identifier_inventory.py` (bảng kiểm kê ghim); trợ giúp SQL thô đã có của phép thử: `raw_sqlstate` (một số tệp "
         "phép thử của influence và thanh toán) và `raw_update` (chỉ ở `tests/test_influence_execution.py`). |"),
    ],
    "r130.py": [
        ("c.fact(clock_rows=CLOCKROWS, static=STATIC, static_inner_files=WITH_INNER, tests_with_instruction_text=BADTEXT, author_clause=AUTH,\n"
         "       hyg_routes=[\"clients\", \"brands\", \"campaigns\"])\n",
         "c.fact(clock_rows=CLOCKROWS, static=STATIC, static_inner_files=WITH_INNER, tests_with_instruction_text=BADTEXT, author_clause=AUTH,\n"
         "       hyg_routes=[\"clients\", \"brands\", \"campaigns\"])\n"
         "# the raw-SQL helpers the sheet names (fields 4 and 11): defined per test file, nowhere else (main session finding F21)\n"
         "HELP_S = [h.split(\":\", 1)[1] for h in git(repo, \"grep\", \"-l\", \"-E\", \"^def raw_sqlstate\\\\(\", \"HEAD\", \"--\", \"tests\").split()]\n"
         "HELP_U = [h.split(\":\", 1)[1] for h in git(repo, \"grep\", \"-l\", \"-E\", \"^def raw_update\\\\(\", \"HEAD\", \"--\", \"tests\").split()]\n"
         "assert HELP_U == [\"tests/test_influence_execution.py\"] and {\"tests/test_influence.py\", \"tests/test_billing.py\"} <= set(HELP_S), (HELP_U, HELP_S)\n"
         "assert all(f.startswith((\"tests/test_influence\", \"tests/test_billing\")) for f in HELP_S), HELP_S  # not in tests/agency_fixtures.py, commercial or support\n"
         "c.fact(raw_sqlstate_files=len(HELP_S), raw_update_files=len(HELP_U))\n"),
        ("của ma trận và quy tắc upkeep | `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (dòng 3, dòng 8, phần «Dòng thêm bởi ",
         "của ma trận và quy tắc upkeep | `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (các dòng ma trận 3 và 8 — dòng 13 và 19 của tệp —, phần «Dòng thêm bởi "),
        ("`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (dòng 3, dòng 8, phần «Dòng thêm bởi AD-19», upkeep dòng 254)",
         "`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (các dòng ma trận 3 và 8 — dòng 13 và 19 của tệp —, phần «Dòng thêm bởi AD-19», upkeep dòng 254)"),
    ],
}

for name, fixes in FIXES.items():
    path = T / name
    text = path.read_text(encoding="utf-8")
    applied = kept = 0
    for old, new in fixes:
        if new in text:
            kept += 1
            continue
        count = text.count(old)
        assert count == 1, (name, count, old[:80])
        text = text.replace(old, new)
        applied += 1
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {applied} correction(s) applied, {kept} already there")
