# r121m_patch6.py — run 121, main session, patch 6 (applied once, marker file), after rehearsal 6 (finished) and 1 (running):
#   r121_spotcheck.py   — the measurement row's prefix changed with patch 5 (the wording of the run-118 rows); the check also
#                         asserts the tree phrase of the item shape.
#   r121.py             — the facts file carries the survivors and the skipped mutants of the SQLite arm (counted since patch 5).
#   r121_rehearse.sh    — the rehearsal rewrote the default-suite placeholder with measured deltas in the RUNNING mode too, where
#                         the placeholder has no summary line; the step now runs in the finished mode only (MODE is passed in).
# Every anchor must occur the stated number of times; nothing else changes.
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch6.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)


def patch(name, pairs):
    path = T / name
    text = path.read_bytes().decode("utf-8")
    for old, new, n in pairs:
        got = text.count(old)
        assert got == n, (name, got, n, old[:80])
        text = text.replace(old, new)
    path.write_bytes(text.encode("utf-8"))
    print("patched", name, len(pairs))


patch("r121_spotcheck.py", [
    ('sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai, cây ")) == 1\n',
     'sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai), SQLite rồi PostgreSQL lab, "\n'
     '          and (f"cây chưa commit lúc chạy được commit ở `{TREE}`" in r if ITEMC != "none" else f"cây sạch `{PREV[:7]}`, không commit hạng mục" in r)) == 1\n', 1),
])
patch("r121.py", [
    ('"sqlite_arm": {"log": SQLNAME, "path": f"$W/tmp/r121-w0/logs/{SQLNAME}", "killed": SQLKILLED, "total": SQLTOTAL, "exit": SQLEXIT},',
     '"sqlite_arm": {"log": SQLNAME, "path": f"$W/tmp/r121-w0/logs/{SQLNAME}", "killed": SQLKILLED, "total": SQLTOTAL, "survived": SQLSURV, "skipped": SQLSKIP, "exit": SQLEXIT},', 1),
])
patch("r121_rehearse.sh", [
    ('"$PY" -X utf8 - "$WS" "$TREE7" "$LABN" "$SQLPASSED" "$SHAPE" "$CM" <<\'PYEOF\'',
     '"$PY" -X utf8 - "$WS" "$TREE7" "$LABN" "$SQLPASSED" "$SHAPE" "$CM" "$MODE" <<\'PYEOF\'', 1),
    ("WS, TREE7, LABN, SQLPASSED, SHAPE, CM = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6]\n",
     "WS, TREE7, LABN, SQLPASSED, SHAPE, CM, MODE = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6], sys.argv[7]\n", 1),
    ('if SHAPE == "commit":\n    # the default-suite placeholder carries the OLD floor marked FLOOR-REWRITE-PENDING',
     'if SHAPE == "commit" and MODE == "finished":  # the running placeholder has no summary line to rewrite\n    # the default-suite placeholder carries the OLD floor marked FLOOR-REWRITE-PENDING', 1),
])
MARK.write_text("patch 6 applied: measurement-row check, facts keys of the SQLite arm, rehearsal rewrite only in the finished mode\n", encoding="utf-8")
print("patch 6 applied")
