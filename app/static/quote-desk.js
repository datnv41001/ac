/* Commercial quotes (AD-58, part one of AGY-03 beyond its acceptance signal): the service catalog of a tenant, draft and sent
   quotes whose lines snapshot catalog prices, the client contact's order by digest (or decline), and the one-step action that
   writes the statement of work on the closed AD-07 path. Staff see the catalog and every quote of the tenant (writers from role
   editor change them); a client contact has no catalog section, never fetches it, and sees only the sent or closed quotes of
   their own client. Every text is written with textContent, so nothing a user typed is read as markup. */
function createQuoteDesk(api, onOpenCommercial) {
  const by = id => document.getElementById(id);
  const section = by('quote-desk'), notice = by('quote-notice');
  const catalogSection = by('quote-catalog-section'), serviceNew = by('quote-service-new'), serviceForm = by('quote-service-form'), serviceList = by('quote-service-list');
  const quoteNew = by('quote-new'), quoteForm = by('quote-form'), quoteList = by('quote-list');
  const writers = ['editor', 'admin', 'owner'];
  const states = {draft:'Nháp', sent:'Đã gửi', ordered:'Đã đặt hàng', declined:'Đã từ chối', withdrawn:'Đã rút'};
  let tenant = '', role = '', user = '', clients = [], services = [], quotes = [], epoch = 0, focus = null;
  let builtServiceFor = '', builtQuoteFor = '';

  const node = (parent, tag, text, className) => {
    const n = document.createElement(tag);
    if (text != null) n.textContent = text;
    if (className) n.className = className;
    parent.append(n);
    return n;
  };
  const root = () => '/api/tenants/' + encodeURIComponent(tenant) + '/commercial';
  const when = value => value ? new Date(value).toLocaleString('vi-VN', {dateStyle:'short', timeStyle:'short'}) : '';
  const money = (amount, currency) => {
    const [whole, cents = '00'] = String(amount).split('.');
    return whole.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ',' + cents.padEnd(2, '0').slice(0, 2) + ' ' + currency;
  };
  const moneyMinor = (minor, currency) => {
    const raw = String(Math.max(0, Number(minor) || 0)).padStart(3, '0');
    return money(raw.slice(0, -2) + '.' + raw.slice(-2), currency);
  };
  const minorToInput = minor => {
    const n = Number(minor) || 0;
    return n % 100 === 0 ? String(Math.trunc(n / 100)) : (Math.trunc(n / 100) + '.' + String(n % 100).padStart(2, '0'));
  };
  const parseMinor = raw => {
    const text = String(raw || '').trim();
    if (!/^[0-9]{1,12}(?:\.[0-9]{1,2})?$/.test(text)) return null;
    const [whole, frac = ''] = text.split('.');
    const value = Number(whole + frac.padEnd(2, '0'));
    return Number.isSafeInteger(value) && value >= 1 ? value : null;
  };
  const refused = e => 'Không thực hiện được: ' + e.message;
  const mayWrite = () => writers.includes(role);
  const isClient = () => role === 'client_viewer';
  const clientName = id => {
    const found = clients.find(c => c.id === id);
    return found ? found.name : 'mã ' + (id || '').slice(0, 8);
  };

  function fieldInput(parent, label, kind, field, extra, required = true) {
    const wrapper = node(parent, 'label', label);
    const el = node(wrapper, kind === 'textarea' ? 'textarea' : 'input');
    if (kind !== 'textarea') el.type = kind;
    el.dataset.field = field;
    el.required = required;
    for (const [name, value] of Object.entries(extra || {})) el.setAttribute(name, value);
    return el;
  }

  function serviceFields(parent, existing) {
    const name = fieldInput(parent, 'Tên dịch vụ', 'text', 'name', {maxlength:'160', autocomplete:'off'});
    const unit = fieldInput(parent, 'Đơn vị tính', 'text', 'unit', {maxlength:'40', placeholder:'trang, gói, tháng', autocomplete:'off'});
    const price = fieldInput(parent, 'Đơn giá', 'text', 'price', {inputmode:'decimal', pattern:'[0-9]{1,12}([.][0-9]{1,2})?', placeholder:'5000000 hoặc 185000.50', maxlength:'15', autocomplete:'off'});
    const currency = fieldInput(parent, 'Tiền tệ (mã ba chữ cái)', 'text', 'currency', {pattern:'[A-Z]{3}', placeholder:'VND', maxlength:'3', autocomplete:'off'});
    const description = fieldInput(parent, 'Mô tả (không bắt buộc)', 'textarea', 'description', {maxlength:'2000', rows:'2'}, false);
    currency.addEventListener('input', () => { currency.value = currency.value.toUpperCase(); });
    let activeBox = null;
    if (existing) {
      name.value = existing.name;
      unit.value = existing.unit;
      price.value = minorToInput(existing.unit_price_minor);
      currency.value = existing.currency;
      description.value = existing.description || '';
      const wrap = node(parent, 'label', null, 'quote-checkbox');
      activeBox = node(wrap, 'input');
      activeBox.type = 'checkbox';
      activeBox.dataset.field = 'active';
      activeBox.checked = Boolean(existing.active);
      node(wrap, 'span', 'Đang mở để đưa vào báo giá');
    } else {
      currency.value = 'VND';
    }
    return () => {
      const minor = parseMinor(price.value);
      if (minor === null) throw new Error('Đơn giá phải là số dương tối đa hai chữ số thập phân.');
      const payload = {name:name.value.trim(), description:description.value.trim(), unit:unit.value.trim(), unit_price_minor:minor, currency:currency.value.trim()};
      if (activeBox) payload.active = activeBox.checked;
      return payload;
    };
  }

  function buildServiceForm() {
    const key = [tenant, user, role].join(':');
    if (builtServiceFor === key) return;
    builtServiceFor = key;
    let request = '';
    serviceForm.replaceChildren();
    if (!mayWrite()) return;
    serviceForm.oninput = () => { if (!request) request = crypto.randomUUID(); };
    const read = serviceFields(serviceForm, null);
    const button = node(serviceForm, 'button', 'Thêm dịch vụ');
    button.type = 'submit';
    serviceForm.onsubmit = async event => {
      event.preventDefault();
      if (!serviceForm.reportValidity()) return;
      const generation = epoch;
      button.disabled = true;
      try {
        const made = await api(root() + '/service-items', 'POST', {request_key:request || crypto.randomUUID(), ...read()});
        if (generation !== epoch) return;
        request = '';
        serviceForm.reset();
        const cur = serviceForm.querySelector('[data-field="currency"]');
        if (cur) cur.value = 'VND';
        button.disabled = false;
        notice.textContent = 'Đã thêm dịch vụ: ' + made.name;
        focus = {kind:'service', id:made.id};
        await load();
      } catch (e) {
        if (generation === epoch) { notice.textContent = refused(e); button.disabled = false; }
      }
    };
  }

  function lineOptions(includeId) {
    const active = services.filter(s => s.active || s.id === includeId);
    return active.map(s => [s.id, s.name + ' (' + money(s.unit_price_amount, s.currency) + '/' + s.unit + ')']);
  }

  function buildLineEditor(container, initialLines) {
    const rowsWrap = node(container, 'div', null, 'quote-line-rows');
    const syncRemove = () => {
      const rows = rowsWrap.querySelectorAll('.quote-line-row');
      for (const r of rows) {
        const rm = r.querySelector('.quote-remove-line');
        if (rm) rm.disabled = rows.length <= 1;
      }
    };
    const addRow = initial => {
      const row = node(rowsWrap, 'div', null, 'quote-line-row');
      const sWrap = node(row, 'label', 'Dịch vụ');
      const sel = node(sWrap, 'select');
      sel.dataset.field = 'service';
      sel.required = true;
      for (const [val, label] of lineOptions(initial && initial.service_item_id)) sel.add(new Option(label, val));
      if (initial && initial.service_item_id) sel.value = initial.service_item_id;
      const qWrap = node(row, 'label', 'Số lượng');
      const qty = node(qWrap, 'input');
      qty.type = 'number';
      qty.min = '1';
      qty.max = '9999';
      qty.required = true;
      qty.dataset.field = 'quantity';
      qty.value = String((initial && initial.quantity) || 1);
      const rm = node(row, 'button', 'Bỏ dòng', 'secondary quote-remove-line');
      rm.type = 'button';
      rm.addEventListener('click', () => {
        if (rowsWrap.querySelectorAll('.quote-line-row').length > 1) { row.remove(); syncRemove(); }
      });
      syncRemove();
    };
    const seed = initialLines && initialLines.length ? initialLines : [null];
    for (const item of seed) addRow(item);
    const addBtn = node(container, 'button', 'Thêm dòng', 'secondary quote-add-line');
    addBtn.type = 'button';
    addBtn.addEventListener('click', () => addRow(null));
    return () => [...rowsWrap.querySelectorAll('.quote-line-row')].map(r => ({
      service_item_id: r.querySelector('[data-field="service"]').value,
      quantity: Number(r.querySelector('[data-field="quantity"]').value),
    }));
  }

  function buildQuoteForm() {
    const active = services.filter(s => s.active);
    const key = [tenant, user, role, clients.length, active.map(s => s.id + ':' + s.unit_price_minor + ':' + s.currency).join(',')].join('|');
    if (builtQuoteFor === key) return;
    builtQuoteFor = key;
    let request = '';
    quoteForm.replaceChildren();
    if (!mayWrite()) return;
    if (!clients.length) { node(quoteForm, 'p', 'Chưa có khách hàng nào. Lập khách hàng ở «Thiết lập nghiệp vụ» trước.'); return; }
    if (!active.length) { node(quoteForm, 'p', 'Chưa có dịch vụ đang mở trong biểu giá. Hãy thêm dịch vụ ở biểu giá trước.'); return; }
    quoteForm.oninput = () => { if (!request) request = crypto.randomUUID(); };
    const cWrap = node(quoteForm, 'label', 'Khách hàng');
    const cSel = node(cWrap, 'select');
    cSel.dataset.field = 'client';
    cSel.required = true;
    for (const c of clients) cSel.add(new Option(c.name, c.id));
    const title = fieldInput(quoteForm, 'Tiêu đề báo giá', 'text', 'title', {maxlength:'160', autocomplete:'off'});
    const cover = fieldInput(quoteForm, 'Ghi chú mở đầu (không bắt buộc)', 'textarea', 'cover_note', {maxlength:'2000', rows:'2'}, false);
    const currency = fieldInput(quoteForm, 'Tiền tệ (mã ba chữ cái)', 'text', 'currency', {pattern:'[A-Z]{3}', maxlength:'3', autocomplete:'off'});
    currency.value = active[0].currency || 'VND';
    currency.addEventListener('input', () => { currency.value = currency.value.toUpperCase(); });
    const readLines = buildLineEditor(quoteForm, null);
    const button = node(quoteForm, 'button', 'Lập báo giá nháp');
    button.type = 'submit';
    quoteForm.onsubmit = async event => {
      event.preventDefault();
      if (!quoteForm.reportValidity()) return;
      const generation = epoch;
      button.disabled = true;
      try {
        const made = await api(root() + '/quotes', 'POST', {
          request_key: request || crypto.randomUUID(),
          client_id: cSel.value,
          title: title.value.trim(),
          cover_note: cover.value.trim(),
          currency: currency.value.trim(),
          lines: readLines(),
        });
        if (generation !== epoch) return;
        request = '';
        builtQuoteFor = '';
        notice.textContent = 'Đã lập báo giá nháp: ' + made.title;
        focus = {kind:'quote', id:made.id};
        await load();
      } catch (e) {
        if (generation === epoch) { notice.textContent = refused(e); button.disabled = false; }
      }
    };
  }

  async function load() {
    const generation = epoch;
    const tasks = isClient()
      ? [Promise.resolve([]), api(root() + '/quotes')]
      : [api(root() + '/service-items'), api(root() + '/quotes')];
    const [foundServices, foundQuotes] = await Promise.all(tasks);
    if (generation !== epoch) return;
    services = foundServices;
    quotes = foundQuotes;
    buildServiceForm();
    buildQuoteForm();
    render();
  }

  async function sendAction(targetFocus, button, action, done) {
    const generation = epoch;
    button.disabled = true;
    try {
      await action();
      if (generation !== epoch) return;
      notice.textContent = done;
    } catch (e) {
      if (generation !== epoch) return;
      notice.textContent = refused(e);
      if (e.status !== 409) { button.disabled = false; return; }
    }
    focus = targetFocus;
    await load();
  }

  function renderServices() {
    serviceList.replaceChildren();
    if (isClient()) return;
    if (!services.length) { node(serviceList, 'p', 'Chưa có dịch vụ nào.', 'empty'); return; }
    for (const s of services) {
      const article = node(serviceList, 'article', null, 'panel quote-service-card');
      article.dataset.id = s.id;
      node(article, 'h4', s.name);
      node(article, 'p', money(s.unit_price_amount, s.currency) + ' / ' + s.unit + ' · ' + (s.active ? 'Đang mở' : 'Đã ngừng'));
      if (s.description) node(article, 'p', s.description);
      if (!mayWrite()) continue;
      const details = node(article, 'details', null, 'quote-service-edit');
      node(details, 'summary', 'Sửa dịch vụ');
      const local = node(details, 'form');
      const read = serviceFields(local, s);
      const save = node(local, 'button', 'Lưu dịch vụ');
      save.type = 'submit';
      local.onsubmit = async event => {
        event.preventDefault();
        if (!local.reportValidity()) return;
        let payload;
        try { payload = read(); } catch (e) { notice.textContent = refused(e); return; }
        await sendAction({kind:'service', id:s.id}, save, () => api(root() + '/service-items/' + encodeURIComponent(s.id), 'PUT', payload), 'Đã cập nhật dịch vụ: ' + payload.name);
      };
    }
  }

  function renderQuotes() {
    quoteList.replaceChildren();
    if (!quotes.length) { node(quoteList, 'p', 'Chưa có báo giá nào.', 'empty'); return; }
    for (const q of quotes) {
      const article = node(quoteList, 'article', null, 'panel quote-card');
      article.dataset.id = q.id;
      node(article, 'h4', q.title);
      node(article, 'p', (isClient() ? '' : 'Khách: ' + clientName(q.client_id) + ' · ') + 'Trạng thái: ' + (states[q.state] || q.state) + ' · Phiên bản dòng: ' + q.line_version);
      if (q.cover_note) node(article, 'p', 'Ghi chú: ' + q.cover_note);
      const ol = node(article, 'ol', null, 'quote-lines-view');
      for (const line of q.lines || []) {
        node(ol, 'li', line.name + ' (' + line.unit + '): ' + line.quantity + ' × ' + moneyMinor(line.unit_price_minor, q.currency) + ' = ' + moneyMinor(line.amount_minor, q.currency));
      }
      node(article, 'p', 'Tổng cộng: ' + money(q.total_amount, q.currency), 'quote-total');
      node(article, 'p', 'Mã bản (digest): ' + q.digest, 'quote-digest');
      if (q.sent_at) node(article, 'p', 'Gửi lúc ' + when(q.sent_at) + (q.closed_at ? ' · Đóng lúc ' + when(q.closed_at) : ''));
      if (q.order_id) node(article, 'p', 'Mã đơn hàng: ' + q.order_id.slice(0, 8) + (q.sow_id ? ' · Đã có SOW: ' + q.sow_id.slice(0, 8) : ''));
      if (q.sow_id) {
        const link = node(article, 'a', 'Mở hợp đồng phạm vi công việc', 'quote-sow-link');
        link.href = '#/commercial';
        link.addEventListener('click', event => {
          event.preventDefault();
          if (onOpenCommercial) onOpenCommercial();
        });
      }
      const actions = node(article, 'div', null, 'quote-actions');
      if (mayWrite() && q.state === 'draft') {
        const sendBtn = node(actions, 'button', 'Gửi báo giá');
        sendBtn.type = 'button';
        sendBtn.addEventListener('click', () => sendAction({kind:'quote', id:q.id}, sendBtn, () => api(root() + '/quotes/' + encodeURIComponent(q.id) + '/send', 'POST'), 'Đã gửi báo giá: ' + q.title));
        const edit = node(article, 'details', null, 'quote-edit');
        node(edit, 'summary', 'Sửa báo giá nháp');
        const eform = node(edit, 'form');
        const eTitle = fieldInput(eform, 'Tiêu đề báo giá', 'text', 'title', {maxlength:'160', autocomplete:'off'});
        eTitle.value = q.title;
        const eCover = fieldInput(eform, 'Ghi chú mở đầu (không bắt buộc)', 'textarea', 'cover_note', {maxlength:'2000', rows:'2'}, false);
        eCover.value = q.cover_note || '';
        const eCur = fieldInput(eform, 'Tiền tệ (mã ba chữ cái)', 'text', 'currency', {pattern:'[A-Z]{3}', maxlength:'3', autocomplete:'off'});
        eCur.value = q.currency;
        eCur.addEventListener('input', () => { eCur.value = eCur.value.toUpperCase(); });
        const readEditLines = buildLineEditor(eform, q.lines);
        const saveBtn = node(eform, 'button', 'Lưu thay đổi báo giá');
        saveBtn.type = 'submit';
        eform.onsubmit = async event => {
          event.preventDefault();
          if (!eform.reportValidity()) return;
          await sendAction({kind:'quote', id:q.id}, saveBtn, () => api(root() + '/quotes/' + encodeURIComponent(q.id), 'PUT', {
            base_digest: q.digest,
            title: eTitle.value.trim(),
            cover_note: eCover.value.trim(),
            currency: eCur.value.trim(),
            lines: readEditLines(),
          }), 'Đã cập nhật báo giá: ' + eTitle.value.trim());
        };
      }
      if (mayWrite() && (q.state === 'draft' || q.state === 'sent')) {
        const wd = node(article, 'details', null, 'quote-withdraw');
        node(wd, 'summary', 'Rút báo giá');
        const wform = node(wd, 'form');
        const wWrap = node(wform, 'label', null, 'quote-checkbox');
        const wBox = node(wWrap, 'input');
        wBox.type = 'checkbox';
        wBox.required = true;
        node(wWrap, 'span', 'Tôi xác nhận rút báo giá này; sau khi rút không thể sửa hoặc đặt hàng');
        const wBtn = node(wform, 'button', 'Xác nhận rút báo giá');
        wBtn.type = 'submit';
        wform.onsubmit = async event => {
          event.preventDefault();
          if (!wform.reportValidity()) return;
          await sendAction({kind:'quote', id:q.id}, wBtn, () => api(root() + '/quotes/' + encodeURIComponent(q.id) + '/withdraw', 'POST'), 'Đã rút báo giá: ' + q.title);
        };
      }
      if (mayWrite() && q.state === 'ordered' && q.order_id && !q.sow_id) {
        const sowBtn = node(actions, 'button', 'Lập SOW từ đơn hàng');
        sowBtn.type = 'button';
        sowBtn.addEventListener('click', () => sendAction({kind:'quote', id:q.id}, sowBtn, () => api(root() + '/orders/' + encodeURIComponent(q.order_id) + '/statement', 'POST'), 'Đã lập SOW từ đơn hàng cho báo giá: ' + q.title));
      }
      if (isClient() && q.state === 'sent') {
        const oform = node(article, 'form', null, 'quote-order');
        fieldInput(oform, 'Số đơn đặt hàng (PO, không bắt buộc)', 'text', 'po_reference', {maxlength:'120', autocomplete:'off', placeholder:'Ví dụ: PO-2026-042'}, false);
        const oWrap = node(oform, 'label', null, 'quote-checkbox');
        const oBox = node(oWrap, 'input');
        oBox.type = 'checkbox';
        oBox.required = true;
        node(oWrap, 'span', 'Tôi xác nhận đặt hàng báo giá này với tổng ' + money(q.total_amount, q.currency) + ' và mã bản (digest) ở trên');
        const oBtn = node(oform, 'button', 'Đặt hàng');
        oBtn.type = 'submit';
        oform.onsubmit = async event => {
          event.preventDefault();
          if (!oform.reportValidity()) return;
          const po = oform.querySelector('[data-field="po_reference"]').value.trim();
          const body = {digest: q.digest};
          if (po) body.po_reference = po;
          await sendAction({kind:'quote', id:q.id}, oBtn, () => api(root() + '/quotes/' + encodeURIComponent(q.id) + '/orders', 'POST', body), 'Đã đặt hàng báo giá: ' + q.title);
        };
        const dec = node(article, 'details', null, 'quote-decline');
        node(dec, 'summary', 'Từ chối báo giá');
        const dform = node(dec, 'form');
        const dWrap = node(dform, 'label', null, 'quote-checkbox');
        const dBox = node(dWrap, 'input');
        dBox.type = 'checkbox';
        dBox.required = true;
        node(dWrap, 'span', 'Tôi xác nhận từ chối báo giá này');
        const dBtn = node(dform, 'button', 'Xác nhận từ chối');
        dBtn.type = 'submit';
        dform.onsubmit = async event => {
          event.preventDefault();
          if (!dform.reportValidity()) return;
          await sendAction({kind:'quote', id:q.id}, dBtn, () => api(root() + '/quotes/' + encodeURIComponent(q.id) + '/decline', 'POST'), 'Đã từ chối báo giá: ' + q.title);
        };
      }
      if (!actions.childElementCount) actions.remove();
    }
  }

  function render() {
    renderServices();
    renderQuotes();
    if (!focus) return;
    const container = focus.kind === 'service' ? serviceList : quoteList;
    const target = container.querySelector('[data-id="' + focus.id + '"]');
    const heading = target && target.querySelector('h4');
    if (heading) { heading.tabIndex = -1; heading.focus(); }
    focus = null;
  }

  by('quote-reload').addEventListener('click', async () => {
    const btn = by('quote-reload'), generation = epoch;
    btn.disabled = true;
    try { await load(); } catch (e) { if (generation === epoch) notice.textContent = refused(e); }
    finally { btn.disabled = false; }
  });

  function scope(t, r, c, u) {
    if (t !== tenant || r !== role || u !== user) {
      epoch++; services = []; quotes = []; focus = null; notice.textContent = '';
      serviceList.replaceChildren(); quoteList.replaceChildren(); builtServiceFor = ''; builtQuoteFor = '';
    }
    tenant = t; role = r; user = u; clients = c || [];
    section.hidden = !t;
    catalogSection.hidden = !t || isClient();
    serviceNew.hidden = !mayWrite();
    quoteNew.hidden = !mayWrite();
    if (!t) return;
    load().catch(e => { notice.textContent = refused(e); });
  }
  return {scope};
}
