"""Run 21: the default suite skipped 346, not 337: the nine PostgreSQL arms of the new file skip without AMC_TEST_PG, like the other 337."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r21b.py"
text = path.read_text(encoding="utf-8")


def swap(old, new):
    global text
    assert text.count(old) == 1, (old[:70], text.count(old))
    text = text.replace(old, new)


swap('D["skipped"] == 337, D', 'D["skipped"] == 346, D')
swap('variants=D["collected"] - 972)', 'variants=D["passed"] - 635)')
swap('assert S["functions"] == 3', 'OLD = c.fact(old_passed=635, old_skipped=337, old_collected=972)\nassert D["skipped"] - OLD["old_skipped"] == S["variants"]\nassert S["functions"] == 3')
swap("So với sàn trước đó (635 đạt, 337 bỏ qua): thêm phép thử của tệp mới; số bỏ qua không đổi.\")",
     "So với sàn trước đó ({OLD['old_passed']} đạt, {OLD['old_skipped']} bỏ qua): thêm {S['variants']} phép thử đạt và {S['variants']} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({P['passed']} đạt). Lý do ghi ở trường 11 của phiếu AD-05.\")")
swap("nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt. Phát hiện:",
     "nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt. Số bỏ qua tăng từ {OLD['old_skipped']} lên {D['skipped']} vì nhánh PostgreSQL của tệp mới bỏ qua khi `AMC_TEST_PG` không đặt. Phát hiện:")
swap('c.brief(HEAD, "14. Required evidence"',
     'c.brief(HEAD, "11. Test requirements", f"Lý do số bỏ qua tăng ở lượt {at}: {S[\'variants\']} biến thể nhánh PostgreSQL của tệp mới bỏ qua khi `AMC_TEST_PG` không đặt, như {OLD[\'old_skipped\']} phép thử khác của bộ; nhánh đó đo riêng trên lab: {P[\'passed\']} đạt.")\nc.brief(HEAD, "14. Required evidence"')
swap("0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); nhánh PostgreSQL lab của tệp mới",
     "0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); số bỏ qua tăng {S['variants']} vì nhánh PostgreSQL của tệp mới; nhánh PostgreSQL lab của tệp mới")
path.write_text(text, encoding="utf-8")
print("patched r21b.py")
