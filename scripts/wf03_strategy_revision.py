"""D2.1, synthetic Vietnamese editor study. D2 remains available as a paired control."""
from copy import deepcopy

from scripts import wf03_strategy_decisions as d2


def compare_manifest(workspace, manifest_id, expected_digest, brief, card, card_digest, context, context_digest):
    arms = d2.compare_manifest(workspace, manifest_id, expected_digest, brief, card, card_digest, context, context_digest)
    return {**arms, "D2.1": _revise(arms["D2"], context, card)}


def _revise(previous, context, card):
    """Pure rendering after scope, brief, source revisions, coding and authority were checked by D2."""
    row = deepcopy(previous)
    analysis, studio = row["analysis"], row["studio"]
    basis = {b["role"]: b for b in analysis["basis"]}
    term, episode, counter = (basis[k] for k in ("supplier_term", "observed_episode", "counter_observation"))
    limits = " ".join(term["qualifiers"])
    fields, roles, cta = term["quote"], context["role_note"], context["cta"]
    method = analysis["method"]
    if analysis["status"] == "HOLD":
        recovery = (f"HOLD. {roles} Xin mã yêu cầu và ghi chú gốc được phép đọc. Đối chiếu xem hai ghi chú thuộc "
                    "cùng hay khác yêu cầu, nhu cầu cụ thể và người giữ bước tiếp. Chỉ tiếp tục khi truy được "
                    "phiếu và xác nhận trở ngại. Trong lúc chờ chỉ dùng điều kiện nhà cung cấp và giá đã duyệt. "
                    f"{fields} {limits}")
        analysis["otherwise"] = recovery
        studio["strategy"]["execution"] = recovery + f" CTA trong brief để editor tham khảo: {cta}"
        test = "Chưa đủ bằng chứng để lập giả thuyết thử nghiệm. Chờ làm rõ HOLD trước khi đề xuất kiểm tra."
    else:
        focus = card["observation"]["focus"]
        routes = analysis["switch"]
        if method == "use_case_vs_fit_test":
            # A buyer can select a purpose, while only a newly authorized source can change the technical terms.
            analysis["question"] = (f"Ở lần mua gần nhất, tiêu chí «{focus}» quyết định chọn hàng hay người mua "
                                    f"cần cho mục đích khác như ghi nhận «{counter['quote']}»? "
                                    f"Phiếu cần ghi gì và ai xác nhận kết quả thử? {fields} {limits}")
            conditions = ("Tiêu chí thử trên mẫu quyết định lựa chọn của người mua.",
                          "Người mua xác nhận mục đích sử dụng khác; điều kiện thử của nhà cung cấp vẫn áp dụng.")
            actions = (f"Lập phiếu thử gắn với RFQ, ghi mẫu, mục đích, tiêu chí cần kiểm và để kết quả trống. {fields}",
                       f"Lập RFQ ghi mục đích và các trường do nhà cung cấp yêu cầu. {fields} "
                       "Đính kèm yêu cầu thử; thay đổi phạm vi thử phải có nguồn kỹ thuật mới được duyệt.")
            explanations = (f"Có thể tiêu chí «{focus}» quyết định việc mua.",
                            f"Có thể mục đích trong ghi nhận «{counter['quote']}» chi phối yêu cầu này. {limits}")
            test = "Giả thuyết nội bộ: phân biệt mục đích giúp lập RFQ đủ trường và chỉ ra phép thử cần xác nhận. Kết quả thử còn trống."
            studio["strategy"]["positioning"] = f"Chọn nội dung RFQ theo mục đích sử dụng; cả hai nhánh giữ điều kiện kỹ thuật. {fields} {limits}"
        elif method == "comparable_cost_vs_flexibility":
            align = (f"Xác nhận cùng số lượng, phạm vi, đơn vị, kỳ báo giá và hạng mục loại trừ. {fields} {limits} "
                     "Nếu chưa tương đương hoặc chưa đủ hai báo giá, HOLD kết luận chi phí.")
            analysis["question"] = (f"{align} Tần suất trong từng kỳ có ổn định hay biến động theo mùa? "
                                    "Điều khoản đổi lịch hoặc hủy nào có thể đổi quyết định?")
            conditions = ("Sau khi chuẩn hóa, nhu cầu ổn định trong kỳ.", "Sau khi chuẩn hóa, nhu cầu biến động theo kỳ hoặc theo mùa.")
            actions = (f"{align} Xin hai báo giá trên cùng lịch sử dụng. Để trống tổng chi phí đến khi nhận đủ.",
                       f"{align} Xin cả hai báo giá theo từng kịch bản tần suất, kèm điều kiện thay đổi và hủy.")
            explanations = ("Có thể nhu cầu ổn định nên tổng chi phí trên cùng phạm vi là tiêu chí chọn.",
                            "Có thể tần suất biến động nên điều kiện linh hoạt ảnh hưởng lựa chọn.")
            test = "Giả thuyết nội bộ: sau khi chuẩn hóa phạm vi, tần suất ổn định ưu tiên so tổng chi phí; tần suất biến động cần so cả chi phí và điều kiện đổi lịch. Chờ hai báo giá."
        else:
            conditions = tuple(route["observed"] for route in routes)
            explanations = None
            if method == "observed_use_vs_technical_fit":
                actions = (f"Soạn walkthrough cho bước «{focus}». Ghi đầu vào, vị trí và bước dừng trên cấu hình đã xác minh. {fields}",
                           f"Soạn phiếu kiểm với mã thiết bị/mẫu, cấu hình và kết quả để trống. {fields}")
                test = f"Giả thuyết nội bộ: walkthrough giúp xử lý vướng ở «{focus}»; phiếu kiểm phù hợp khi thiếu bằng chứng tương thích. Lịch hẹn không chứng minh hiệu năng."
            elif method == "input_vs_authority":
                actions = (f"Soạn mẫu phiếu có ô cho từng dữ liệu trong nguồn: {fields} Đánh dấu phần còn thiếu liên quan đến «{focus}».",
                           f"Soạn phiếu chuyển xác nhận, đính kèm tài liệu hoặc mã đã có. Đối chiếu trạng thái «{counter['quote']}» trước khi chuyển.")
                test = f"Giả thuyết nội bộ: bổ sung trường liên quan đến «{focus}» giúp phiếu thiếu dữ liệu; phiếu đã đủ cần xác nhận đúng người."
            elif method == "operation_vs_permission":
                actions = (f"Soạn walkthrough cho «{focus}» trên phiên bản được phép. {fields}",
                           f"Soạn phiếu xin phép thay đổi, kèm phiên bản, người giữ bước duyệt và phạm vi. {fields}")
                test = f"Giả thuyết nội bộ: walkthrough giải quyết thao tác «{focus}»; khi quyền thay đổi còn thiếu, phiếu xin duyệt mới giải quyết được bước chờ."
            else:
                raise ValueError("Unsupported reviewed decision method")
        if explanations:
            analysis["hypotheses"] = [dict(kind="hypothesis", text=h, context=[source["handle"], term["handle"]])
                                      for h, source in zip(explanations, (episode, counter), strict=True)]
            studio["research"].update(research_question=analysis["question"],
                                      hypothesis="\n".join(h["text"] for h in analysis["hypotheses"]))
        analysis["switch"] = [dict(observed=c, editor_action=f"{a} {limits} {roles} Bước của người mua: {cta}")
                              for c, a in zip(conditions, actions, strict=True)]
        studio["strategy"]["execution"] = "\n".join(f"{r['observed']} {r['editor_action']}" for r in analysis["switch"])
        studio["strategy"]["execution"] += "\nEditor chuẩn bị bản nội bộ. Content chờ QA và quyền bàn giao."
    contract = row["measurement"]["contract"]
    gate = (f"Chỉ sau khi cấp quyền riêng mới dùng định nghĩa {contract['business_outcome']} "
            f"trong cửa sổ {contract['window_days']} ngày." if contract
            else "no_approved_primary. Chưa được bắt đầu phép đo hoặc báo cáo KPI.")
    studio["measurement"]["test_hypothesis"] = f"{test} {gate}"
    return row
