/* Where a document stands, in the same words on every screen that lists runs or handoffs. `version` is the last one sent to the customer. */
function handoffStateName(state, {version, internal, expires_at} = {}) {
  if (state === 'qa_approved') return internal ? 'Đã duyệt, dùng nội bộ' : version ? 'Đã qua QA, chưa gửi bản mới' : 'Đã qua QA, chưa gửi khách';
  if (state === 'customer_deadline_passed' && expires_at) return 'Quá hạn từ ' + new Date(expires_at).toLocaleDateString('vi-VN') + ', khách chưa trả lời';
  return {
    awaiting_qa:'Chờ QA', editing:'Đang sửa', returned_by_qa:'QA trả lại', with_customer:'Chờ khách quyết định',
    customer_deadline_passed:'Quá hạn, khách chưa trả lời', customer_approved:'Khách đã duyệt', returned_by_customer:'Khách trả lại để sửa',
    share_cancelled:'Đã hủy bản gửi'
  }[state] || state;
}
const handoffStateTone = state => ({customer_approved:'done', with_customer:'active'})[state] || 'attention';

/* What the customer answered to each shared document: once on the handoff screen, once next to the runs. Values are written as text only. */
function createHandoffDesk(documentsHost, runsHost, api, openDraft, reload, openReview, unsaved) {
  let request = 0, scope, clients = [], selected = '', response = '', query = '';
  const typed = new Map(); // what a person wrote in a form, by the version it answers: a redraw puts it back
  const answered = ['customer_deadline_passed', 'returned_by_customer', 'share_cancelled'];
  const refusals = [
    ['This document was already sent again', 'Một người khác vừa gửi lại tài liệu này. Hãy làm mới để xem bản đang chờ khách.'],
    ['The customer', 'Khách đã duyệt hoặc vẫn còn hạn trả lời bản này. Hãy làm mới để xem trạng thái mới.'],
    ['The document was edited', 'Nội dung đã được sửa sau lần gửi. Bản sửa cần QA rồi chia sẻ như bình thường.'],
    ['The document is not the one you read', 'Tài liệu đã đổi sau khi bạn mở màn hình. Hãy làm mới rồi đọc lại.'],
    ['Deadline must be in the future', 'Hạn trả lời phải ở sau thời điểm này.']
  ];
  const decisions = {approved:'Khách đã duyệt', changes_requested:'Khách yêu cầu sửa', rejected:'Khách từ chối'};
  const next = {
    with_customer:'Việc tiếp theo: chờ khách trả lời.', customer_deadline_passed:'Việc tiếp theo: liên hệ khách, rồi quản trị viên gửi lại đúng bản này. Nếu cần sửa nội dung thì sửa và gửi QA.',
    returned_by_customer:'Việc tiếp theo: sửa theo lý do của khách, gửi QA, rồi gửi khách bản mới.',
    customer_approved:'Việc tiếp theo: dùng đúng bản này để dàn trang hoặc đăng. Nếu sửa nội dung thì phải gửi khách duyệt lại.',
    share_cancelled:'Việc tiếp theo: quản trị viên gửi lại đúng bản này, hoặc sửa nội dung và gửi QA.', editing:'Việc tiếp theo: hoàn tất bản sửa rồi gửi QA.',
    returned_by_qa:'Việc tiếp theo: sửa theo ghi chú của QA.', awaiting_qa:'Việc tiếp theo: chờ người QA độc lập.',
    qa_approved:'Việc tiếp theo: quản trị viên chia sẻ phiên bản mới.'
  };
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
    const keep = () => {
      if (form.isConnected) typed.set(sent.review_id, Object.assign(kept, {deadline:deadline.value, message:message.value, open:box.open}));
    };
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
      const filters = documentsHost.querySelector('#handoff-filters');
      if (!filters || filters.inert) return;
      filters.inert = true;
      send.disabled = true;
      const ticket = request;
      try { await api('/api/tenants/' + tenant + '/reviews/' + encodeURIComponent(sent.review_id) + '/resend', 'POST', {...body, request_key:kept.key}); }
      catch (error) {
        said.className = 'handoff-refusal';
        said.textContent = 'Chưa gửi lại được. ' + (refusals.find(([start]) => String(error.message).startsWith(start))?.[1] || error.message);
        send.disabled = false;
        return;
      } finally {
        filters.inert = false;
      }
      typed.delete(sent.review_id);
      form.oninput = box.ontoggle = null;
      if (ticket !== request || !form.isConnected) return; // another workspace or a redraw took the place
      form.dispatchEvent(new CustomEvent('amc-saved', {bubbles:true}));
      if (!await Promise.resolve(reload?.()).catch(() => false) && ticket === request) await show(tenant, role);
      if (request !== ticket + 1 || document.body.dataset.screen !== 'deliverables') return;
      const updated = [...documentsHost.querySelectorAll('.handoff-row')].find(item => item.dataset.document === row.document.id);
      if (updated) updated.focus();
      else if (response === 'returned_by_customer' || response === 'customer_deadline_passed') {
        const status = documentsHost.querySelector('#handoff-status');
        if (status) status.textContent = 'Đã gửi lại cho khách. ' + status.textContent;
        documentsHost.querySelector('#handoff-state')?.focus();
      }
    };
  }
  function heading(host, byRun) {
    host.hidden = false;
    host.replaceChildren();
    const title = add(host, 'h3', byRun ? 'Kết quả sau khi giao khách' : 'Phản hồi của khách về bản đã gửi');
    title.id = host.id + '-title';
  }
  function draw(host, rows, tenant, role, byRun) {
    for (const row of rows) {
      const item = add(host, 'article');
      item.className = 'handoff-row';
      item.dataset.document = row.document.id; item.tabIndex = -1;
      const head = add(item, 'h4', row.document.title + ' ');
      const chip = add(head, 'span', handoffStateName(row.state, {version:row.sent?.version}));
      chip.className = 'state-chip';
      chip.dataset.tone = handoffStateTone(row.state);
      add(item, 'small', scope.document(row.document));
      if (byRun) add(item, 'p', 'Lượt chạy ' + row.run.id.slice(0, 8));
      const byDeadline = !byRun && response === 'with_customer';
      if (row.sent && !row.decision?.current) {
        const sent = 'Đã gửi ' + version(row.sent) + ' lúc ' + when(row.sent.at);
        if (byDeadline) {
          const due = add(add(item, 'p'), 'strong', 'Hạn trả lời ');
          add(due, 'time', when(row.sent.expires_at)).dateTime = row.sent.expires_at;
          add(item, 'p', sent);
        } else add(item, 'p', sent + ', hạn trả lời ' + when(row.sent.expires_at));
      }
      const answer = row.decision;
      if (answer) {
        add(item, 'p', (answer.current ? '' : 'Lần trước: ') + decisions[answer.kind] + ' ' + version(answer) + ' lúc ' + when(answer.at)
          + '. Người quyết định: ' + (answer.by.email || 'người đại diện ' + answer.by.id.slice(0, 8)) + ', ' + answer.by.client);
        if (answer.note) add(item, 'p', (answer.kind === 'approved' ? 'Ý kiến: ' : 'Lý do: ') + answer.note).className = 'handoff-reason';
      }
      if (row.returned && role==='viewer') add(item, 'p', 'Biên tập viên sửa theo phản hồi rồi gửi QA.');
      else if (!byDeadline && next[row.state]) add(item, 'p', next[row.state]);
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
  }
  function reset() {
    request++; typed.clear(); scope = null;
    clients = []; selected = response = query = '';
    for (const host of [documentsHost, runsHost]) { host.replaceChildren(); host.hidden = true; }
  }

  async function show(tenant, role, current = scope, roster = clients) {
    if (role === 'client_viewer') { reset(); return; }
    scope = current;
    clients = roster;
    const ticket = ++request;
    const url = '/api/tenants/' + encodeURIComponent(tenant) + '/handoffs';
    heading(documentsHost, false);
    heading(runsHost, true);
    const filters = add(documentsHost, 'form');
    filters.id = 'handoff-filters';
    filters.setAttribute('role', 'search');
    filters.setAttribute('aria-labelledby', documentsHost.id + '-title');
    const client = add(add(filters, 'label', 'Lọc theo khách hàng'), 'select');
    client.id = 'handoff-client';
    client.add(new Option('Tất cả khách hàng', ''));
    const names = new Set(), repeated = new Set();
    for (const row of clients) {
      if (names.has(row.name)) repeated.add(row.name);
      names.add(row.name);
    }
    const code = workspaceCodes(clients.map(row => row.id));
    for (const row of clients) client.add(new Option(repeated.has(row.name) ? row.name + ' · ' + code(row.id) : row.name, row.id));
    if (selected && !clients.some(row => row.id === selected)) {
      const removed = new Option('Khách hàng không còn trong danh sách', selected);
      removed.disabled = true;
      client.add(removed);
    }
    client.value = selected;
    const state = add(add(filters, 'label', 'Trạng thái phản hồi'), 'select');
    state.id = 'handoff-state';
    state.add(new Option('Tất cả trạng thái', ''));
    state.add(new Option('Khách trả sửa', 'returned_by_customer'));
    state.add(new Option('Quá hạn', 'customer_deadline_passed'));
    state.add(new Option('Chờ khách', 'with_customer'));
    state.value = response;
    const search = add(add(filters, 'label', 'Tìm tiêu đề hoặc phản hồi'), 'input');
    search.id = 'handoff-search'; search.type = 'search'; search.maxLength = 160; search.autocomplete = 'off';
    search.value = query;
    const actions = add(filters, 'div');
    actions.className = 'handoff-actions';
    const apply = add(actions, 'button', 'Tìm bản giao');
    apply.id = 'handoff-apply'; apply.type = 'submit';
    const clear = button(actions, 'Xóa bộ lọc', () => {
      client.value = state.value = search.value = '';
      start();
    });
    clear.id = 'handoff-clear'; clear.className = 'secondary';
    const status = add(documentsHost, 'p');
    status.id = 'handoff-status'; status.setAttribute('role', 'status');
    const list = add(documentsHost, 'div'), bottom = add(documentsHost, 'div');
    const seen = new Set();
    let generation = 0;
    function discard() {
      generation++;
      list.replaceChildren(); bottom.replaceChildren(); seen.clear();
    }
    async function start() {
      if (ticket !== request || filters.inert) return;
      // A filter replaces the forms in this list. Keep the current view if
      // the sender chooses to finish an unsaved message first.
      const allowed = await unsaved.mayLeave({within:list});
      if (ticket !== request) return;
      if (!allowed) {
        client.value = selected;
        state.value = response;
        search.value = query;
        return;
      }
      selected = client.value;
      response = state.value;
      query = search.value.trim();
      return read();
    }
    function restart() {
      discard();
      status.textContent = 'Danh sách đã thay đổi. Hãy tìm lại từ đầu.';
      const retry = button(bottom, 'Tìm lại', start);
      retry.className = 'secondary';
      if (document.body.dataset.screen === 'deliverables') retry.focus();
    }
    async function read(cursor, shared) {
      if (ticket !== request) return;
      if (!cursor) discard();
      const turn = ++generation;
      const active = () => ticket === request && turn === generation;
      bottom.replaceChildren();
      if (selected && !clients.some(row => row.id === selected)) {
        status.textContent = 'Hãy chọn lại khách hàng.';
        return;
      }
      status.textContent = 'Đang tải bản giao…';
      const params = new URLSearchParams();
      if (selected) params.set('client_id', selected);
      if (response) params.set('state', response);
      if (query) params.set('q', query);
      if (cursor) params.set('cursor', cursor);
      let page;
      try {
        page = await (shared || api(url + (params.size ? '?' + params : '')));
      } catch (error) {
        if (!active()) return;
        if (cursor && [401, 403, 404, 409, 422].includes(error.status)) return restart();
        status.textContent = 'Chưa tải được bản giao. Hãy thử lại.';
        button(bottom, 'Thử lại', () => read(cursor)).className = 'secondary';
        return;
      }
      if (!active()) return;
      // A resend can move an earlier document past a still-valid cursor.
      // Keeping the first row would leave its old receipt and deadline on screen.
      for (const row of page.items) {
        if (seen.has(row.document.id)) return restart();
        seen.add(row.document.id);
      }
      const previous = list.lastElementChild;
      draw(list, page.items, tenant, role, false);
      status.textContent = seen.size ? 'Đang hiển thị ' + seen.size + ' bản giao.'
        : selected || response || query ? 'Không có bản giao phù hợp.' : 'Chưa có tài liệu nào được gửi cho khách.';
      if (seen.size && response === 'with_customer') status.textContent += ' Hạn gần nhất trước.';
      if (page.more && page.next && page.next !== cursor) {
        const more = button(bottom, 'Xem thêm bản giao', () => read(page.next));
        more.id = 'handoff-more'; more.className = 'secondary';
      }
      if (cursor && previous && document.body.dataset.screen === 'deliverables') previous.nextElementSibling?.focus();
    }
    client.onchange = state.onchange = start;
    filters.onsubmit = event => { event.preventDefault(); start(); };

    // The runs panel always uses the unfiltered first page. Filtering cannot cancel its request.
    const first = api(url);
    async function runs() {
      let page;
      try { page = await first; }
      catch {
        if (ticket !== request) return;
        add(runsHost, 'p', 'Chưa tải được phản hồi của khách.');
        button(runsHost, 'Thử lại', () => show(tenant, role)).className = 'secondary';
        return;
      }
      if (ticket !== request) return;
      const rows = page.items.filter(row => row.run);
      if (!rows.length) add(runsHost, 'p', 'Chưa có lượt chạy nào trong các bản giao đang hiển thị.');
      draw(runsHost, rows, tenant, role, true);
      if (page.more) add(runsHost, 'p', 'Chỉ hiện lượt chạy thuộc trang bản giao đầu tiên.');
    }
    await Promise.all([runs(), read(null, selected || response || query ? null : first)]);
  }
  return {show, reset};
}
