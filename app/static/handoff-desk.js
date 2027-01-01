/* What the customer answered to each shared document: once on the handoff screen, once next to the runs. Values are written as text only. */
function createHandoffDesk(documentsHost, runsHost, api, openDraft, reload, openReview) {
  let request = 0, scope;
  const typed = new Map(); // what a person wrote in a form, by the version it answers: a redraw puts it back
  const answered = ['customer_deadline_passed', 'returned_by_customer', 'share_cancelled'];
  const refusals = [
    ['This document was already sent again', 'Một người khác vừa gửi lại tài liệu này. Hãy làm mới để xem bản đang chờ khách.'],
    ['The customer', 'Khách đã duyệt hoặc vẫn còn hạn trả lời bản này. Hãy làm mới để xem trạng thái mới.'],
    ['The document was edited', 'Nội dung đã được sửa sau lần gửi. Bản sửa cần QA rồi chia sẻ như bình thường.'],
    ['The document is not the one you read', 'Tài liệu đã đổi sau khi bạn mở màn hình. Hãy làm mới rồi đọc lại.'],
    ['Deadline must be in the future', 'Hạn trả lời phải ở sau thời điểm này.']
  ];
  const states = {
    awaiting_qa:'Chờ QA', editing:'Đang sửa', returned_by_qa:'QA trả lại', qa_approved:'Đã qua QA, chưa gửi bản mới',
    with_customer:'Chờ khách quyết định', customer_deadline_passed:'Quá hạn, khách chưa trả lời', customer_approved:'Khách đã duyệt',
    returned_by_customer:'Khách trả lại để sửa', share_cancelled:'Đã hủy bản gửi'
  };
  const decisions = {approved:'Khách đã duyệt', changes_requested:'Khách yêu cầu sửa', rejected:'Khách từ chối'};
  const next = {
    with_customer:'Việc tiếp theo: chờ khách trả lời.', customer_deadline_passed:'Việc tiếp theo: liên hệ khách, rồi quản trị viên gửi lại đúng bản này. Nếu cần sửa nội dung thì sửa và gửi QA.',

    share_cancelled:'Việc tiếp theo: quản trị viên gửi lại đúng bản này, hoặc sửa nội dung và gửi QA.', editing:'Việc tiếp theo: hoàn tất bản sửa rồi gửi QA.',
    returned_by_qa:'Việc tiếp theo: sửa theo ghi chú của QA.', awaiting_qa:'Việc tiếp theo: chờ người QA độc lập.',
    qa_approved:'Việc tiếp theo: quản trị viên chia sẻ phiên bản mới.'
  };
  const tones = {customer_approved:'done', with_customer:'active'};
  const when = value => new Date(value).toLocaleString('vi-VN');
  const version = item => 'phiên bản ' + item.version + (item.revision ? ' (lần lưu ' + item.revision + ')' : '') + (item.same_as ? ', cùng nội dung với phiên bản ' + item.same_as : '');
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
    if (row.sent && row.decision?.current) add(box, 'p', 'Đã gửi ' + version(row.sent) + ' lúc ' + when(row.sent.at));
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
      if (sent?.review_id !== row.sent?.review_id) {
        add(body, 'p', 'Bản gửi đã thay đổi. Hãy làm mới để xem nguồn gốc.');
        return;
      }
      add(body, 'p', !plan ? 'Kế hoạch: tài liệu này không được làm từ một kế hoạch chiến dịch.'
        : plan.approval ? 'Kế hoạch đã duyệt: bản ' + plan.revision + ', duyệt lúc ' + when(plan.approval.at) + '. Mục tiêu: ' + plan.objective
        : 'Kế hoạch: bản ' + plan.revision + '. Vai trò của bạn không đọc được quyết định duyệt.');
      add(body, 'p', dispatch ? 'Giao việc cho đội ngũ AI: ' + when(dispatch.at) + ', biên nhận ' + dispatch.receipt_id.slice(0, 8)
        : 'Giao việc cho đội ngũ AI: không có biên nhận mà bạn đọc được.');
      if (sent) add(body, 'p', 'Bản khách nhận: ' + version(sent) + ', gửi lúc ' + when(sent.at) + ', dấu nội dung ' + sent.digest.slice(0, 12));
    }
    box.ontoggle = () => { if (box.open && !body.childElementCount) void load(); };
  }
  function sendAgain(parent, row, tenant, role) {
    const sent = row.sent, kept = typed.get(sent.review_id) || {deadline:'', message:'', open:false};
    const box = add(parent, 'details');
    add(box, 'summary', 'Gửi lại đúng bản này');
    box.open = kept.open;
    const form = add(box, 'form');
    add(form, 'p', 'Khách nhận lại đúng nội dung của lần lưu ' + sent.revision + '. Không có phiên bản nội dung mới và không cần QA lại. Khách đọc được lời nhắn của bạn.');
    const control = (tag, label, value) => {
      const node = add(add(form, 'label', label), tag);
      node.value = value; node.required = true;
      return node;
    };
    const deadline = control('input', 'Hạn trả lời mới (giờ của máy bạn)', '');
    deadline.type = 'datetime-local'; deadline.value = kept.deadline;
    const message = control('textarea', 'Lời nhắn cho khách (ít nhất 5 ký tự)', kept.message);
    message.minLength = 5; message.maxLength = 1000;
    const keep = () => typed.set(sent.review_id, Object.assign(kept, {deadline:deadline.value, message:message.value, open:box.open}));
    form.oninput = keep; box.ontoggle = keep;
    for (const node of [deadline, message]) if (node.value) node.dispatchEvent(new Event('input', {bubbles:true})); // still unsaved for the guard
    const send = add(form, 'button', 'Gửi lại cho khách'), said = add(form, 'p');
    send.type = 'submit'; said.setAttribute('role', 'alert');
    form.onsubmit = async event => {
      event.preventDefault();
      if (send.disabled) return;
      said.textContent = ''; said.className = '';
      const body = {expected_revision:sent.revision, digest:sent.digest, expires_at:new Date(deadline.value).toISOString(), message:message.value};
      const signature = JSON.stringify(body);
      if (kept.signature !== signature) Object.assign(kept, {signature, key:crypto.randomUUID()}); // the same request after a lost answer is one sending
      send.disabled = true;
      const ticket = request;
      try { await api('/api/tenants/' + tenant + '/reviews/' + encodeURIComponent(sent.review_id) + '/resend', 'POST', {...body, request_key:kept.key}); }
      catch (error) {
        said.className = 'handoff-refusal';
        said.textContent = 'Chưa gửi lại được. ' + (refusals.find(([start]) => String(error.message).startsWith(start))?.[1] || error.message);
        send.disabled = false;
        return;
      }
      typed.delete(sent.review_id);
      form.oninput = box.ontoggle = null;
      if (ticket !== request && !form.isConnected) return; // another workspace or a redraw took the place
      form.dispatchEvent(new CustomEvent('amc-saved', {bubbles:true}));
      if (!await Promise.resolve(reload?.()).catch(() => false)) await show(tenant, role);
      [...documentsHost.querySelectorAll('.handoff-row')].find(item => item.dataset.document === row.document.id)?.focus();
    };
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
      item.dataset.document = row.document.id; item.tabIndex = -1;
      const head = add(item, 'h4', row.document.title + ' ');
      const chip = add(head, 'span', states[row.state]);
      chip.className = 'state-chip';
      chip.dataset.tone = tones[row.state] || 'attention';
      add(item, 'small', scope.document(row.document));
      if (byRun) add(item, 'p', 'Lượt chạy ' + row.run.id.slice(0, 8));
      if (row.sent && !row.decision?.current) add(item, 'p', 'Đã gửi ' + version(row.sent) + ' lúc ' + when(row.sent.at) + ', hạn trả lời ' + when(row.sent.expires_at));
      const answer = row.decision;
      if (answer) {
        add(item, 'p', (answer.current ? '' : 'Lần trước: ') + decisions[answer.kind] + ' ' + version(answer) + ' lúc ' + when(answer.at)
          + '. Người quyết định: ' + (answer.by.email || 'người đại diện ' + answer.by.id.slice(0, 8)) + ', ' + answer.by.client);
        if (answer.note) add(item, 'p', (answer.kind === 'approved' ? 'Ý kiến: ' : 'Lý do: ') + answer.note).className = 'handoff-reason';
      }
      if (row.returned && role==='viewer') add(item, 'p', 'Biên tập viên sửa theo phản hồi rồi gửi QA.');
      if (next[row.state]) add(item, 'p', next[row.state]);
      if (byRun) continue;
      const actions = add(item, 'div');
      actions.className = 'handoff-actions';
      if (row.sent) button(actions, 'Xem bản đã gửi', () => openReview(row.sent.review_id)).className = 'secondary';
      if (answer && answer.review_id !== row.sent?.review_id)
        button(actions, 'Xem bản khách đã phản hồi', () => openReview(answer.review_id)).className = 'secondary';
      if (row.returned && role !== 'viewer') button(actions, 'Mở bản cần sửa', () => openDraft(row));
      if (answered.includes(row.state) && row.sent.revision && ['owner', 'admin'].includes(role)) sendAgain(item, row, tenant, role);
      origin(item, row, tenant);
    }
    if (more) add(host, 'p', 'Danh sách chỉ hiện 100 tài liệu: bản khách trả lại đứng đầu, sau đó là bản gửi gần nhất.');
  }
  function reset() {
    request++; typed.clear(); scope = null;
    for (const host of [documentsHost, runsHost]) { host.replaceChildren(); host.hidden = true; }
  }
  async function show(tenant, role, current = scope) {
    if (role === 'client_viewer') { reset(); return; }
    scope = current;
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
