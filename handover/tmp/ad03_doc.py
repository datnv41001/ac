"""Generate docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md from the chain receipt and the real rows. Nothing is typed by hand.

Usage (lab environment loaded): ad03_doc.py <W> <code commit> <default suite log>
"""

import json
import sys
from pathlib import Path

W, CODE, SUITE_LOG = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
REPO = W / "main"
sys.path.insert(0, str(REPO))
from scripts.provenance_chain import from_database, from_evidence  # noqa: E402

EVIDENCE = W / "evidence" / "AD-02" / "run6d-2026-12-11T1344"
receipt = json.loads((W / "evidence" / "AD-03" / "chain-receipt.json").read_text(encoding="utf-8"))
ev = from_evidence(EVIDENCE)
db = from_database(__import__("os").environ["AMC_MIGRATION_DSN"], ev)
assert [(link["id"], link["status"]) for link in receipt["links"]] == [(l["id"], l["status"]) for l in __import__("scripts.provenance_chain", fromlist=["evaluate"]).evaluate({"evidence": ev, "database": db})]
suite = SUITE_LOG.read_text(encoding="utf-8", errors="replace")
import re  # noqa: E402

match = re.search(r"(\d+) passed, (\d+) skipped, (\d+) subtests passed in ([\d.]+)s", suite)
assert match and "pytest exit=0" in suite, suite[-200:]
passed, skipped, subtests, secs = match.groups()


def short(value):
    return value[:12] + "…" if isinstance(value, str) and len(value) == 64 else value


review, document, run, plan, approval = db["review"], db["document"], db["run"], db["plan"], db["plan_approval"]
commission = run["knowledge"]["campaign_commission"]
manifest = run["knowledge"]["c3_manifest"]
registry = run["knowledge"]["registry"]
attempts = ev["attempts"]
tokens_in = sum(a.get("input_tokens") or 0 for a in attempts)
tokens_out = sum(a.get("output_tokens") or 0 for a in attempts)
VI = {"verified": "đã kiểm", "missing": "thiếu", "mismatch": "lệch"}
labels = {
    "review_names_document": "Bản người nhận → tài liệu: `deliverable_id` của bản chia sẻ bằng `id` của tài liệu và bằng `deliverable_id` của run",
    "review_digest_is_qa_digest": "Bản người nhận → bản đã QA: digest bản chia sẻ bằng `qa_approved_digest`, bằng digest trong `qa_evidence` và bằng digest tính lại từ tiêu đề và bản xem trước",
    "qa_decision_names_revision": "Bản đã QA → quyết định QA: lệnh `c3_qa` nêu đúng tài liệu, run, revision đã duyệt và digest",
    "independent_signoffs_in_qa_decision": "Chữ ký độc lập: quyết định QA chứa chữ ký của cả năm nhóm (ba nhóm nội bộ, hai nhóm cho khách)",
    "document_names_run": "Tài liệu → lượt tạo: `workforce_run_id` trong tài liệu bằng `id` của run và bằng `id` trong bằng chứng",
    "run_names_document": "Lượt tạo → tài liệu: `deliverable_id` của run bằng `id` của tài liệu",
    "queue_receipt_names_run_and_plan": "Lượt tạo → biên nhận xếp việc: lệnh `c3_queue` nêu đúng run, digest manifest, digest release và digest kế hoạch",
    "run_commission_names_plan_revision": "Lượt tạo → kế hoạch: commission trên run nêu đúng `plan_id`, revision và digest của bản đề xuất kế hoạch",
    "run_commission_names_plan_manifest": "Kế hoạch → manifest: manifest của commission nằm trong các manifest của bản kế hoạch, cùng digest",
    "plan_revision_approved": "Kế hoạch đã duyệt: lệnh duyệt nêu đúng `id`, digest, revision và trạng thái `approved`",
    "review_names_approved_plan": "Bản người nhận → kế hoạch: khối `plan` của bản chia sẻ bằng sáu trường công khai của bản kế hoạch, ở cơ sở dữ liệu và trong bằng chứng",
    "share_receipt_names_review": "Biên nhận chia sẻ: lệnh `c3_share` nêu đúng bản chia sẻ, run, tài liệu, revision và digest",
    "run_called_pinned_model": "Lượt tạo gọi mô hình: số checkpoint trên run, trong bằng chứng và số lần gọi kept đều bằng nhau; trọng số bằng trọng số đã ghim",
    "delivered_text_traced_to_model": "Văn bản tới tay khách ← mô hình: không lần được",
    "run_state_reflects_result": "Trạng thái run sau khi tài liệu được duyệt và chia sẻ",
    "customer_can_open_plan": "Khách mở được kế hoạch",
}
assert set(labels) == {link["id"] for link in receipt["links"]}
rows = []
for link in receipt["links"]:
    rows.append(f"| {labels[link['id']]} | {VI[link['status']]} | {link['note'] or '—'} |")
counts = receipt["counts"]
new_tests = int(passed) - 602
anchor_roadmap = "**Điểm tiếp tục · Một tài liệu Strategy do kế hoạch Hà Nội v1 giao tạo (đề xuất, chưa chạy).**"
anchor_handoff = "**Bước tiếp theo đề xuất · Truy nguồn một tài liệu Strategy Hà Nội từ bản bàn giao về kế hoạch v1.**"
for name, anchor, paragraph in (
    ("docs/AMC-ROADMAP.md", anchor_roadmap,
     f"**11/12/2026 · Đã chạy trong lab tới L3, chưa PASS_DEV.** Tài liệu Strategy do kế hoạch Hà Nội v1 giao tạo đã đi qua ký độc lập, duyệt QA, "
     f"chia sẻ tới người nhận thử nghiệm; trang nhận có khối kế hoạch v1 với thời hạn 14 ngày. Chuỗi truy nguồn từ bản người nhận về kế hoạch được kiểm bằng "
     f"`scripts/provenance_chain.py`: {counts['verified']} mắt xích khớp, {counts['missing']} mắt xích thiếu, {counts['mismatch']} lệch. Chi tiết, giới hạn và "
     f"thách thức phản biện ở [bằng chứng truy nguồn](docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md). Toàn bộ do một phiên tự tạo và tự kiểm; chưa có reviewer độc lập, "
     f"chưa có người dùng thật. Business-accepted Marketing Work Units = 0."),
    ("HANDOFF.md", anchor_handoff,
     f"**11/12/2026 · Truy nguồn tài liệu Strategy Hà Nội: đã chạy trong lab tới L3, chưa PASS_DEV.** Lượt chạy mô hình ghim tạo tài liệu từ kế hoạch v1; bi tập sửa, "
     f"chữ ký độc lập theo revision và digest, QA duyệt, bản cho khách, chia sẻ 201; người nhận thử nghiệm mở đúng bản sau khi tải lại và thấy khối kế hoạch v1. "
     f"Chuỗi từ bản người nhận về kế hoạch được kiểm bằng `scripts/provenance_chain.py`: {counts['verified']} mắt xích khớp, {counts['missing']} mắt xích thiếu "
     f"(văn bản tới tay khách không lần về mô hình, run giữ `awaiting_qa`, khách không mở được kế hoạch), {counts['mismatch']} lệch. Xem "
     f"[bằng chứng truy nguồn](docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md). Phép thử: `tests/browser_strategy_qa_share.py`, `tests/test_review_plan_context.py`, "
     f"`tests/test_provenance_chain.py`. Chưa có người dùng thật; Business-accepted Marketing Work Units = 0."),
):
    path = REPO / name
    with open(path, newline="") as handle:
        body = handle.read()
    eol = "\r\n" if "\r\n" in body else "\n"
    assert body.count(anchor) == 1, name
    body = body.replace(anchor, paragraph + eol + eol + anchor)
    with open(path, "w", newline="") as handle:
        handle.write(body)
text = f"""# AMC · Bằng chứng truy nguồn: từ bản người nhận về kế hoạch đã duyệt

Mức bằng chứng: L3, tích hợp đã xác minh trong phòng lab trên PostgreSQL lab và mô hình trình diễn đã ghim. Không phải nghiệm thu nghiệp vụ (L4), chưa có người dùng thật, chưa có dữ liệu kinh doanh thật.

## Phạm vi và cách đo

- Cây mã: `main` ngày 11/12/2026, sau khi thêm công cụ kiểm chuỗi; commit ghi ở dòng mới nhất của lưu trữ phần A trong [sổ điều hành](AMC-AUTO-DEV-LEDGER.md). Chuỗi được đo là lần chạy hành trình 13:44 của hạng mục AD-02; bằng chứng ở `$W/evidence/AD-02/run6d-2026-12-11T1344/`.
- Công cụ: `scripts/provenance_chain.py` đọc thư mục bằng chứng và cơ sở dữ liệu lab (chỉ đọc), đối chiếu từng mắt xích bằng id và digest thật, ghi biên nhận ở `$W/evidence/AD-03/chain-receipt.json`. Phần đánh giá của công cụ có {new_tests} phép thử trong bộ mặc định (`tests/test_provenance_chain.py`).
- Bộ mặc định trên cây có công cụ này: {passed} đạt, {skipped} bỏ qua, {subtests} subtest đạt ({secs} s). Log: `$W/logs/AD-03-default-pytest.log`.
- Chạy lại: `set -a; . "$W/lab/auto.env"; set +a; "$PY" -X utf8 scripts/provenance_chain.py --evidence "$W/evidence/AD-02/run6d-2026-12-11T1344" --out "$W/evidence/AD-03/chain-receipt.json"`. Công cụ trả mã 1 khi có mắt xích lệch.

## Chuỗi đã đo

| Bước | Bản ghi | Giá trị |
|---|---|---|
| 1. Bản người nhận | `client_reviews` | id `{review['id']}`, phiên bản {review['version']}, digest `{short(review['digest'])}`; khối kế hoạch: bản gốc {review['plan']['revision']}, digest `{short(review['plan']['digest'])}`, {review['plan']['duration_days']} ngày |
| 2. Bản đã QA | `deliverables`, lệnh `c3_qa` | tài liệu `{document['id']}`, revision đã duyệt {document['qa_approved_revision']} trên {document['qa_revision']} lần lưu, digest `{short(document['qa_approved_digest'])}`, trạng thái `{document['status']}` |
| 3. Lượt tạo | `workforce_runs`, lệnh `c3_queue` | run `{run['id']}`, {len(run['checkpoints'])} checkpoint, {len(attempts)} lần gọi mô hình ({tokens_in} token vào, {tokens_out} ra), trọng số `{short(ev['model']['model_sha256'])}`; manifest `{manifest['id']}` digest `{short(manifest['digest'])}`; release `{short(registry['manifest_digest'])}` |
| 4. Kế hoạch đã duyệt | lệnh `campaign_plan`, `campaign_plan_approve`, `c3_commission` | kế hoạch `{plan['id']}`, bản gốc {plan['revision']}, digest `{short(plan['digest'])}`, trạng thái duyệt `{approval['status']}` |

Các id và digest rút gọn ở đây; giá trị đầy đủ nằm trong biên nhận của công cụ.

## Mắt xích đã kiểm và còn thiếu

Kết quả: {counts['verified']} đã kiểm, {counts['missing']} thiếu, {counts['mismatch']} lệch.

| Mắt xích | Trạng thái | Ghi chú |
|---|---|---|
{chr(10).join(rows)}

## Mắt xích còn thiếu, giải thích

1. **Văn bản tới tay khách không lần về được mô hình.** Bi tập đã thay cả {ev['fields_replaced_by_editor']} trường do mô hình viết bằng đề xuất tất định của Studio trước khi QA. Chuỗi này chứng minh truy nguồn và bàn giao của một tài liệu, không chứng minh năng lực của mô hình.
2. **Run không phản ánh kết quả.** Tài liệu đã được duyệt và chia sẻ nhưng run vẫn ở `awaiting_qa`. Người lần chuỗi phải đi qua trường của tài liệu, không qua trạng thái run.
3. **Khách không mở được kế hoạch.** Bản chia sẻ nêu id, revision, digest, mục tiêu và thời hạn của kế hoạch; kế hoạch do agency duyệt nên người nhận không đọc được nội dung kế hoạch.
4. **Màn bàn giao nội bộ chưa đủ chuỗi.** Khối `provenance` của `GET …/content-handoff` có brief, run, tài liệu, manifest, chữ ký và biên nhận QA, nhưng không có kế hoạch đã duyệt, biên nhận xếp việc và bản người nhận. Reviewer hiện phải dùng công cụ kiểm chuỗi hoặc tra trực tiếp.
5. **Một lần chạy, dữ liệu tổng hợp.** Chỉ một kế hoạch của fixture Hà Nội trên lab; chưa nói được gì về độ ổn định (AD-25) hay ngành khác.

## Thách thức dành cho người phản biện

(1) Toàn bộ bằng chứng do một mô hình, một phiên tạo và tự kiểm; chưa có reviewer độc lập. (2) Model là model trình diễn 0.5B và phần việc của nó đã bị thay hết trước khi bàn giao. (3) Công cụ kiểm chuỗi dùng quyền đọc của danh tính migration trong lab, không phải quyền của một reviewer thật. (4) Ba mắt xích thiếu ở trên là thiếu thật của sản phẩm, không phải của công cụ. (5) Chữ ký từng nhóm được kiểm bằng sự có mặt trong quyết định QA, chưa kiểm lại digest tài sản của từng chữ ký ở đây. (6) Bộ PostgreSQL đầy đủ và các kiểm tra nâng cấp chưa chạy lại với lược đồ 27. (7) Chưa có phép thử âm ở cấp SQL cho chính sách chèn khối kế hoạch.
"""
(REPO / "docs" / "AMC-STRATEGY-PROVENANCE-EVIDENCE.md").write_text(text, encoding="utf-8", newline="\n")
print("written; counts", counts, "| suite", passed, skipped, subtests, secs)
