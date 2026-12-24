"""One-off correction of the first draft of r65.py (typed slips found on re-reading before the first run).
Usage: r65_fix2.py <r65.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")


def swap(old, new, count=1):
    global text
    assert text.count(old) == count, (text.count(old), old[:70])
    text = text.replace(old, new)


swap("Dòng in ra bằng script; mỏ neo gõ tay thì phép thử kịch bản停下.", "Dòng in ra bằng script; mỏ neo gõ tay làm kịch bản dừng ở phép so đầu tiên.")
swap('assert FP["fp_short"] == "08f04f6"[:0] + list(registry)[-1][:12] and FP["fingerprints"] == 188, FP',
     'FP_ROW = re.search(r"fingerprint mới nhất `([0-9a-f]{12})`", c.rows[c._line("| Fingerprint runtime |")]).group(1)\n'
     'assert FP["fp_short"] == FP_ROW and FP["fingerprints"] == 188, (FP, FP_ROW)')
swap('preview_docs = [f"{status_plan[0].name}: +{len(status_plan[1]) - len(STATUS.read_bytes())} bytes", rows for rows in []]\n', "")
swap("import json as _json  # noqa: E402\n", "")
swap("_json.loads(", "json.loads(", 4)
swap("open_run=values[0] - 2,", "open_run=values[0] - 1,")
swap("assert values[4] + 1 == review_no + 1 == 8, (values, review_no)", "assert values[4] + 2 == review_no + 1 == 8, (values, review_no)")
swap(r'policies=len(re.findall(r"CREATE POLICY", SQL)), audit_test=AUDIT_TEST,',
     r'policies=len(re.findall(r"CREATE POLICY", SQL)), table_names=re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?([\w.]+)", SQL), migration="001_incidents.sql", audit_test=AUDIT_TEST,')
swap('assert (C["tests"], C["api_tests"], C["events"], C["operations"], C["tables"], C["policies"]) == (5, 3, 6, 8, 4, 7), C\n',
     'assert (C["tests"], C["api_tests"], C["events"], C["operations"], C["tables"], C["policies"]) == (5, 3, 6, 8, 4, 7), C\n'
     'assert sorted(name.rsplit(".", 1)[-1] for name in C["table_names"]) == ["support_incident_events", "support_incidents", "support_recovery_conditions", "support_versions"], C["table_names"]\n')
swap('c.swap("| AD-06 |", "hai dòng tài liệu SAA-09 (`08f04f6`); còn rà của người phản biện và đóng hạng mục | IN_PROGRESS |",',
     'c.swap("| AD-06 |", f"hai dòng tài liệu SAA-09 (`{old.group(3)}`); còn rà của người phản biện và đóng hạng mục | IN_PROGRESS |",')
swap('cho lần rà 32)")\n',
     'cho lần rà 32)")\nc.fact(tool_runs=sorted({int(x) for x in re.findall(r"/r(\\d\\d)", MODELS)}))\n')
swap("Đọc qua đường API của module (chỉ thấy phần được lọc cho người gọi, không chứng minh được bảng sự kiện)",
     "Kết luận từ danh sách lịch sử mà API của module trả về (là lịch sử sự cố cho người xem, không phải bảng sự kiện audit)")
swap("thay vì qua một đường đọc của API |", "thay vì kết luận từ những gì API của module trả về |")
swap("không phụ thuộc cách một đường đọc lọc cho người xem; phép thử", "không phụ thuộc những gì API của module trả lại cho người xem; phép thử")
path.write_text(text, encoding="utf-8")
print("fixed", len(text))
