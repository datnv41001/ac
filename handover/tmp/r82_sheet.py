"""Run 82, before any code: the sheet of AD-58 records what the review found owed (the rival-insertion tests that field 11 asks for) and what
the red run showed (the first write of a quote stands outside the block that catches a lost race). Two short sentences; the numbers
of the run go to archive part D.
Usage: r82_sheet.py <repo> <W> [--dry]"""
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

c = Closing(repo, W, DRY, "r82s")
c.fact(run=82, next=83, field10=700, field11=500, branches=5, answer=409)
HEAD = "### AD-58 · "
start = c._line(HEAD)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
for existing in c.rows[start:end]:
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(existing))
AMEND = {
    "10. Acceptance criteria": "Sửa ở lượt 82: thêm tiêu chí: hai yêu cầu cùng khóa yêu cầu tới đồng thời (một mục biểu giá, một báo giá), "
                              "hai đơn hàng cùng một báo giá, hai lần từ chối, được trả 409 và không ghi gì của yêu cầu thua (có phép thử chèn đối thủ).",
    "11. Test requirements": "Sửa ở lượt 82, trước khi sửa mã: bổ sung phần còn nợ của lượt 81, phép thử chèn đối thủ cho từng nhánh `except` của đường ghi "
                             "(đối thủ ghi qua kết nối khác đúng lúc tra trước khi ghi); phép thử cháy cho thấy lượt ghi đầu của báo giá nằm ngoài khối bắt lỗi, "
                             "nên cùng khóa yêu cầu tới đồng thời gây lỗi máy chủ thay vì 409; sửa tối thiểu ở `app/quotes.py`. "
                             "Từ lượt 83: mỗi lượt thêm tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11; con số để ở lưu trữ phần D.",
}
for field, text in AMEND.items():
    assert "{" not in text, field
    c.brief(HEAD, field, text)
print(c.write())
