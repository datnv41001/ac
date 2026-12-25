/* What the customer answered to each shared document: once on the handoff screen, once next to the runs. Values are written as text only. */
function createHandoffDesk(documentsHost, runsHost, api, openDraft) {
  let request = 0;
  const states = {
    awaiting_qa:'Chờ QA', editing:'Đang sửa', returned_by_qa:'QA trả lại', qa_approved:'Đã qua QA, chưa gửi bản mới',
    with_customer:'Chờ khách quyết định', customer_deadline_passed:'Quá hạn, khách chưa trả lời', customer_approved:'Khách đã duyệt',
    returned_by_customer:'Khách trả lại để sửa', share_cancelled:'Đã hủy bản gửi'
  };
  const decisions = {approved:'Khách đã duyệt', changes_requested:'Khách yêu cầu sửa', rejected:'Khách từ chối'};
  const next = {
    with_customer:'Việc tiếp theo: chờ khách trả lời.', customer_deadline_passed:'Việc tiếp theo: liên hệ khách, sau đó lưu lại, gửi QA và chia sẻ phiên bản mới.',
    returned_by_customer:'Việc tiếp theo: biên tập viên sửa theo lý do trên, gửi QA rồi chia sẻ phiên bản mới.',
    share_cancelled:'Việc tiếp theo: lưu bản sửa và gửi QA trước khi chia sẻ lại.', editing:'Việc tiếp theo: hoàn tất bản sửa rồi gửi QA.',
    returned_by_qa:'Việc tiếp theo: sửa theo ghi chú của QA.', awaiting_qa:'Việc tiếp theo: chờ người QA độc lập.',
    qa_approved:'Việc tiếp theo: quản trị viên chia sẻ phiên bản mới.'
  };
  const tones = {customer_approved:'done', with_customer:'active'};
  const when = value => new Date(value).toLocaleString('vi-VN');
  const version = item => 'phiên bản ' + item.version + (item.revision ? ' (lần lưu ' + item.revision + ')' : '');
  function add(parent, tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    parent.append(node);
    return node;
  }
  function button(parent, label, run) {
    const node = add(parent, 'button', label);
    node.type = 'button';
    node.onclick = run;
    return node;
  }
  function origin(parent, row, tenant) {
    const box = add(parent, 'details');
    add(box, 'summary', 'Nguồn gốc của bản đã gửi');
    const body = add(box, 'div');
    async function load() {
      body.replaceChildren();
      add(body, 'p', 'Đang tải nguồn gốc…');
      let trace;
      try { trace = (await api('/api/tenants/' + tenant + '/deliverables/' + encodeURIComponent(row.document.id) + '/handoff')).provenance; }
      catch {
        body.replaceChildren();
        add(body, 'p', 'Chưa tải được nguồn gốc.');
        button(body, 'Thử lại', load);
        return;
      }
      body.replaceChildren();
      const plan = trace.plan, dispatch = trace.dispatch, sent = trace.recipient_version;
      add(body, 'p', !plan ? 'Kế hoạch: tài liệu này không được làm từ một kế hoạch chiến dịch.'
        : plan.approval ? 'Kế hoạch đã duyệt: bản ' + plan.revision + ', duyệt lúc ' + when(plan.approval.at) + '. Mục tiêu: ' + plan.objective
        : 'Kế hoạch: bản ' + plan.revision + '. Vai trò của bạn không đọc được quyết định duyệt.');
      add(body, 'p', dispatch ? 'Giao việc cho đội ngũ AI: ' + when(dispatch.at) + ', biên nhận ' + dispatch.receipt_id.slice(0, 8)
        : 'Giao việc cho đội ngũ AI: không có biên nhận mà bạn đọc được.');
      if (sent) add(body, 'p', 'Bản khách nhận: ' + version(sent) + ', gửi lúc ' + when(sent.at) + ', dấu nội dung ' + sent.digest.slice(0, 12));
    }
    box.ontoggle = () => { if (box.open && !body.childElementCount) void load(); };
  }
  function draw(host, rows, tenant, role, more, byRun) {
    host.hidden = false;
    host.replaceChildren();
    const title = add(host, 'h3', byRun ? 'Kết quả sau khi giao khách' : 'Phản hồi của khách về bản đã gửi');
    title.id = host.id + '-title';
    if (!rows.length) add(host, 'p', byRun ? 'Chưa có lượt chạy nào được giao cho khách.' : 'Chưa có tài liệu nào được gửi cho khách.');
    for (const row of rows) {
      const item = add(host, 'article');
      item.className = 'handoff-row';
      const head = add(item, 'h4', row.document.title + ' ');
      const chip = add(head, 'span', states[row.state]);
      chip.className = 'state-chip';
      chip.dataset.tone = tones[row.state] || 'attention';
      if (byRun) add(item, 'p', 'Lượt chạy ' + row.run.id.slice(0, 8));
      if (row.sent) add(item, 'p', 'Đã gửi ' + version(row.sent) + ' lúc ' + when(row.sent.at) + ', hạn trả lời ' + when(row.sent.expires_at));
      const answer = row.decision;
      if (answer) {
        add(item, 'p', (answer.current ? '' : 'Lần trước: ') + decisions[answer.kind] + ' ' + version(answer) + ' lúc ' + when(answer.at)
          + '. Người quyết định: ' + (answer.by.email || 'người đại diện ' + answer.by.id.slice(0, 8)) + ', ' + answer.by.client);
        if (answer.note) add(item, 'p', (answer.kind === 'approved' ? 'Ý kiến: ' : 'Lý do: ') + answer.note).className = 'handoff-reason';
      }
      if (next[row.state]) add(item, 'p', next[row.state]);
      if (byRun) continue;
      if (row.returned && role !== 'viewer') button(item, 'Mở bản cần sửa', () => openDraft(row));
      origin(item, row, tenant);
    }
    if (more) add(host, 'p', 'Danh sách chỉ hiện 100 tài liệu: bản khách trả lại đứng đầu, sau đó là bản gửi gần nhất.');
  }
  function reset() {
    request++;
    for (const host of [documentsHost, runsHost]) { host.replaceChildren(); host.hidden = true; }
  }
  async function show(tenant, role) {
    if (role === 'client_viewer') { reset(); return; }
    const ticket = ++request;
    try {
      const list = await api('/api/tenants/' + tenant + '/handoffs');
      if (ticket !== request) return;
      draw(documentsHost, list.items, tenant, role, list.more, false);
      draw(runsHost, list.items.filter(row => row.run), tenant, role, list.more, true);
    } catch {
      if (ticket !== request) return;
      for (const host of [documentsHost, runsHost]) {
        host.hidden = false;
        host.replaceChildren();
        add(host, 'p', 'Chưa tải được phản hồi của khách.');
        button(host, 'Thử lại', () => show(tenant, role));
      }
    }
  }
  return {show, reset};
}
