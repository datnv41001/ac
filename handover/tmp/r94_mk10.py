from pathlib import Path
p = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp/r94.py")
s = p.read_text(encoding="utf-8")
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)
rep('"RESULT: 6 of 6 mutations killed; tree after the mutations: []"', '"RESULT: 4 of 6 mutations killed; tree after the mutations: []"')
rep('assert "RESULT: 6 of 6 mutations killed" in MUT', 'assert "RESULT: 4 of 6 mutations killed" in MUT')
rep('MUTS = c.fact(mutations=6, killed=6, widths=21)["mutations"]',
    'MFACT = c.fact(mutations=6, killed=4, widths=21)\nMUTS, KILLED, HELD = MFACT["mutations"], MFACT["killed"], MFACT["mutations"] - MFACT["killed"]')
n = s.count("{MUTS}/{MUTS} đột biến")
print("ratio occurrences:", n)
s = s.replace("{MUTS}/{MUTS} đột biến", "{KILLED}/{MUTS} đột biến")
rep("(`r94_mutate.py`, {INV['excepts']} nhánh `except`); kiểm kê 1 đạt;",
    "(`r94_mutate.py`, {INV['excepts']} nhánh `except`; hai nhánh `except IntegrityError` của sửa bản và kiểm do nhánh `except DBAPIError` kề cạnh giữ, cùng mã 409, khác câu chữ; còn nợ assert câu chữ); kiểm kê 1 đạt;")
rep("{INV['excepts']} nhánh `except` ({MUTS}/{MUTS} bị bắt trên cả hai nhánh), cây hoàn nguyên sạch",
    "{INV['excepts']} nhánh `except` ({KILLED}/{MUTS} bị bắt trên cả hai nhánh; {HELD} nhánh `except IntegrityError` của sửa bản và kiểm không quan sát được qua mã trạng thái vì nhánh `except DBAPIError` kề cạnh giữ cùng mã 409, khác câu chữ: còn nợ assert câu chữ), cây hoàn nguyên sạch")
rep("{KILLED}/{MUTS} đột biến bị bắt (`r94_mutate.py`), ruff đạt. ",
    "{KILLED}/{MUTS} đột biến bị bắt (`r94_mutate.py`; {HELD} nhánh do nhánh kề cạnh giữ, xem trường 11), ruff đạt. ")
rep("Giữ quy định review lần thứ {N['review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt;",
    "Còn nợ từ phần hai: phép thử chèn đối thủ chỉ assert mã 409, nên hai nhánh `except IntegrityError` (sửa bản, kiểm) không phân biệt được với nhánh `except DBAPIError` kề cạnh — ở lượt {N['next_run']} thêm assert câu chữ («already changed», «already found within scope») rồi mới ghi 6/6. Giữ quy định review lần thứ {N['review_no']}: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt;")
rep('"mutations": MUTS, "mutations_killed": MUTS, "widths": 21,', '"mutations": MUTS, "mutations_killed": KILLED, "mutations_held": HELD, "widths": 21,')
p.write_text(s, encoding="utf-8")
compile(s, "r94.py", "exec")
print("mk10 ok")
