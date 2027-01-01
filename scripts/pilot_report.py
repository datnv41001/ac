def budget_summary(budget, metric, money):
    """Remaining balances exclude the pending estimate. Never echo raw issue strings."""
    plan = budget["pending"]
    minutes, vnd = budget["remaining_minutes"], budget["remaining_vnd"]
    status = budget["status"]
    label = {
        "within_limit": "Trong hạn mức mô phỏng",
        "exhausted": "Đã chạm hạn mức",
        "blocked": "Tạm dừng · Kiểm tra hạn mức",
    }[status]
    tone = '' if status == "within_limit" else ' data-tone="attention"'
    if plan:
        first = (
            metric("Công hiện còn", f"{minutes:d} phút")
            + metric("Ngân sách hiện còn", money(vnd))
        )
        minutes -= plan["work_minutes"]
        vnd -= plan["total_cost_vnd"]
        note = (f'Dự toán bản {plan["revision"]:d} · {plan["work_minutes"]:d} phút · '
                f'{money(plan["total_cost_vnd"])}')
    else:
        first = (
            metric("Công đã dùng", f'{budget["limit_minutes"] - minutes:d} phút')
            + metric("Chi phí đã ghi", money(budget["limit_vnd"] - vnd))
        )
        note = f'Hạn mức · {budget["limit_minutes"]:d} phút · {money(budget["limit_vnd"])}'
    work_label = "Công sau dự toán" if plan else "Công còn lại"
    cost_label = "Tiền sau dự toán" if plan else "Ngân sách còn lại"
    balance = (
        metric("Vượt công" if minutes < 0 else work_label, f"{abs(minutes):d} phút")
        + metric("Vượt ngân sách" if vnd < 0 else cost_label, money(abs(vnd)))
    )
    if budget["issues"]:
        ref, reason = budget["issues"][0].rsplit(".", 1)
        number = plan["revision"] if ref == "plan" else budget["balances"][int(ref.split(".")[1]) - 1]["revision"]
        message = {
            "estimated_work": "Dự toán vượt công", "estimated_cost": "Dự toán vượt ngân sách",
            "actual_work": "Công đã vượt trần", "actual_cost": "Chi phí đã vượt trần",
            "exhausted": "Đã hết hạn mức",
        }[reason]
        label = f"Tạm dừng · Bản {number:d} · {message}"
    return (f'<p class="state-chip"{tone}>{label}</p><p>{note}</p>'
            f'<dl class="summary">{first}{balance}</dl>')


def repair_summary(result, failures):
    """Display revision numbers and fixed labels only, with a row per original finding."""
    states = {"continued": "QA giữ bản sửa", "verified": "Đã duyệt lại", "open": "Chờ xác minh", "planned": "Đã lập kế hoạch",
              "unrelated": "Còn tiêu chí chưa xử lý", "failed": "Bản sửa chưa đạt QA", "waiting": "Chờ duyệt lại"}
    fields = {
        "title": "Tiêu đề", "audience": "Đối tượng", "use_case": "Tình huống",
        "steps": "Các bước", "limitations": "Điều kiện áp dụng", "wording": "Diễn đạt",
        "cta": "Hành động tiếp theo", "choices": "Cách trình bày", "locale": "Ngôn ngữ",
    }
    parts = []
    for trace in result.get("repairs", []):
        findings = trace["findings"]
        count = sum(f["verified"] is True for f in findings)
        label = states[trace["status"]]
        parts.append(
            f'<details class="item"><summary>Sửa lỗi bản {trace["from_revision"]:d} → {trace["to_revision"]:d}'
            f' · {label} · {count}/{len(findings)} lỗi đã xác minh</summary><dl>'
        )
        for fault in findings:
            status = "Đã xác minh" if fault["verified"] is True else "Chưa xác minh"
            if "carry_to" in fault:
                status = f'Chuyển sang lỗi {fault["carry_to"]:d} của bản {trace["to_revision"]:d}'
            parts.append(
                f'<div><dt>Lỗi {fault["number"]:d} · {fields[fault["field"]]}</dt>'
                f'<dd>{failures[fault["code"]]}<br>{status}</dd></div>'
            )
        parts.append("</dl></details>")
    return "".join(parts)


def qa_summary(result):
    """Show only verified numeric fields and fixed labels, never evidence or aliases."""
    reviews = result.get("qa_reviews")
    if not reviews:
        return ""
    names = ("Hoàn cảnh và mục đích", "Trình tự và định dạng", "Tính đúng với nguồn P1", "Điều kiện áp dụng",
             "Đúng đối tượng", "Hành động tiếp theo", "Hiển thị trên thiết bị", "Truy nguồn")
    reasons = {
        "critical": "Lỗi nghiêm trọng", "decision": "QA chưa duyệt", "criteria": "Tiêu chí chưa đạt",
        "obligations": "Thiếu yêu cầu bắt buộc", "source": "Chưa xác minh nguồn",
        "cta": "Hành động chưa đúng", "timing": "Cần kiểm tra thời gian",
    }

    failures = {
        "fact": "Sai dữ kiện", "steps": "Sai bước", "qualifier": "Sai điều kiện áp dụng",
        "cta": "Hành động vượt quyền", "source": "Nguồn chưa được phép",
        "disclosure": "Lộ dữ liệu", "unsafe": "Thao tác không an toàn",
    }

    def score(value):
        return "Chưa quan sát" if value is None else f"{value:d}/2"

    ready = result.get("handoff_ready")
    failed = next((r for r in reversed(reviews) if r["issues"] and "resolved_by" not in r), None)
    label = "Có thể bàn giao Sales · Mô phỏng" if ready else "Đã đối chiếu phiếu QA"
    if result.get("repair_plan_ready"):
        label = "Có thể lập kế hoạch sửa · Chưa bàn giao"
    elif failed:
        label = f'Tạm giữ · Bản {failed["revision"]:d} · {reasons.get(failed["issues"][0], "Cần kiểm tra QA")}'
    elif ready is False:
        label = "Tạm giữ · Kiểm tra hạn mức"
    tone = ' data-tone="attention"' if failed or ready is False else ""
    parts = [f'<p class="state-chip"{tone}>{label}</p>']
    parts.append(repair_summary(result, failures))
    for row in reviews:
        labels = [failures[code] for code in row["hard_failures"]]
        labels.extend(reasons[code] for code in row["issues"] if code != "critical")
        if "resolved_by" in row:
            labels = [f'Đã xử lý ở bản {row["resolved_by"]:d}']
        issues = " · ".join(labels)
        parts.append(f'<details class="item"><summary>QA bản {row["revision"]:d} · {issues or "10 mục"}</summary><dl>')
        for i, (name, qa, reader) in enumerate(zip(names, row["scores"], row["reader_scores"], strict=True), 1):
            parts.append(f'<div><dt>{i}. {name}</dt><dd>QA {score(qa)}<br>Người đọc · {score(reader)}</dd></div>')
        reader_note = "Chưa quan sát"
        if row["reader_completed"] is not None:
            outcome = "Hoàn tất" if row["reader_completed"] else "Chưa hoàn tất"
            reader_note = f'Đọc {row["read_minutes"]} phút · Làm {row["task_minutes"]} phút · {outcome}'
        decision = {"approved": "QA duyệt", "hold": "Tạm giữ", "revise": "Yêu cầu sửa", "rejected": "Từ chối"}[row["decision"]]
        if issues and row["decision"] == "approved":
            decision = "Tạm giữ dù QA duyệt"
        parts.append(
            f'<div><dt>9. Biên tập</dt><dd>{row["changes"]:d} lần sửa · {row["fields"]:d} trường · {row["saves"]:d} lần lưu</dd></div>'
            f'<div><dt>10. Thời gian và quyết định</dt><dd>Soạn {row["edit_minutes"]:d} phút · QA {row["qa_minutes"]:d} phút'
            f'<br>Chờ {row["wait_minutes"]} phút · {reader_note}<br>{decision}</dd></div></dl></details>'
        )
    return "".join(parts)


def ledger_summary(result, metric, money):
    """Show aggregate simulated charges without receipt or source identifiers."""
    ledger = result.get("ledger06")
    if not ledger:
        return ""
    status = "Khớp 16 ô căn cứ Excel" if ledger["workbook_checked"] else "Chưa kiểm Excel"
    trace = "".join(
        metric(f'Bản {entry["revision"]:d}', ", ".join(entry["cells"])) for entry in ledger.get("basis", [])
    )
    if trace and not ledger["workbook_checked"]:
        status = "Đã phân bổ · Chưa kiểm Excel"
    return (
        f'<details class="item"><summary>Sổ 06 · {ledger["lines"]:d} dòng khớp sổ JSON · {status}</summary><dl>'
        + metric("QA giữ trước Sales", money(ledger["held_vnd"]))
        + metric("Sales trả lại", money(ledger["returned_vnd"]))
        + metric("Đã sử dụng", money(ledger["used_vnd"]))
        + trace
        + '</dl><p class="empty">Số liệu mô phỏng, không có giá trị phê duyệt thanh toán.</p></details>'
    )


def render_report(result: dict) -> str:
    """Render the checked pilot result offline. Never echo input fields or diagnostics."""

    def money(value: int) -> str:
        return format(value, ",d").replace(",", ".") + " đ"

    def metric(label: str, value: str) -> str:
        return f'<div class="metric"><dt>{label}</dt><dd>{value}</dd></div>'

    if result["errors"] or (not result["complete"] and "budget" not in result):
        body = (
            '<p class="state-chip" data-tone="attention">Chưa đủ dữ liệu</p>'
            f'<p class="empty">Có {len(result["errors"])} lỗi cần xử lý. '
            "Tạm giữ. Kiểm tra phiên bản, phiếu QA, nguồn và lệnh giao việc.</p>"
        )
        if any(code.startswith("ledger06.") for code in result["errors"]):
            notice = {
                "ledger06.basis": "Kiểm mã căn cứ và phân bổ từng dòng.",
                "ledger06.allocation": "Kiểm phút công và tiền công theo từng chứng từ.",
                "ledger06.empty": "Chưa có chi phí thực tế để đối chiếu.",
                "ledger06.line": "Dòng chi phí thiếu hoặc thừa trường.",
                "ledger06.work_minutes": "Kiểm số phút công.",
                "ledger06.wait_minutes": "Kiểm thời gian chờ.",
                "ledger06.human_cost_vnd": "Kiểm phí nhân công.",
                "ledger06.compute_cost_vnd": "Kiểm phí tính toán.",
                "ledger06.provider_cost_vnd": "Kiểm phí nhà cung cấp.",
                "ledger06.workbook": "Kiểm tệp Excel, mẫu, căn cứ và số tiền.",
                "ledger06.summary": "Kiểm hạn mức và các ô tổng hợp.",
                "ledger06.order": "Kiểm lệnh công việc và cấu trúc sổ.",
                "ledger06.missing": "Thiếu dòng chi phí.",
                "ledger06.duplicate_or_unknown": "Có dòng trùng hoặc ngoài hồ sơ.",
                "ledger06.binding": "Kiểm phiên bản và chứng từ.",
            }.get(result["errors"][0], "Kiểm công, thời gian chờ và từng khoản chi.")
            if "basis_cell" in result:
                notice = f'Ô {result["basis_cell"]} · {notice}'
            location = result.get("ledger_location")
            if location:
                line = f' · Dòng {location["line"]:d}' if location["line"] is not None else ""
                notice = f'Bản {location["revision"]:d}{line} · {notice}'
            body = ('<p class="state-chip" data-tone="attention">Tạm giữ · Sổ 06</p>'
                    f'<p class="empty">{notice}</p>')
    else:
        level = "Chỉ đối chiếu phiếu mô phỏng"
        if result["sources_checked"]:
            level = "Đã đối chiếu bản ghi Guide và RFQ" if result.get("guides_checked", len(result["editions"])) else "Đã đối chiếu RFQ · Chưa có bản Guide"
        if "budget" in result:
            body = qa_summary(result) + budget_summary(result["budget"], metric, money)
            body += ledger_summary(result, metric, money)
            if result["complete"] and result.get("qa_passed") is False:
                level += " · Hậu kiểm QA không đạt"
            elif result["complete"]:
                saved = result["saved_minutes"]
                difference = "Tiết kiệm" if saved > 0 else "Tốn thêm" if saved < 0 else "Chênh lệch"
                level += f" · {difference} {abs(saved):d} phút công"
            body += f'<p class="empty">{level}</p>'
        else:
            saved = result["saved_minutes"]
            difference = "Tiết kiệm" if saved > 0 else "Tốn thêm" if saved < 0 else "Chênh lệch"
            summary = (
                metric("Làm thủ công", f'{result["manual_minutes"]:d} phút')
                + metric("Làm thực tế", f'{result["work_minutes"]:d} phút')
                + metric(difference, f"{abs(saved):d} phút")
                + metric("Chi phí đã ghi", money(result["total_cost_vnd"]))
            )
            body = f'<p class="state-chip">{level}</p><dl class="summary">{summary}</dl>'
        if result["editions"]:
            body += '<h2>Chi tiết từng phiên bản</h2>'
        for edition in result["editions"]:
            status = {"held": "QA giữ trước Sales", "returned": "Trả lại để sửa", "used": "Đã sử dụng"}[edition["state"]]
            details = (
                metric("Thời gian làm", f'{edition["work_minutes"]:d} phút')
                + metric("Chờ", f'{edition["wait_minutes"]:d} phút')
                + metric("Nhân công", money(edition["human_cost_vnd"]))
                + metric("Tính toán", money(edition["compute_cost_vnd"]))
                + metric("Nhà cung cấp", money(edition["provider_cost_vnd"]))
                + metric("Cộng", money(edition["total_cost_vnd"]))
            )
            body += (
                f'<section class="item"><h3>Phiên bản {edition["revision"]:d}'
                f'<span class="state-chip">{status}</span></h3><dl>{details}</dl></section>'
            )

    # Inline the Trời quang tokens needed by a standalone file, including OS dark mode.
    return """<!doctype html>
<html lang="vi"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>WF-06 · Từ bản duyệt đến Sales</title>
<style>
:root{
  color-scheme:light;--sky:#2ea8ff;--sky-soft:#e3f2ff;--sky-deep:#004f96;
  --sun-soft:#fff4d3;--sun-deep:#6b4800;--canvas:#f4f9fe;--paper:#fff;
  --ink:#0b2239;--muted:#435e78;--border:#d8e6f3;
  --font:"Be Vietnam Pro","AMC Fallback",Inter,"Segoe UI",system-ui,sans-serif;
  --petal:28px 28px 28px 10px;--petal-small:14px 14px 14px 5px;
  --lift-2:0 2px 4px #0a3f7a0f,0 18px 40px -18px #0a3f7a4d
}
@media screen and (prefers-color-scheme:dark){
  :root{
    color-scheme:dark;--sky:#4db5ff;--sky-soft:#123f63;--sky-deep:#b5deff;
    --sun-soft:#2b2e24;--sun-deep:#ffe08f;--canvas:#071521;--paper:#0f2334;
    --ink:#f2f8ff;--muted:#b4cbe0;--border:#234259;
    --lift-2:0 2px 4px #0000004d,0 22px 44px -20px #000000b3
  }
}
body{margin:0;padding:clamp(12px,4vw,48px);background:var(--canvas);color:var(--ink);
  font:400 1rem/1.5 var(--font);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.panel{max-width:56rem;margin:auto;padding:clamp(16px,4vw,36px);
  background:var(--paper);box-shadow:var(--lift-2);border-radius:var(--petal)}
h1,h2,h3{line-height:1.3;letter-spacing:-.025em;text-wrap:balance}
h1{font-size:clamp(1.5rem,4vw,2rem);margin:0 0 1.25rem}
h1::before{content:"";display:inline-block;width:.65em;height:.65em;margin-right:.35em;
  background:var(--sky);border-radius:var(--petal-small)}
h2{font-size:1.25rem;margin:1.75rem 0 0}
h3{display:flex;align-items:center;flex-wrap:wrap;gap:.6rem;font-size:1rem;margin:0 0 .8rem}
.state-chip{display:inline-block;padding:.25rem .7rem;border-radius:999px;font-size:.875rem;
  font-weight:600;letter-spacing:normal;background:var(--sky-soft);color:var(--sky-deep);margin:0}
[data-tone=attention]{background:var(--sun-soft);color:var(--sun-deep)}
dl{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.75rem;margin:0}
.summary{grid-template-columns:repeat(4,minmax(0,1fr));padding:1rem;margin-top:1rem;
  background:var(--sky-soft);border-radius:var(--petal-small)}
dt,footer,.empty{color:var(--muted);font-size:.9375rem}
dd{margin:.15rem 0 0;font-weight:600}
.summary dd{font-size:1.15rem;font-weight:700;color:var(--sky-deep)}
.item{padding:1.25rem 0;border-bottom:1px solid var(--border);break-inside:avoid}
footer{margin-top:1rem}
summary{cursor:pointer;font-weight:600}
summary:focus-visible{outline:3px solid var(--sky);outline-offset:3px}
details dl{margin-top:1rem}
details+.state-chip{margin-top:1rem}
@media(max-width:52rem){
  dl,.summary{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:32rem){
  dl,.summary{grid-template-columns:100%}
  .metric{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:0 .5rem}
}
@media print{body,.panel{padding:0;box-shadow:none}}
</style></head>
<body><main class="panel"><h1>WF-06 · Từ bản duyệt đến Sales</h1>
""" + body + """
<footer>Dữ liệu mô phỏng · Phút chờ được ghi riêng. Chi phí chỉ gồm ba nhóm đã nhập.
Báo cáo này không xác nhận nghiệm thu.</footer>
</main></body></html>
"""
