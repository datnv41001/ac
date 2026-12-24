"""Run 78: register the webhook page in the three shared files of the single-page app, keeping the line-ending style of each
file (they are CRLF in this working copy). Every anchor must be found exactly once.
Usage: r78_patch.py <repo>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
EOL = "\r\n"


def patch(name, pairs):
    path = repo / name
    text = path.read_bytes().decode("utf-8")
    assert text.count(EOL) == text.count("\n"), (name, "not pure CRLF")
    for old, new in pairs:
        assert text.count(old) == 1, (name, text.count(old), old[:70])
        text = text.replace(old, new)
    path.write_bytes(text.encode("utf-8"))
    print(f"patched {name}: {len(pairs)} places")


patch("app/static/index.html", [
    (f'  <script src="/static/influence-desk.js" defer></script>{EOL}',
     f'  <script src="/static/influence-desk.js" defer></script>{EOL}'
     f'  <link rel="stylesheet" href="/static/webhook-desk.css">{EOL}'
     f'  <script src="/static/webhook-desk.js" defer></script>{EOL}'),
    (f'<span>Brief truyền thông và quyền duyệt</span></a>{EOL}',
     f'<span>Brief truyền thông và quyền duyệt</span></a>{EOL}'
     f'        <a href="#/webhooks" data-route="webhooks" class="nav staff-nav" aria-label="Điểm nhận webhook và sự kiện" title="Điểm nhận webhook và sự kiện">'
     f'<svg class="icon" aria-hidden="true" focusable="false"><use href="/static/interface-icons.svg#webhooks"/></svg>'
     f'<span>Điểm nhận webhook và sự kiện</span></a>{EOL}'),
    (f'          <div id="influence-list"></div>{EOL}        </section>{EOL}',
     f'          <div id="influence-list"></div>{EOL}        </section>{EOL}'
     f'        <section id="webhook-desk" data-screen="webhooks" class="panel" aria-labelledby="webhook-title" hidden>{EOL}'
     f'          <h2 id="webhook-title">Điểm nhận webhook và sự kiện</h2>{EOL}'
     f'          <p>Nhà cung cấp báo kết quả về điểm nhận của agency. Mỗi sự kiện có chữ ký được ghi đúng một lần kèm một hiệu ứng; '
     f'gửi lại hoặc gửi hỏng không làm số tiền, số bài đăng, số thư hay số hóa đơn tăng hai lần.</p>{EOL}'
     f'          <details id="webhook-new">{EOL}'
     f'            <summary>Lập điểm nhận</summary>{EOL}'
     f'            <form id="webhook-form"></form>{EOL}'
     f'          </details>{EOL}'
     f'          <div id="webhook-secret" class="panel" role="group" aria-labelledby="webhook-secret-title" hidden></div>{EOL}'
     f'          <p id="webhook-notice" role="status" aria-live="polite"></p>{EOL}'
     f'          <div class="webhook-columns">{EOL}'
     f'            <section class="webhook-column" aria-labelledby="webhook-endpoints-title">{EOL}'
     f'              <h3 id="webhook-endpoints-title">Điểm nhận</h3>{EOL}'
     f'              <div id="webhook-list"></div>{EOL}'
     f'            </section>{EOL}'
     f'            <section class="webhook-column" aria-labelledby="webhook-events-title">{EOL}'
     f'              <div class="webhook-column-head">{EOL}'
     f'                <h3 id="webhook-events-title">Sự kiện đã nhận</h3>{EOL}'
     f'                <button type="button" id="webhook-reload">Đọc lại</button>{EOL}'
     f'              </div>{EOL}'
     f'              <div id="webhook-events"></div>{EOL}'
     f'            </section>{EOL}'
     f'          </div>{EOL}'
     f'        </section>{EOL}'),
])
patch("app/static/app.js", [
    (f"  const influenceDesk = createInfluenceDesk(api);{EOL}",
     f"  const influenceDesk = createInfluenceDesk(api);{EOL}  const webhookDesk = createWebhookDesk(api);{EOL}"),
    (f"    influenceDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId,state.readOnly ? [] : state.brands);{EOL}",
     f"    influenceDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId,state.readOnly ? [] : state.brands);{EOL}"
     f"    webhookDesk.scope(state.tenantId,state.role,state.userId);{EOL}"),
])
patch("app/static/interface-icons.svg", [
    (f'<symbol id="influence" viewBox="0 0 24 24"><path d="M3 10v4l4 1 12 5V4L7 9l-4 1zM19 9a4 4 0 0 1 0 6M8 15l1 6h3l-1-5"/></symbol>{EOL}',
     f'<symbol id="influence" viewBox="0 0 24 24"><path d="M3 10v4l4 1 12 5V4L7 9l-4 1zM19 9a4 4 0 0 1 0 6M8 15l1 6h3l-1-5"/></symbol>{EOL}'
     f'<symbol id="webhooks" viewBox="0 0 24 24"><circle cx="12" cy="5" r="2.2"/><circle cx="5" cy="19" r="2.2"/><circle cx="19" cy="19" r="2.2"/>'
     f'<path d="M11 6.9 5.9 16.9M13 6.9l5.1 10"/></symbol>{EOL}'),
])
