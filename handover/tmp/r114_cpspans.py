"""Run 114: print the exact checkpoint spans and the next-work sentence that the closing of AD-60 will change.
usage: r114_cpspans.py <repo> <out>"""
import subprocess
import sys

repo = sys.argv[1]
led = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
cp = next(l for l in led if l.startswith("**Checkpoint cho lượt kế"))
out = []


def span(text, start_key, end_key, label, after=0):
    i = text.find(start_key)
    assert i >= 0, (label, start_key)
    j = text.find(end_key, i + len(start_key))
    assert j >= 0, (label, end_key)
    out.append(f"##### {label} ({j + after - i} chars)\n" + text[i:j + after])


span(cp, "**Checkpoint cho lượt kế", " (4) quy tắc", "cp head to (4)")
span(cp, "(3) sau số đo hai nhánh của lượt 113", " Câu hỏi thiết kế", "cp (3)")
i = cp.find("Bắt đầu bằng: lượt đóng `AD-60`")
out.append(f"##### cp start (2700 chars from the start key)\n" + cp[i:i + 2700])
span(cp, "Lịch: ứng dụng báo", "không tự tạo lịch mới.", "cp tail", after=len("không tự tạo lịch mới."))
vk = next(l for l in led if l.startswith("| Việc kế |"))
i = vk.find("Việc kế: lượt 114")
j = vk.find("; đề xuất G-10", i)
out.append(f"##### Việc kế sentence ({j - i} chars)\n" + vk[i:j])
hd = next(l for l in led if l.startswith("| Hạng mục đang làm |"))
out.append(f"##### Hạng mục đang làm: first 500 chars of {len(hd)}\n" + hd[:500])
i = hd.find("Quyết định thiết kế ở lưu trữ phần B.")
out.append(f"##### Hạng mục đang làm: from the first «Quyết định thiết kế» to the end ({len(hd) - i} chars)\n" + hd[i:])
lt = next(l for l in led if l.startswith("| Lượt trước |"))
out.append(f"##### Lượt trước: first 200 chars of {len(lt)}\n" + lt[:200])
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("chars", sum(len(x) for x in out))
