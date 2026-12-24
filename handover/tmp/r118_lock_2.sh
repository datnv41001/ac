#!/usr/bin/env bash
# Run 118, lock phase 2a (after the default suite finished): the model «after» measure FIRST (the records are written after
# it), the dry run of the closing script on the real repository (nothing written), the comparison of its preview with the
# rehearsal's preview after masking values, and the reading snippets. Part C writes the records.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; LB=AD-59d
[ -e "$L/$LB-default-1.done" ] || { echo "SUITE NOT DONE"; exit 1; }
tail -n 3 "$L/$LB-default-1.log" | tr -d '\r' | grep -v "^$" | cut -c1-160
date '+phase 2a start %H:%M:%S'
"$PY" -X utf8 "$T/r116_model.py" "$(cygpath -m "$W")" after "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"
"$PY" -X utf8 "$T/r118.py" "$(cygpath -m "$W/main")" "$(cygpath -m "$W")" --dry > "$L/$LB-dry-1.out" 2> "$T/r118-dry-err.txt"; D=$?  # --dry: the first call of this script under the lock lacked it and wrote (restored by git checkout)
echo "dry run exit $D"; tail -n 2 "$L/$LB-dry-1.out" | cut -c1-200; tail -n 4 "$T/r118-dry-err.txt" | cut -c1-300
[ "$D" -eq 0 ] || { echo "DRY RUN FAILED"; exit 1; }
"$PY" -X utf8 "$T/r116_cmp.py" "$T/r118-w/tmp/r118-preview-finished.txt" "$T/r118_preview.txt" "$T/r118-cmp.txt" | tail -2 | cut -c1-200
"$PY" -X utf8 "$T/r117_cmpdiff.py" "$T/r118-cmp.txt" "$T/r118-cmpdiff.txt" > /dev/null 2>&1; wc -l "$T/r118-cmpdiff.txt" | cut -c1-40
"$PY" -X utf8 "$T/r117_snippets.py" "$T/r118_preview.txt" 700 "Bản đọc trọn sổ của lượt này" "Tiến độ lượt 118" "đỏ ở nhánh PostgreSQL" "Việc ưu tiên: lượt 119" > "$T/r118-snips-real.txt" 2>&1
date '+phase 2a end %H:%M:%S'
