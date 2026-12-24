"""Open AD-48 in the ledger: status in the fourth cell, brief with the model budget, the current-item row. Usage: ad48_open.py <repo> <AT>"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import edit_cells, eol_of, git, insert_before, load, one, save  # noqa: E402

REPO, AT = Path(sys.argv[1]), sys.argv[2]
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"
DRY = "--dry" in sys.argv[3:]

text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
i = one(rows, "| Hạng mục đang làm |")
rows[i] = (f"| Hạng mục đang làm | `AD-48` (IN_PROGRESS, mở lúc {AT}): truy nguyên nhân mô hình ghim không tất định bằng phép đo thẳng trên máy chủ mô hình (ngân sách tối đa 30 lượt gọi trong phiếu ở mục 8). "
           "`AD-35` vẫn `IN_PROGRESS`, chờ kết luận của AD-48 và quyết định của chủ dự án ở AD-49 |")
edit_cells(rows, "| AD-48 |", 4, c4="IN_PROGRESS")
head = git(REPO, "rev-parse", "HEAD").strip()
brief = [
    "### AD-48 · Mô hình ghim không tất định: cùng một đầu vào cho nhiều đầu ra",
    "",
    "Ưu tiên bậc 5, milestone M2. Dùng số đo của AD-35; kết luận của hạng mục này là đầu vào để đóng AD-35. Rủi ro: đo trực tiếp mà vẫn không thấy sự đổi khác (trạng thái bộ nhớ đệm của máy chủ đã khác lúc đo benchmark), "
    "hoặc gán sai nguyên nhân cho model trong khi nó nằm ở cách máy chủ tính lại prompt.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-48. Khóa lượt lấy với mã `AD-48`. |",
    "| 2. Background | Đo ở AD-35 (72 lượt gọi): ở 8 cặp vai × brief trên 6/8 brief, cùng một đầu vào (digest đầu vào bằng nhau) cho hai đầu ra khác nhau; vai director không đổi. Xếp 72 lượt gọi đã lưu theo thứ tự máy chủ nhận prompt "
    "(`$W/evidence/AD-48/latency-analysis.json`, không tốn lượt gọi mô hình): ở cả 8 cặp, lần đầu một prompt xuất hiện cho ra bản này và mọi lần lặp lại prompt đó cho ra bản khác; ở 6 nhóm có ba lần gọi, lần đầu chậm hơn các lần sau "
    "đúng khoảng thời gian đánh giá prompt (ví dụ 4,83 s so với 2,86 s). Yêu cầu ứng dụng gửi có `temperature: 0`, schema JSON strict, cổng nối thêm `seed: 42` (`app/workforce_gateway.py`, `infer`). Máy chủ: `llama.cpp` bản "
    "`b12648-44d50873`, chạy CPU, một slot, khởi động với `-c 8192 -np 1`, không có cờ hạt giống hay sampler; bản này không mở endpoint đọc thiết lập mặc định. 72 thân yêu cầu của AD-35 dựng lại được và khớp digest đã lưu "
    "(`$W/evidence/AD-48/bodies/rebuilt.json`). |",
    "| 3. Business objective | Biết vì sao cùng một đầu vào cho nhiều đầu ra, để benchmark (AD-35) và so sánh model (AD-36) báo độ ổn định một cách trung thực, và để người đọc không gán cho model hoặc cho thứ tự dữ kiện một sự đổi khác nằm ở máy chủ mô hình. |",
    "| 4. Canonical references | Master Instructions phần H và phần K (tính tái lập; giữ first return); `app/c3_skill_library.py` (`request`); `app/workforce_gateway.py` (`infer`); `app/c3_releases.py` (`constrain_director_assignments`); "
    "`scripts/strategy_stability.py` (`request_digests`); số đo của AD-35 ở `$W/evidence/AD-35/` và lưu trữ phần D. |",
    f"| 5. Current baseline commit | `main` tại `{head}` (đầu lượt 21:45 ngày 11/12/2026). |",
    "| 6. Scope | (a) Phân tích không gọi mô hình: các lượt gọi đã lưu theo thứ tự máy chủ nhận prompt (đã làm đầu lượt). (b) Dựng lại đúng thân yêu cầu, đối chiếu digest. (c) Đo thẳng trên máy chủ mô hình ghim qua loopback bằng "
    "`scripts/model_replay.py`: gửi lặp một thân yêu cầu đã lưu, ghi từng lần trả về, độ trễ, số token máy chủ phải đánh giá lại và số token dùng lại từ bộ nhớ đệm. (d) Thử biến thể nhỏ nhất để thử nhân quả: cùng thân yêu cầu với "
    "`cache_prompt: false` (yêu cầu máy chủ không dùng bộ nhớ đệm prompt), và xen kẽ hai prompt của cùng một brief. (e) Kết luận nguyên nhân bằng bằng chứng; quyết định cách benchmark báo độ ổn định; viết thêm một mục vào báo cáo AD-35 qua script sinh. |",
    "| 7. Non-scope | Không đổi container, tham số khởi tạo hay trọng số; không sửa `app/`; không đổi kết quả đã ghi của AD-35; không sửa bộ đề (AD-49); không kết luận về model khác hay máy khác. |",
    "| 8. Functional requirements | (a) Thân yêu cầu gửi đi bằng digest với thân yêu cầu ứng dụng đã gửi. (b) Mỗi lần gọi lưu: khối đo, thứ tự trong khối, digest của đầu ra, độ trễ, `timings` và `usage` máy chủ trả, kể cả khi lỗi. "
    "(c) Công cụ tách phần tóm tắt thuần (có phép thử trong bộ mặc định) khỏi phần gọi mạng. (d) Bảng: thân yêu cầu → số đầu ra khác nhau khi lặp lại và khi tắt bộ nhớ đệm; số token đánh giá lại ở mỗi lượt. |",
    "| 9. Technical constraints | Ngân sách mô hình: tối đa 30 lượt gọi, chia năm khối × 6 lượt: lặp lại nguyên văn một thân research 6 lần; cùng thân đó với `cache_prompt: false` 6 lần; xen kẽ thân director và thân research của cùng brief 6 lần; "
    "thân strategy: nguyên văn 3 và tắt bộ nhớ đệm 3; một thân research thứ hai: nguyên văn 3 và tắt bộ nhớ đệm 3. Chỉ dùng trọng số đã ghim qua loopback. Nếu máy chủ bỏ qua `cache_prompt: false` (số token phải đánh giá lại không tăng) "
    "thì dừng các khối tắt bộ nhớ đệm và ghi rõ, không thay bằng cách khác chưa ghi ở đây. Giữ lại mọi lần trả về kể cả lỗi và usage thật. Không đổi container. Ước chi phí: khoảng 25 000 token vào, 3 000 token ra, dưới ba phút mô hình. |",
    "| 10. Acceptance criteria | 72 thân yêu cầu dựng lại khớp digest; phép thử của phần tóm tắt thuần đỏ trước khi có hàm, xanh sau khi có; bảng số đo cho mỗi khối: số lượt, số đầu ra khác nhau, số token máy chủ phải đánh giá lại; nguyên nhân "
    "được nêu bằng bằng chứng đọc được (dữ liệu `timings` và `usage`, cấu hình container, thân yêu cầu), hoặc ghi rõ «chưa truy được» kèm các giả thuyết đã loại nếu dữ liệu không đủ; một câu quyết định cách benchmark báo độ ổn định ở lưu trữ phần B; "
    "báo cáo AD-35 có thêm mục về việc này; bộ mặc định không dưới sàn; không vượt ngân sách. |",
    "| 11. Test requirements | ruff; `tests/test_model_replay.py` (phần thuần, thuộc bộ mặc định); phép đo thật trên loopback với tối đa 30 lượt gọi; bộ mặc định (có thêm công cụ và phép thử). |",
    "| 12. Security requirements | Thân yêu cầu chỉ chứa dữ liệu tổng hợp của brief. Không in ENVFILE; token của lượt không ghi vào sổ, tài liệu, log đo hay commit; không gửi gì ra ngoài loopback; tệp bằng chứng chỉ chứa dữ kiện tổng hợp, digest và số liệu. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 11, 12 của sổ; một dòng lưu trữ phần A; quyết định phần B; số đo phần D; phiếu sang phần E khi đóng; một mục thêm trong `docs/AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md`. |",
    "| 14. Required evidence | `$W/evidence/AD-48/` (`latency-analysis.json`, `bodies/rebuilt.json`, `replay.json`); `$W/logs/AD-48-*` (không kể tệp chứa token của lượt). |",
    "| 15. Stop, rollback, handoff | Dừng khi sắp vượt ngân sách, khi máy chủ trả lỗi, hoặc khi cần đổi container hay trọng số. Hoàn nguyên công cụ bằng `git checkout`. Nếu chưa truy được nguyên nhân thì ghi rõ đã loại được giả thuyết nào và để `IN_PROGRESS`. "
    "Xong thì bàn giao kết luận cho AD-35. |",
    "",
]
insert_before(rows, "## 9. Milestone hiện tại và tiêu chí", brief)
for line in rows:  # the shape is checked here because the dry run does not reach save()
    assert not line.startswith("|") or line.endswith("|"), line[:90]
assert [line for line in rows if line.startswith("| AD-48 |")][0].endswith("| IN_PROGRESS |")
assert [line for line in rows if line.startswith("| AD-35 |")][0].endswith("| IN_PROGRESS |")
if not DRY:
    save(REPO, LEDGER, eol.join(rows))
print("dry run complete" if DRY else "AD-48 opened", "| baseline", head[:7], "| brief rows", sum(1 for line in brief if line.startswith("| ")))
