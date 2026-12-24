"""Run 118: the evidence tool's summary says what was rehearsed with the FINAL scripts (after the main session's patches), not
what the records agent had rehearsed before it was stopped: only the finished mode was rehearsed end to end with the final
scripts (the running mode is not used in this run), and field 10 carries the journey too.
Usage: r118_patch13.py <path of tmp/r118_evidence.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
PAIRS = [
    ('"Chạy thử của sổ chốt trước khi lấy khóa: bản sao tạm với tệp phép thử thật của lượt, hai hình dạng ghi (bộ mặc định xong và đang chạy); kiểm fingerprint và ruff chạy thật trên bản sao; mọi dòng đổi của bản xem trước đọc bằng công cụ đọc đích danh trước khi ghi; kiểm lặp câu bằng r117_dupecheck.py.",',
     '"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử viết trên bản sao rồi bị dừng; phiên chính đọc, vá và chạy lại trọn một lượt trên bản sao tạm với tệp phép thử thật của lượt, ở hình dạng «bộ mặc định đã xong» (hình dạng «đang chạy» lượt này không dùng); kiểm fingerprint và ruff chạy thật trên bản sao; các đoạn đã vá của bản xem trước đọc trực tiếp trước khi ghi; kiểm lặp câu bằng r117_dupecheck.py (0 câu tăng số); kiểm chéo 37 đúng với sáu lỗi gieo đều bị bắt.",'),
    ('"Hành trình nghiệm thu cố định của phần một chốt ở lưu trữ phần B (một dòng quyết định; quyết định 15/12/2026: mỗi phần đóng bằng một hành trình).",',
     '"Hành trình nghiệm thu cố định của phần một chốt ở lưu trữ phần B (một dòng quyết định; quyết định 15/12/2026: mỗi phần đóng bằng một hành trình) và chép vào trường 10 của phiếu ở dạng gọn.",'),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print(f"evidence tool patched: {len(PAIRS)} sentences")
