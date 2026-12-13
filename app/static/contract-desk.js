/* Commercial contracts and annexes (AD-58, part two of AGY-03): staff draft a contract from a signed effective SOW,
   edit terms by digest while draft, send it, attach numbered annexes once active, withdraw sent annexes, terminate the
   contract, and open the deterministic printable document. A client contact sees only sent, active or terminated
   contracts of their own client (sent_at set), signs the contract and sent annexes by digest, and opens the printable
   document. Every string is rendered via textContent so user input is never parsed as markup. */
function createContractDesk(api) {
  const by = id => document.getElementById(id);
  const section = by('contract-desk'), notice = by('contract-notice');
  const fresh = by('contract-new'), form = by('contract-form'), list = by('contract-list');
  const writers = ['editor', 'admin', 'owner'];
  const contractStates = {draft:'Nháp', sent:'Đã gửi', active:'Đang hiệu lực', terminated:'Đã chấm dứt'};
  const annexStates = {sent:'Đã gửi', signed:'Đã ký', withdrawn:'Đã rút'};
  let tenant = '', role = '', user = '', clients = [], sows = [], contracts = [], epoch = 0, focus = null, builtFor = '';
  let printableCache = {};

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
    const raw = String(amount || '0.00');
    const neg = raw.startsWith('-');
    const [whole, cents = '00'] = (neg ? raw.slice(1) : raw).split('.');
    return (neg ? '-' : '') + whole.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ',' + cents.padEnd(2, '0').slice(0, 2) + ' ' + currency;
  };
  const moneyMinor = (minor, currency) => {
    const n = Number(minor) || 0;
    const neg = n < 0;
    const raw = String(Math.abs(n)).padStart(3, '0');
    return (neg ? '-' : '') + money(raw.slice(0, -2) + '.' + raw.slice(-2), currency);
  };
  const parseSignedMinor = raw => {
    const text = String(raw || '').trim();
    if (!/^[+-]?[0-9]{1,12}(?:\.[0-9]{1,2})?$/.test(text)) return null;
    const neg = text.startsWith('-');
    const body = text.replace(/^[+-]/, '');
    const [whole, frac = ''] = body.split('.');
    const value = Number(whole + frac.padEnd(2, '0'));
    if (!Number.isSafeInteger(value)) return null;
    return neg ? -value : value;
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

  function buildForm() {
    const effectiveSows = sows.filter(s => s.effective);
    const key = [tenant, user, role, effectiveSows.map(s => s.id + ':' + s.current_revision).join(',')].join('|');
    if (builtFor === key) return;
    builtFor = key;
    let request = '';
    form.replaceChildren();
    if (!mayWrite()) return;
    if (!effectiveSows.length) {
      node(form, 'p', 'Chưa có SOW đã ký có hiệu lực. Hãy ký SOW ở «Hợp đồng phạm vi công việc» trước.');
      return;
    }
    form.oninput = () => { if (!request) request = crypto.randomUUID(); };
    const sWrap = node(form, 'label', 'SOW đã ký');
    const sSel = node(sWrap, 'select');
    sSel.dataset.field = 'sow';
    sSel.required = true;
    for (const s of effectiveSows) {
      const cur = (s.revisions || []).find(r => r.state === 'current');
      const priceLabel = cur ? money(cur.price_amount, cur.currency) : '';
      sSel.add(new Option(s.title + ' · bản ' + s.current_revision + (priceLabel ? ' (' + priceLabel + ')' : ''), s.id));
    }
    const title = fieldInput(form, 'Tiêu đề hợp đồng', 'text', 'title', {maxlength:'160', autocomplete:'off'});
    const start = fieldInput(form, 'Ngày bắt đầu hiệu lực (YYYY-MM-DD)', 'text', 'effective_from', {pattern:'[0-9]{4}-[0-9]{2}-[0-9]{2}', placeholder:'2026-04-01', maxlength:'10', autocomplete:'off'});
    const end = fieldInput(form, 'Ngày kết thúc (YYYY-MM-DD, không bắt buộc)', 'text', 'effective_until', {pattern:'[0-9]{4}-[0-9]{2}-[0-9]{2}', placeholder:'2026-09-30', maxlength:'10', autocomplete:'off'}, false);
    const terms = fieldInput(form, 'Điều khoản chung', 'textarea', 'terms_body', {maxlength:'8000', rows:'3'});
    const button = node(form, 'button', 'Lập hợp đồng nháp');
    button.type = 'submit';
    form.onsubmit = async event => {
      event.preventDefault();
      if (!form.reportValidity()) return;
      const generation = epoch;
      button.disabled = true;
      try {
        const until = end.value.trim();
        const made = await api(root() + '/contracts', 'POST', {
          request_key: request || crypto.randomUUID(),
          sow_id: sSel.value,
          title: title.value.trim(),
          terms_body: terms.value.trim(),
          effective_from: start.value.trim(),
          effective_until: until || null,
        });
        if (generation !== epoch) return;
        request = '';
        builtFor = '';
        notice.textContent = 'Đã lập hợp đồng nháp: ' + made.title;
        focus = {id: made.id};
        await load();
      } catch (e) {
        if (generation === epoch) { notice.textContent = refused(e); button.disabled = false; }
      }
    };
  }

  async function load() {
    const generation = epoch;
    const tasks = mayWrite()
      ? [api(root() + '/sows'), api(root() + '/contracts')]
      : [Promise.resolve([]), api(root() + '/contracts')];
    const [foundSows, foundContracts] = await Promise.all(tasks);
    if (generation !== epoch) return;
    sows = foundSows;
    contracts = foundContracts;
    buildForm();
    render();
  }

  async function sendAction(targetId, button, action, done) {
    const generation = epoch;
    button.disabled = true;
    try {
      await action();
      if (generation !== epoch) return;
      delete printableCache[targetId];
      notice.textContent = done;
    } catch (e) {
      if (generation !== epoch) return;
      notice.textContent = refused(e);
      if (e.status !== 409) { button.disabled = false; return; }
    }
    focus = {id: targetId};
    await load();
  }

  function render() {
    list.replaceChildren();
    if (!contracts.length) {
      node(list, 'p', 'Chưa có hợp đồng nào.', 'empty');
      return;
    }
    for (const c of contracts) {
      const article = node(list, 'article', null, 'panel contract-card');
      article.dataset.id = c.id;
      node(article, 'h3', c.title);
      node(article, 'p', (isClient() ? '' : 'Khách: ' + clientName(c.client_id) + ' · ') + 'Trạng thái: ' + (contractStates[c.state] || c.state) + ' · SOW bản ' + c.sow_revision);
      node(article, 'p', 'Hiệu lực: ' + c.effective_from + ' đến ' + (c.effective_until || 'không xác định'));
      node(article, 'p', 'Giá gốc SOW: ' + money(c.base_price_amount, c.currency) + ' · Tổng hiệu lực: ' + money(c.effective_total_amount, c.currency), 'contract-total');
      node(article, 'p', 'Phạm vi SOW: ' + c.base_scope);
      node(article, 'p', 'Điều khoản: ' + c.terms_body);
      node(article, 'p', 'Mã bản hợp đồng (digest): ' + c.digest, 'contract-digest');
      const dates = [];
      if (c.sent_at) dates.push('Gửi lúc ' + when(c.sent_at));
      if (c.signed_at) dates.push('Ký lúc ' + when(c.signed_at));
      if (c.terminated_at) dates.push('Chấm dứt lúc ' + when(c.terminated_at));
      if (dates.length) node(article, 'p', dates.join(' · '));

      const actions = node(article, 'div', null, 'contract-actions');
      const printBtn = node(actions, 'button', 'Xem bản in', 'secondary');
      printBtn.type = 'button';
      const printWrap = node(article, 'div', null, 'contract-printable-wrap');
      if (printableCache[c.id]) {
        const pre = node(printWrap, 'pre', printableCache[c.id], 'contract-printable');
        pre.tabIndex = 0;
      }
      printBtn.addEventListener('click', async () => {
        const generation = epoch;
        printBtn.disabled = true;
        try {
          const doc = await api(root() + '/contracts/' + encodeURIComponent(c.id) + '/printable');
          if (generation !== epoch) return;
          printableCache[c.id] = doc.document_text;
          printWrap.replaceChildren();
          const pre = node(printWrap, 'pre', doc.document_text, 'contract-printable');
          pre.tabIndex = 0;
          pre.focus();
        } catch (e) {
          if (generation === epoch) notice.textContent = refused(e);
        } finally {
          if (generation === epoch) printBtn.disabled = false;
        }
      });

      if (mayWrite() && c.state === 'draft') {
        const sendBtn = node(actions, 'button', 'Gửi hợp đồng');
        sendBtn.type = 'button';
        sendBtn.addEventListener('click', () => sendAction(c.id, sendBtn,
          () => api(root() + '/contracts/' + encodeURIComponent(c.id) + '/send', 'POST'),
          'Đã gửi hợp đồng: ' + c.title));
        const edit = node(article, 'details', null, 'contract-edit');
        node(edit, 'summary', 'Sửa hợp đồng nháp');
        const eform = node(edit, 'form');
        const eTitle = fieldInput(eform, 'Tiêu đề hợp đồng', 'text', 'title', {maxlength:'160', autocomplete:'off'});
        eTitle.value = c.title;
        const eFrom = fieldInput(eform, 'Ngày bắt đầu hiệu lực (YYYY-MM-DD)', 'text', 'effective_from', {pattern:'[0-9]{4}-[0-9]{2}-[0-9]{2}', maxlength:'10', autocomplete:'off'});
        eFrom.value = c.effective_from;
        const eUntil = fieldInput(eform, 'Ngày kết thúc (YYYY-MM-DD, không bắt buộc)', 'text', 'effective_until', {pattern:'[0-9]{4}-[0-9]{2}-[0-9]{2}', maxlength:'10', autocomplete:'off'}, false);
        eUntil.value = c.effective_until || '';
        const eTerms = fieldInput(eform, 'Điều khoản chung', 'textarea', 'terms_body', {maxlength:'8000', rows:'3'});
        eTerms.value = c.terms_body;
        const saveBtn = node(eform, 'button', 'Lưu thay đổi hợp đồng');
        saveBtn.type = 'submit';
        eform.onsubmit = async event => {
          event.preventDefault();
          if (!eform.reportValidity()) return;
          const until = eUntil.value.trim();
          await sendAction(c.id, saveBtn, () => api(root() + '/contracts/' + encodeURIComponent(c.id), 'PUT', {
            base_digest: c.digest,
            title: eTitle.value.trim(),
            terms_body: eTerms.value.trim(),
            effective_from: eFrom.value.trim(),
            effective_until: until || null,
          }), 'Đã cập nhật hợp đồng: ' + eTitle.value.trim());
        };
      }

      if (isClient() && c.state === 'sent') {
        const sform = node(article, 'form', null, 'contract-sign');
        const sWrap = node(sform, 'label', null, 'contract-checkbox');
        const sBox = node(sWrap, 'input');
        sBox.type = 'checkbox';
        sBox.required = true;
        node(sWrap, 'span', 'Tôi xác nhận ký hợp đồng này theo mã bản (digest) và giá ' + money(c.base_price_amount, c.currency) + ' ở trên');
        const sBtn = node(sform, 'button', 'Ký hợp đồng');
        sBtn.type = 'submit';
        sform.onsubmit = async event => {
          event.preventDefault();
          if (!sform.reportValidity()) return;
          await sendAction(c.id, sBtn, () => api(root() + '/contracts/' + encodeURIComponent(c.id) + '/sign', 'POST', {digest: c.digest}),
            'Đã ký hợp đồng: ' + c.title);
        };
      }

      if (mayWrite() && c.state !== 'terminated') {
        const term = node(article, 'details', null, 'contract-terminate');
        node(term, 'summary', 'Chấm dứt hợp đồng');
        const tform = node(term, 'form');
        const tWrap = node(tform, 'label', null, 'contract-checkbox');
        const tBox = node(tWrap, 'input');
        tBox.type = 'checkbox';
        tBox.required = true;
        node(tWrap, 'span', 'Tôi xác nhận chấm dứt hợp đồng này; sau khi chấm dứt không thể thêm phụ lục mới');
        const tBtn = node(tform, 'button', 'Xác nhận chấm dứt');
        tBtn.type = 'submit';
        tform.onsubmit = async event => {
          event.preventDefault();
          if (!tform.reportValidity()) return;
          await sendAction(c.id, tBtn, () => api(root() + '/contracts/' + encodeURIComponent(c.id) + '/terminate', 'POST'),
            'Đã chấm dứt hợp đồng: ' + c.title);
        };
      }

      const annexSection = node(article, 'div', null, 'contract-annexes');
      node(annexSection, 'h4', 'Phụ lục (' + (c.annexes || []).length + ')');
      if (mayWrite() && c.state === 'active') {
        const anew = node(annexSection, 'details', null, 'contract-annex-new');
        node(anew, 'summary', 'Thêm phụ lục đánh số');
        const aform = node(anew, 'form');
        let areq = '';
        aform.oninput = () => { if (!areq) areq = crypto.randomUUID(); };
        const aTitle = fieldInput(aform, 'Tiêu đề phụ lục', 'text', 'title', {maxlength:'160', autocomplete:'off'});
        const aDelta = fieldInput(aform, 'Chênh lệch giá (' + c.currency + ', có thể âm hoặc 0)', 'text', 'price_delta', {inputmode:'decimal', pattern:'[+-]?[0-9]{1,12}([.][0-9]{1,2})?', placeholder:'2000000 hoặc -500000', maxlength:'16', autocomplete:'off'});
        const aSummary = fieldInput(aform, 'Tóm tắt thay đổi phạm vi', 'textarea', 'change_summary', {maxlength:'4000', rows:'2'});
        const aBtn = node(aform, 'button', 'Thêm phụ lục');
        aBtn.type = 'submit';
        aform.onsubmit = async event => {
          event.preventDefault();
          if (!aform.reportValidity()) return;
          const minor = parseSignedMinor(aDelta.value);
          if (minor === null) { notice.textContent = 'Không thực hiện được: Chênh lệch giá không hợp lệ.'; return; }
          await sendAction(c.id, aBtn, () => api(root() + '/contracts/' + encodeURIComponent(c.id) + '/annexes', 'POST', {
            request_key: areq || crypto.randomUUID(),
            title: aTitle.value.trim(),
            change_summary: aSummary.value.trim(),
            price_delta_minor: minor,
            currency: c.currency,
          }), 'Đã thêm phụ lục: ' + aTitle.value.trim());
        };
      }

      if (!(c.annexes || []).length) {
        node(annexSection, 'p', 'Chưa có phụ lục nào.', 'empty');
      } else {
        for (const a of c.annexes) {
          const item = node(annexSection, 'div', null, 'contract-annex-item');
          const signPrefix = a.price_delta_minor >= 0 ? '+' : '';
          node(item, 'p', 'Phụ lục ' + a.annex_number + ': ' + a.title + ' · ' + (annexStates[a.state] || a.state) + ' · ' + signPrefix + moneyMinor(a.price_delta_minor, a.currency));
          node(item, 'p', a.change_summary);
          node(item, 'p', 'Mã phụ lục (digest): ' + a.digest, 'contract-digest');
          if (isClient() && c.state === 'active' && a.state === 'sent') {
            const asForm = node(item, 'form', null, 'annex-sign');
            const asWrap = node(asForm, 'label', null, 'contract-checkbox');
            const asBox = node(asWrap, 'input');
            asBox.type = 'checkbox';
            asBox.required = true;
            node(asWrap, 'span', 'Tôi xác nhận ký phụ lục ' + a.annex_number + ' theo mã bản ở trên');
            const asBtn = node(asForm, 'button', 'Ký phụ lục');
            asBtn.type = 'submit';
            asForm.onsubmit = async event => {
              event.preventDefault();
              if (!asForm.reportValidity()) return;
              await sendAction(c.id, asBtn, () => api(root() + '/contracts/' + encodeURIComponent(c.id) + '/annexes/' + encodeURIComponent(a.id) + '/sign', 'POST', {digest: a.digest}),
                'Đã ký phụ lục ' + a.annex_number + ': ' + a.title);
            };
          }
          if (mayWrite() && a.state === 'sent') {
            const aw = node(item, 'details', null, 'annex-withdraw');
            node(aw, 'summary', 'Rút phụ lục');
            const awForm = node(aw, 'form');
            const awWrap = node(awForm, 'label', null, 'contract-checkbox');
            const awBox = node(awWrap, 'input');
            awBox.type = 'checkbox';
            awBox.required = true;
            node(awWrap, 'span', 'Tôi xác nhận rút phụ lục ' + a.annex_number);
            const awBtn = node(awForm, 'button', 'Xác nhận rút phụ lục');
            awBtn.type = 'submit';
            awForm.onsubmit = async event => {
              event.preventDefault();
              if (!awForm.reportValidity()) return;
              await sendAction(c.id, awBtn, () => api(root() + '/contracts/' + encodeURIComponent(c.id) + '/annexes/' + encodeURIComponent(a.id) + '/withdraw', 'POST'),
                'Đã rút phụ lục ' + a.annex_number + ': ' + a.title);
            };
          }
        }
      }
    }

    if (!focus) return;
    const target = list.querySelector('[data-id="' + focus.id + '"]');
    const heading = target && target.querySelector('h3');
    if (heading) { heading.tabIndex = -1; heading.focus(); }
    focus = null;
  }

  by('contract-reload').addEventListener('click', async () => {
    const btn = by('contract-reload'), generation = epoch;
    btn.disabled = true;
    try { await load(); } catch (e) { if (generation === epoch) notice.textContent = refused(e); }
    finally { btn.disabled = false; }
  });

  function scope(t, r, c, u) {
    if (t !== tenant || r !== role || u !== user) {
      epoch++; sows = []; contracts = []; printableCache = {}; focus = null; notice.textContent = '';
      list.replaceChildren(); builtFor = '';
    }
    tenant = t; role = r; user = u; clients = c || [];
    section.hidden = !t;
    fresh.hidden = !mayWrite();
    if (!t) return;
    load().catch(e => { notice.textContent = refused(e); });
  }
  return {scope};
}
