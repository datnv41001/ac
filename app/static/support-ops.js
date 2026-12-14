/* Support operations (AD-57, SAA-09 beyond incidents): help center articles, support tickets and tenant feature flags.
   Staff write articles (draft, publish, archive), assign tickets, answer publicly or with staff-only notes hidden from client
   contacts, start, resolve, close tickets and escalate one to an AD-06 incident; client contacts read published client-visible
   articles, open tickets of their own client, answer publicly and reopen a resolved ticket; only administrators manage feature
   flags with a mandatory reason. Every string is rendered via textContent so user input is never parsed as markup. */
function createSupportOps(api) {
  const by = id => document.getElementById(id);
  const section = by('support-ops'), notice = by('support-ops-notice'), tablist = by('support-ops-tabs');
  const tabs = [...tablist.querySelectorAll('[role=tab]')];
  const areas = {
    articles: {pane: by('support-ops-articles'), list: by('support-ops-article-list'), fresh: by('support-ops-article-new'), form: by('support-ops-article-form')},
    tickets: {pane: by('support-ops-tickets'), list: by('support-ops-ticket-list'), fresh: by('support-ops-ticket-new'), form: by('support-ops-ticket-form')},
    flags: {pane: by('support-ops-flags'), list: by('support-ops-flag-list'), fresh: by('support-ops-flag-new'), form: by('support-ops-flag-form')}
  };
  const writers = ['editor', 'admin', 'owner'], admins = ['admin', 'owner'];
  const articleStates = {draft:'Nháp', published:'Đã xuất bản', archived:'Đã lưu trữ'};
  const ticketStates = {open:'Mới', in_progress:'Đang xử lý', resolved:'Đã giải quyết', closed:'Đã đóng'};
  const priorities = {low:'Thấp', normal:'Thường', high:'Cao'};
  const kinds = {outage:'Mất kết nối', security:'Bảo mật', data_loss:'Mất dữ liệu', access:'Truy cập', quality:'Chất lượng', billing:'Thanh toán', other:'Khác'};
  const severities = {p1:'P1', p2:'P2', p3:'P3'};
  let tenant = '', role = '', user = '', tab = 'articles', clients = [];
  let articles = [], tickets = [], flags = [], epoch = 0, articleKey = '', ticketKey = '';

  const node = (parent, tag, text, className) => {
    const n = document.createElement(tag);
    if (text != null) n.textContent = text;
    if (className) n.className = className;
    parent.append(n);
    return n;
  };
  const root = () => '/api/tenants/' + encodeURIComponent(tenant) + '/support';
  const when = value => value ? new Date(value).toLocaleString('vi-VN', {dateStyle:'short', timeStyle:'short'}) : '';
  const refused = e => 'Không thực hiện được: ' + e.message;
  const key = () => crypto.randomUUID ? crypto.randomUUID() : 'k-' + Date.now() + '-' + Math.random().toString(16).slice(2);
  const mayWrite = () => writers.includes(role);
  const isAdmin = () => admins.includes(role);
  const isClient = () => role === 'client_viewer';
  const shortId = id => 'mã ' + String(id || '').slice(0, 8);
  const LEAD = {
    staff: 'Đọc hướng dẫn trước khi mở phiếu. Nhân viên lập bài, gán và xử lý phiếu, trả lời công khai hoặc ghi chú nội bộ khách không thấy, và nâng cấp phiếu thành sự cố. Người chỉ đọc xem được mọi phần, kể cả cờ tính năng.',
    client: 'Đọc hướng dẫn trước khi mở phiếu. Mở phiếu khi cần hỗ trợ, trả lời công khai và mở lại phiếu đã giải quyết mà vẫn còn lỗi. Khách chỉ thấy bài đã xuất bản dành cho khách và phiếu của mình.'
  };

  function fieldInput(parent, label, kind, field, extra, required = true) {
    const wrap = node(parent, 'label', label);
    const el = node(wrap, kind === 'textarea' ? 'textarea' : kind === 'select' ? 'select' : 'input');
    if (!['textarea', 'select'].includes(kind)) el.type = kind;
    el.dataset.field = field;
    el.required = required;
    for (const [name, value] of Object.entries(extra || {})) el.setAttribute(name, value);
    return el;
  }

  function select(parent, label, field, options) {
    const el = fieldInput(parent, label, 'select', field);
    for (const [value, text] of options) el.add(new Option(text, value));
    return el;
  }

  function show(name, moveFocus = true) {
    tab = areas[name] && !(name === 'flags' && isClient()) ? name : 'articles';
    for (const t of tabs) t.setAttribute('aria-selected', String(t.dataset.tab === tab));
    for (const [name2, area] of Object.entries(areas)) area.pane.hidden = name2 !== tab;
    if (moveFocus) {
      const head = areas[tab].pane.querySelector('h3');
      head.tabIndex = -1;
      head.focus();
    }
  }

  function focusOn(id) {
    const head = areas[tab].list.querySelector('[data-id="' + id + '"] h4');
    if (head) { head.tabIndex = -1; head.focus(); }
  }

  /* One write: the button waits, the notice names the result, the lists are read again and the heading of the card takes the focus. */
  async function act(button, action, done, focusId) {
    const generation = epoch;
    button.disabled = true;
    try {
      const result = await action();
      if (generation !== epoch) return null;
      notice.textContent = typeof done === 'function' ? done(result) : done;
      await load();
      if (generation !== epoch) return null;
      if (focusId) focusOn(focusId);
      return result;
    } catch (e) {
      if (generation === epoch) notice.textContent = refused(e);
      return null;
    } finally {
      if (generation === epoch) button.disabled = false;
    }
  }

  function card(area, id, title, meta) {
    const item = node(area.list, 'article', null, 'panel support-card');
    item.dataset.id = id;
    node(item, 'h4', title);
    for (const line of meta) node(item, 'p', line, 'support-meta');
    return item;
  }

  /* --- help center -------------------------------------------------------------------------------------------------------- */
  function renderArticles() {
    const area = areas.articles;
    const form = area.form;
    area.list.replaceChildren();
    form.replaceChildren();
    area.fresh.hidden = !mayWrite();
    if (mayWrite()) {
      form.oninput = () => { if (!articleKey) articleKey = key(); };
      const slug = fieldInput(form, 'Đường dẫn (chữ thường, số, gạch ngang)', 'text', 'slug', {maxlength:'80', pattern:'[a-z0-9]+(-[a-z0-9]+)*', placeholder:'huong-dan-duyet-ban-giao', autocomplete:'off'});
      const category = fieldInput(form, 'Danh mục', 'text', 'category', {maxlength:'40', placeholder:'bắt đầu', autocomplete:'off'});
      const title = fieldInput(form, 'Tiêu đề', 'text', 'title', {maxlength:'160', autocomplete:'off'});
      const body = fieldInput(form, 'Nội dung', 'textarea', 'body', {maxlength:'8000', rows:'4'});
      const audience = select(form, 'Đối tượng đọc', 'audience', [['client_visible', 'Khách hàng và nhân viên'], ['staff_only', 'Chỉ nhân viên']]);
      const button = node(form, 'button', 'Lập bài nháp');
      button.type = 'submit';
      form.onsubmit = async event => {
        event.preventDefault();
        if (!form.reportValidity()) return;
        const name = title.value.trim();
        const made = await act(button, () => api(root() + '/articles', 'POST', {
          slug: slug.value.trim(), category: category.value.trim(), title: name, body: body.value.trim(), audience: audience.value}), 'Đã lập bài nháp: ' + name);
        if (made) {
          articleKey = ''; slug.value = category.value = title.value = body.value = ''; audience.value = 'client_visible';
          area.fresh.open = false;
        }
      };
    }
    if (!articles.length) node(area.list, 'p', 'Chưa có bài trợ giúp nào.', 'empty');
    for (const a of articles) {
      const item = card(area, a.id, a.title, [
        (articleStates[a.state] || a.state) + ' · ' + a.category + ' · ' + (a.audience === 'client_visible' ? 'Khách hàng và nhân viên' : 'Chỉ nhân viên') + ' · Bản ' + a.version]);
      node(item, 'p', a.body, 'support-body');
      if (a.published_at) node(item, 'p', 'Xuất bản lúc ' + when(a.published_at), 'support-meta');
      if (a.archived_at) node(item, 'p', 'Lưu trữ lúc ' + when(a.archived_at), 'support-meta');
      let actions = null;
      const steps = () => actions || (actions = node(item, 'div', null, 'support-actions'));
      if (mayWrite() && a.state !== 'archived') {
        const edit = node(steps(), 'details', null, 'support-edit');
        node(edit, 'summary', 'Sửa bài');
        const inner = node(edit, 'form');
        const eCategory = fieldInput(inner, 'Danh mục', 'text', 'category', {maxlength:'40', autocomplete:'off'});
        const eTitle = fieldInput(inner, 'Tiêu đề', 'text', 'title', {maxlength:'160', autocomplete:'off'});
        const eBody = fieldInput(inner, 'Nội dung', 'textarea', 'body', {maxlength:'8000', rows:'3'});
        const eAudience = select(inner, 'Đối tượng đọc', 'audience', [['client_visible', 'Khách hàng và nhân viên'], ['staff_only', 'Chỉ nhân viên']]);
        eCategory.value = a.category; eTitle.value = a.title; eBody.value = a.body; eAudience.value = a.audience;
        const save = node(inner, 'button', 'Lưu thay đổi bài');
        save.type = 'submit';
        inner.onsubmit = async event => {
          event.preventDefault();
          if (!inner.reportValidity()) return;
          const name = eTitle.value.trim();
          await act(save, () => api(root() + '/articles/' + encodeURIComponent(a.id), 'PUT', {
            category: eCategory.value.trim(), title: name, body: eBody.value.trim(), audience: eAudience.value, expected_version: a.version}), 'Đã lưu bài: ' + name, a.id);
        };
        if (a.state === 'draft') {
          const publish = node(steps(), 'button', 'Xuất bản', 'secondary');
          publish.type = 'button';
          publish.addEventListener('click', () => act(publish, () => api(root() + '/articles/' + encodeURIComponent(a.id) + '/publish', 'POST'), 'Đã xuất bản: ' + a.title, a.id));
        }
        const archive = node(steps(), 'button', 'Lưu trữ', 'secondary');
        archive.type = 'button';
        archive.addEventListener('click', () => act(archive, () => api(root() + '/articles/' + encodeURIComponent(a.id) + '/archive', 'POST'), 'Đã lưu trữ: ' + a.title, a.id));
      }
    }
  }

  /* --- support tickets ---------------------------------------------------------------------------------------------------- */
  function knownPeople() {
    const people = new Map();
    for (const t of tickets) for (const id of [t.reporter_id, t.assignee_id]) if (id && !people.has(id)) people.set(id, shortId(id));
    return [...people].map(([id, text]) => [id, id === user ? 'Tôi (' + text + ')' : text]);
  }

  function renderTickets() {
    const area = areas.tickets;
    const form = area.form;
    area.list.replaceChildren();
    form.replaceChildren();
    area.fresh.hidden = role === 'viewer';
    if (role !== 'viewer') {
      form.oninput = () => { if (!ticketKey) ticketKey = key(); };
      const title = fieldInput(form, 'Tiêu đề', 'text', 'title', {maxlength:'160', autocomplete:'off'});
      const detail = fieldInput(form, 'Mô tả vấn đề', 'textarea', 'detail', {maxlength:'4000', rows:'3'});
      const priority = select(form, 'Mức ưu tiên', 'priority', [['low', 'Thấp'], ['normal', 'Thường'], ['high', 'Cao']]);
      priority.value = 'normal';
      // A staff member may open a ticket for one client; a ticket opened for nobody stays invisible to every client contact.
      const customer = mayWrite() ? select(form, 'Khách hàng (không bắt buộc)', 'client',
        [['', 'Không gắn khách hàng'], ...clients.map(c => [c.id, c.name])]) : null;
      if (customer) customer.required = false;
      const button = node(form, 'button', 'Mở phiếu hỗ trợ');
      button.type = 'submit';
      form.onsubmit = async event => {
        event.preventDefault();
        if (!form.reportValidity()) return;
        const name = title.value.trim();
        const made = await act(button, () => api(root() + '/tickets', 'POST', {
          request_key: ticketKey || key(), title: name, detail: detail.value.trim(), priority: priority.value,
          client_id: customer && customer.value ? customer.value : null}), 'Đã mở phiếu: ' + name, null);
        if (made) {
          ticketKey = ''; title.value = detail.value = ''; priority.value = 'normal';
          if (customer) customer.value = '';
          area.fresh.open = false;
          focusOn(made.id);
        }
      };
    }
    if (!tickets.length) node(area.list, 'p', 'Chưa có phiếu hỗ trợ nào.', 'empty');
    const people = knownPeople();
    for (const t of tickets) {
      const meta = [(ticketStates[t.status] || t.status) + ' · Ưu tiên ' + (priorities[t.priority] || t.priority) + ' · Mở lúc ' + when(t.created_at)];
      if (!isClient()) meta.push((t.client_id ? 'Khách hàng: ' + (clients.find(c => c.id === t.client_id) || {name: shortId(t.client_id)}).name + ' · ' : '')
        + 'Người mở: ' + (t.reporter_id === user ? 'Tôi' : shortId(t.reporter_id)) + ' · Người phụ trách: ' + (t.assignee_id ? (t.assignee_id === user ? 'Tôi' : shortId(t.assignee_id)) : 'chưa gán'));
      const item = card(area, t.id, t.title, meta);
      node(item, 'p', t.detail, 'support-body');
      if (t.escalated_incident_id) node(item, 'p', 'Đã nâng cấp thành sự cố ' + shortId(t.escalated_incident_id) + ' (xem ở «Hỗ trợ và sự cố»)', 'support-meta');
      const replies = node(item, 'div', null, 'support-replies');
      node(replies, 'h5', 'Trao đổi (' + t.replies.length + ')');
      if (!t.replies.length) node(replies, 'p', 'Chưa có trao đổi.', 'empty');
      for (const r of t.replies) {
        node(replies, 'p', '#' + r.seq + ' · ' + when(r.created_at) + (r.visibility === 'staff_only' ? ' · Ghi chú nội bộ' : ' · Công khai') + ' · ' + (r.author_id === user ? 'Tôi' : shortId(r.author_id)), 'support-reply-meta');
        node(replies, 'p', r.body, 'support-reply');
      }
      let actions = null;
      const steps = () => actions || (actions = node(item, 'div', null, 'support-actions'));
      const step = (label, path, done) => {
        const b = node(steps(), 'button', label, 'secondary');
        b.type = 'button';
        b.addEventListener('click', () => act(b, () => api(root() + '/tickets/' + encodeURIComponent(t.id) + path, 'POST'), done, t.id));
      };
      if (t.status !== 'closed') {
        if (role !== 'viewer') {
          const reply = node(steps(), 'details', null, 'support-reply-new');
          node(reply, 'summary', 'Trả lời');
          const inner = node(reply, 'form');
          const rBody = fieldInput(inner, 'Nội dung trả lời', 'textarea', 'body', {maxlength:'4000', rows:'2'});
          const rVisibility = select(inner, 'Kiểu trả lời', 'visibility', mayWrite()
            ? [['public', 'Công khai (khách thấy)'], ['staff_only', 'Ghi chú nội bộ (khách không thấy)']] : [['public', 'Công khai']]);
          const rButton = node(inner, 'button', 'Gửi trả lời');
          rButton.type = 'submit';
          inner.onsubmit = async event => {
            event.preventDefault();
            if (!inner.reportValidity()) return;
            await act(rButton, () => api(root() + '/tickets/' + encodeURIComponent(t.id) + '/replies', 'POST', {
              request_key: key(), body: rBody.value.trim(), visibility: rVisibility.value}), 'Đã gửi trả lời: ' + t.title, t.id);
          };
        }
        if (mayWrite()) {
          if (t.status === 'open') step('Bắt đầu xử lý', '/start', 'Đã bắt đầu xử lý: ' + t.title);
          step('Đánh dấu đã giải quyết', '/resolve', 'Đã giải quyết: ' + t.title);
          const assign = node(steps(), 'details', null, 'support-assign');
          node(assign, 'summary', 'Gán người phụ trách');
          const aForm = node(assign, 'form');
          const aSelect = select(aForm, 'Nhân viên phụ trách', 'assignee', people.length ? people : [['', 'Chưa có nhân viên nào trong danh sách phiếu']]);
          aSelect.required = !!people.length;
          const aButton = node(aForm, 'button', 'Gán');
          aButton.type = 'submit';
          aForm.onsubmit = async event => {
            event.preventDefault();
            if (!aForm.reportValidity()) return;
            await act(aButton, () => api(root() + '/tickets/' + encodeURIComponent(t.id) + '/assign', 'POST', {assignee_id: aSelect.value}), 'Đã gán người phụ trách: ' + t.title, t.id);
          };
          if (!t.escalated_incident_id) {
            const escalate = node(steps(), 'details', null, 'support-escalate');
            node(escalate, 'summary', 'Nâng cấp thành sự cố');
            const eForm = node(escalate, 'form');
            const eKind = select(eForm, 'Loại sự cố', 'kind', Object.entries(kinds));
            const eSeverity = select(eForm, 'Mức độ', 'severity', Object.entries(severities));
            const eButton = node(eForm, 'button', 'Tạo sự cố');
            eButton.type = 'submit';
            eForm.onsubmit = async event => {
              event.preventDefault();
              if (!eForm.reportValidity()) return;
              await act(eButton, () => api(root() + '/tickets/' + encodeURIComponent(t.id) + '/escalate', 'POST', {kind: eKind.value, severity: eSeverity.value}),
                result => 'Đã nâng cấp thành sự cố ' + shortId(result.incident.id) + ': ' + t.title, t.id);
            };
          }
        }
      }
      if (t.status === 'resolved' && role !== 'viewer') step(isClient() ? 'Vẫn còn lỗi, mở lại' : 'Mở lại', '/reopen', 'Đã mở lại: ' + t.title);
      if (t.status === 'resolved' && mayWrite()) step('Đóng phiếu', '/close', 'Đã đóng phiếu: ' + t.title);
    }
  }

  /* --- feature flags ------------------------------------------------------------------------------------------------------ */
  function renderFlags() {
    const area = areas.flags;
    const form = area.form;
    area.list.replaceChildren();
    form.replaceChildren();
    area.fresh.hidden = !isAdmin();
    if (isAdmin()) {
      const flagKey = fieldInput(form, 'Khóa cờ (chữ thường, số, dấu chấm, gạch ngang)', 'text', 'flag_key', {maxlength:'64', pattern:'[a-z][a-z0-9_.-]{1,63}', placeholder:'workspace.compact_cards', autocomplete:'off'});
      const description = fieldInput(form, 'Mô tả', 'text', 'description', {maxlength:'240', autocomplete:'off'});
      const reason = fieldInput(form, 'Lý do lập cờ', 'textarea', 'reason', {maxlength:'400', rows:'2'});
      const button = node(form, 'button', 'Lập cờ (đang tắt)');
      button.type = 'submit';
      form.onsubmit = async event => {
        event.preventDefault();
        if (!form.reportValidity()) return;
        const name = flagKey.value.trim();
        const made = await act(button, () => api(root() + '/feature-flags', 'POST', {
          flag_key: name, description: description.value.trim(), enabled: false, reason: reason.value.trim()}), 'Đã lập cờ: ' + name);
        if (made) {
          flagKey.value = description.value = reason.value = '';
          area.fresh.open = false;
          focusOn(made.id);
        }
      };
    }
    if (!flags.length) node(area.list, 'p', 'Chưa có cờ tính năng nào.', 'empty');
    for (const f of flags) {
      const item = card(area, f.id, f.flag_key, [(f.enabled ? 'Đang bật' : 'Đang tắt') + ' · Bản ' + f.version + ' · ' + f.description]);
      const history = node(item, 'details', null, 'support-history');
      node(history, 'summary', 'Lịch sử thay đổi (' + f.events.length + ')');
      for (const e of f.events) node(history, 'p', 'Bản ' + e.seq + ' · ' + (e.enabled ? 'bật' : 'tắt') + ' · ' + e.reason + ' · ' + when(e.created_at), 'support-reply');
      if (isAdmin()) {
        const toggle = node(item, 'form', null, 'support-toggle');
        const wrap = node(toggle, 'label', null, 'support-checkbox');
        const box = node(wrap, 'input');
        box.type = 'checkbox';
        box.checked = !!f.enabled;
        box.dataset.field = 'enabled';
        node(wrap, 'span', 'Bật cờ này');
        const tReason = fieldInput(toggle, 'Lý do thay đổi', 'textarea', 'reason', {maxlength:'400', rows:'2'});
        const tButton = node(toggle, 'button', 'Lưu thay đổi cờ');
        tButton.type = 'submit';
        toggle.onsubmit = async event => {
          event.preventDefault();
          if (!toggle.reportValidity()) return;
          await act(tButton, () => api(root() + '/feature-flags/' + encodeURIComponent(f.id), 'PUT', {
            description: f.description, enabled: box.checked, reason: tReason.value.trim(), expected_version: f.version}), 'Đã cập nhật cờ: ' + f.flag_key, f.id);
        };
      }
    }
  }

  async function load() {
    const generation = epoch;
    const [foundArticles, foundTickets, foundFlags] = await Promise.all([
      api(root() + '/articles'), api(root() + '/tickets'),
      isClient() ? Promise.resolve([]) : api(root() + '/feature-flags')]);
    if (generation !== epoch) return;
    articles = foundArticles; tickets = foundTickets; flags = foundFlags;
    renderArticles(); renderTickets(); renderFlags();
  }

  /* The tab list answers the left and right arrows and the Home and End keys. */
  tablist.addEventListener('keydown', event => {
    const open = tabs.filter(t => !t.hidden);
    const at = open.indexOf(document.activeElement);
    if (at < 0 || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? open.length - 1 : (at + (event.key === 'ArrowRight' ? 1 : -1) + open.length) % open.length;
    open[next].focus();
    show(open[next].dataset.tab, false);
  });
  for (const t of tabs) t.addEventListener('click', () => show(t.dataset.tab));
  by('support-ops-reload').addEventListener('click', async () => {
    const button = by('support-ops-reload'), generation = epoch;
    button.disabled = true;
    try { await load(); } catch (e) { if (generation === epoch) notice.textContent = refused(e); }
    finally { if (generation === epoch) button.disabled = false; }
  });

  function scope(t, r, u, c) {
    if (t !== tenant || r !== role || u !== user) {
      epoch++; articles = []; tickets = []; flags = []; articleKey = ''; ticketKey = ''; notice.textContent = '';
      for (const area of Object.values(areas)) area.list.replaceChildren();
    }
    tenant = t; role = r; user = u; clients = c || [];
    by('support-ops-lead').textContent = isClient() ? LEAD.client : LEAD.staff;
    for (const t2 of tabs) t2.hidden = t2.dataset.tab === 'flags' && isClient();
    section.hidden = !t;
    if (!t) return;
    show(tab, false);
    load().catch(e => { notice.textContent = refused(e); });
  }
  return {scope};
}
