# r122m_patch_records.py — run 122 (main session): wording corrections of the records tools the records agent wrote, found by
# reading the new rows of the running-mode preview with the REAL item files (12:25). The originals of the agent are kept
# under tmp/r122-agent-original/. «chỉ thêm» (append-only) is untrue of the tables of part three: their rows change state
# and are never deleted. Every replacement must match the number of times given (asserted). Idempotent: a replacement
# whose new text is already there is skipped. Usage: r122m_patch_records.py
import pathlib
import shutil

T = pathlib.Path(__file__).resolve().parent
ORIGINALS = T / "r122-agent-original"
ORIGINALS.mkdir(exist_ok=True)


def patch(name, replacements):
    path = T / name
    if not (ORIGINALS / name).exists():
        shutil.copyfile(path, ORIGINALS / name)
    text = path.read_text(encoding="utf-8")
    changed = 0
    for old, new, times in replacements:
        count = text.count(old)
        if count == 0 and new in text:
            continue
        assert count == times, f"{name}: «{old[:50]}» found {count}, expected {times}"
        text = text.replace(old, new)
        changed += 1
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"patched {name}: {changed} of {len(replacements)} replacements applied")


patch("r122.py", [
    ("`billing_dunning_policies` chỉ thêm", "`billing_dunning_policies` không bao giờ xóa dòng,", 2),
    ("`billing_dunning_policies` không bao giờ xóa dòng, qua hàm", "`billing_dunning_policies` không bao giờ xóa dòng, ghi qua hàm", 1),
    ("bốn bảng mới chỉ thêm ghi qua hàm", "bốn bảng mới không bao giờ xóa dòng, ghi qua hàm", 1),
    ("thanh toán khóa yêu cầu", "thanh toán có khóa yêu cầu", 7),
    ("hoàn tiền có thứ tự số đã ghi", "hoàn tiền không vượt số đã ghi là thành công", 1),
    ("cổng giả định không mạng không bí mật", "cổng giả định không mạng, không bí mật", 1),
    ("(mỗi câu {N_A57}, {N_A58} và {N_A60} chỗ)", "({N_A57}, {N_A58} và {N_A60} chỗ)", 1),
    ("({N_77} chỗ) và dòng đính chính của lượt 116 ", "({N_77} chỗ); dòng đính chính của lượt 116 ", 1),
    ("khoảng chênh này đứng thẳng ở cột rủi ro", "khoảng chênh này được nêu thẳng ở cột rủi ro", 1),
    ("    AGENTS_TEXT += f\"mã phần ba do một tác tử viết trên bản sao, không phải trong repo thật ({CODER['code_tokens']} token và {CODER['code_tools']} lần dùng công cụ); \"\n",
     "    AGENTS_TEXT += (f\"mã phần ba do hai tác tử viết trên bản sao, không phải trong repo thật (một tác tử cho migration, một cho tầng Python và phép thử: {CODER['code_tokens']} token và {CODER['code_tools']} lần dùng công cụ cộng lại); \"\n"
     "                    \"phiên chính đọc migration và mã từng dòng, sửa các lỗi ghi ở mục J của thiết kế và thêm bốn phép thử, rồi chạy phép thử trên SQLite và tập dượt nhánh lab trên bản sao trước khi lấy khóa; \")\n", 1),
    ("    AGENTS_TEXT += f\"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); \"\n",
     "    AGENTS_TEXT += (f\"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); \"\n"
     "                    \"phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa, vá và tập dượt trên bản sao tạm với tệp hạng mục thật từ bản sao mã trước khi lấy khóa; \")\n", 1),
    ("mã phần ba của lượt này do một tác tử viết trên bản sao", "mã phần ba của lượt này do hai tác tử viết trên bản sao", 2),
])
patch("r122_evidence.py", [
    ("`billing_dunning_policies` chỉ thêm, RLS ENABLE và FORCE", "`billing_dunning_policies` không bao giờ xóa dòng, RLS ENABLE và FORCE", 1),
    ("trên bản sao tạm với bộ tệp hạng mục giữ chỗ;",
     "trên bản sao tạm với bộ tệp hạng mục giữ chỗ, rồi một lần nữa với tệp hạng mục thật từ bản sao mã;", 1),
])
