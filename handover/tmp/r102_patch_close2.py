"""Run 102: the provisional preview said «trên trang mới 3 lần chạy, 2 đỏ» although four runs of the journey file happened on the new
page (the single-journey run, two red runs of all three journeys, the evidence run). The count becomes the number of run logs (a
fact) and the three sentences say each run. Every substitution is counted.
Usage: r102_patch_close2.py <r102.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)


sub("journey_runs=3,", "journey_runs=len(RUNS),")
sub("trên trang mới {T['journey_runs']} lần chạy, {T['red_runs']} đỏ ({T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử: hằng số phí mới đè tên hằng số của hành trình phần một), lần thứ {T['journey_runs']} đạt với cả ba hành trình ({ALL[1]} đạt, {ALL[4]} s); ",
    "trên trang mới {T['journey_runs']} lần chạy: lần một, hành trình riêng, {FIRST[1]} đạt; {T['red_runs']} lần đỏ ({T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử mỗi lần: hằng số phí mới đè tên hằng số của hành trình phần một), ở lần hai và ở lần chạy lại không đổi tệp; lần bốn đạt với cả ba hành trình ({ALL[1]} đạt, {ALL[4]} s); ")
sub("trên trang mới {T['journey_runs']} lần chạy (lần một hành trình riêng {FIRST[1]} đạt, lần hai {RUNS['2'][0]} lỗi, lần ba {ALL[1]} đạt; một lần chạy lại không đổi tệp lặp đúng lỗi của lần hai). ",
    "trên trang mới {T['journey_runs']} lần chạy (lần một: hành trình riêng {FIRST[1]} đạt; lần hai: {RUNS['2'][0]} lỗi; lần ba, chạy lại không đổi tệp: {RUNS['2b-unpatched'][0]} lỗi; lần bốn: cả ba hành trình {ALL[1]} đạt). ")
sub("trên trang mới {T['journey_runs']} lần chạy, {T['red_runs']} đỏ ({T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử), rồi ba hành trình của tệp {ALL[1]} đạt; ",
    "trên trang mới {T['journey_runs']} lần chạy (lần một: hành trình riêng {FIRST[1]} đạt; hai lần đỏ: {T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử mỗi lần; lần bốn: ba hành trình {ALL[1]} đạt); ")
assert "lần thứ {T['journey_runs']}" not in text
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("closing script patched: run count and three sentences")
