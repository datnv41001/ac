"""Run 131 (main session): exact-match corrections of the three texts drafts after the retraction of finding D(1) (the two time
labels of the run-128 measurement are both right: part D spans both arms, the ledger names the PostgreSQL arm alone).
Each replacement must match exactly once; the script is idempotent only in the sense that a second run stops on the count.
Usage: r131m_texts_fix1.py <tmp dir>"""
import json
import sys
from pathlib import Path

T = Path(sys.argv[1])
EDITS = {
    "r131m-texts-draft.json": [
        ("(e) Dòng lỗi thời của sổ giữa hai lần review: tác tử đọc sổ của lượt này chỉ ra nhãn giờ kết thúc khác nhau cho cùng một lần đo của lượt {r.window[5]} "
         "(lưu trữ phần D ghi {r.pg_full_128.partD_end_label}, sổ và dòng nhật ký ghi {r.pg_full_128.journal_end}) và một ngoặc đơn ở dòng «Lịch» mà hai mốc của nó "
         "không đo ra số phút đã ghi (xem mục 10).",
         "(e) Dòng dễ đọc nhầm của sổ giữa hai lần review: tác tử đọc sổ của lượt này báo nhãn giờ kết thúc khác nhau cho lần đo của lượt {r.window[5]} "
         "(lưu trữ phần D ghi {r.pg_full_128.partD_end_label}, sổ và dòng nhật ký ghi {r.pg_full_128.journal_end}); đối chiếu bằng lệnh ở lượt này: nhãn của lưu trữ là "
         "khoảng của cả hai nhánh (nhánh hành trình kết thúc sau nhánh bộ PostgreSQL), nhãn của sổ là riêng nhánh bộ PostgreSQL đầy đủ — cả hai đúng, mỗi nhãn một phạm vi, "
         "không cần đính chính; một ngoặc đơn ở dòng «Lịch» được nói rõ hơn ở lượt này (xem mục 10)."),
        ("(3) Dòng đính chính cho nhãn giờ kết thúc của lần đo ở lượt {r.window[5]} (lưu trữ phần D) và câu sửa lại của checkpoint «bộ PostgreSQL đầy đủ chưa chạy lại "
         "trên lab dựng lại» ghi ở lượt này. (4) Script khóa",
         "(3) Ngoặc đơn của câu về khoảng trống đi qua lần dừng của vòng lặp ở dòng «Lịch» được nói rõ hơn (ngoặc đơn nói về bản thân lần dừng); câu «bộ PostgreSQL đầy đủ "
         "chưa chạy lại trên lab dựng lại» của checkpoint sửa lại theo số đo của lượt {r.window[5]}. (4) Script khóa"),
    ],
    "r131m-texts-draft-2.json": [
        ("Dòng đính chính cho nhãn giờ kết thúc của lần đo ở lượt {r.window[5]} (lưu trữ phần D) ghi kèm dưới dòng nhật ký của lượt {r.window[5]}; câu «bộ PostgreSQL đầy đủ "
         "chưa chạy lại trên lab dựng lại» của checkpoint sửa lại. Ứng dụng báo lịch",
         "Hai nhãn giờ của lần đo ở lượt {r.window[5]} (lưu trữ phần D: {r.pg_full_128.partD_end_label} cho cả hai nhánh; sổ: {r.pg_full_128.journal_end} cho nhánh bộ "
         "PostgreSQL đầy đủ) đối chiếu bằng lệnh ở lượt này, cả hai đúng; câu «bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại» của checkpoint sửa lại theo số đo của "
         "lượt đó. Ứng dụng báo lịch"),
    ],
    "r131m-texts-draft-3.json": [
        ("Dòng đính chính cho nhãn giờ kết thúc của lần đo ở lượt {r.window[5]} (lưu trữ phần D) ghi kèm dưới dòng nhật ký của lượt {r.window[5]}; câu «bộ PostgreSQL đầy đủ "
         "chưa chạy lại trên lab dựng lại» của checkpoint sửa lại. Ứng dụng báo lịch",
         "Hai nhãn giờ của lần đo ở lượt {r.window[5]} (lưu trữ phần D: {r.pg_full_128.partD_end_label} cho cả hai nhánh; sổ: {r.pg_full_128.journal_end} cho nhánh bộ "
         "PostgreSQL đầy đủ) đối chiếu bằng lệnh ở lượt này, cả hai đúng; câu «bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại» của checkpoint sửa lại theo số đo của "
         "lượt đó. Ứng dụng báo lịch"),
    ],
}
for name, edits in EDITS.items():
    path = T / name
    text = path.read_text(encoding="utf-8")
    for old, new in edits:
        assert text.count(old) == 1, (name, text.count(old), old[:60])
        text = text.replace(old, new)
    json.loads(text)  # still a valid JSON
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {len(edits)} replacement(s)")
