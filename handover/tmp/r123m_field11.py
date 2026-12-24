# r123m_field11.py — run 123 (main session): (1) show what the sheet commits of runs 117 and 120 added to field 11 (models);
# (2) write the new, shorter field-11 amendment of run 123 (requirements only: the closing's progress note needs the rest of
# the 500-character budget of the run). Usage: r123m_field11.py <repo> <field11-page.txt> <write|show>
import difflib, re, subprocess, sys
repo, path, mode = sys.argv[1], sys.argv[2], sys.argv[3]
def field(commit, no):
    led = subprocess.run(["git", "-C", repo, "show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
    s = next(i for i, r in enumerate(led) if r.startswith("### AD-59 · "))
    return next(r for r in led[s:] if r.startswith(f"| {no}. "))
for a, b in (("24b7299", "e6ab58f"), ("e6ab58f", "e10d011"), ("9e40027", "e6ab58f")[:0] or ("52416d8", "5e78f8f")):
    old, new = field(a, 11), field(b, 11)
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            print(f"field 11 {a} -> {b} [{tag}] +{j2 - j1} chars: …{new[j1:j2][:420]}")
NEW = ("Bổ sung ở lượt 123, trước khi vẽ trang, cho trang của phần ba: hành trình thứ tư "
       "`test_owner_pays_fails_runs_dunning_and_refunds_through_the_page` trong `tests/browser_billing.py` — thanh toán «Thất bại» "
       "đưa thẻ sang «Đang nợ», chạy lần đến hạn trả nốt hóa đơn, hoàn tiền xin–duyệt–ghi mở lại hóa đơn, một 409; `viewer` đọc, "
       "`editor` không có mục; ba bề rộng, sáng và tối, giảm chuyển động; ảnh ở `$W/evidence/AD-59/screens-123/`.")
print("new field 11 amendment:", len(NEW), "chars | braces:", "{" in NEW or "}" in NEW)
if mode == "write":
    open(path, "w", encoding="utf-8", newline="\n").write(NEW + "\n")
    print("written", path)
