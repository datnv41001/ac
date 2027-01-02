/* One research desk per brand. Only the live form holds the pasted documents. */
function createResearchDesk(api, workspace, unsaved) {
  const by = id => document.getElementById(id);
  const root = by('research-desk'), context = by('knowledge-context');
  const notice = by('research-notice'), list = by('research-list'), reload = by('research-reload');
  const editor = by('research-new'), form = by('research-form');
  let scope = '', path = '', writing = false, busy = false, controller, offset = 0, loaded = false;
  const limit = 20;
  function add(parent, tag, text, cls) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    parent.append(node);
    return node;
  }
  function button(parent, label, action) {
    const b = add(parent, 'button', label, action ? 'secondary' : '');
    b.type = action ? 'button' : 'submit';
    if (action) b.onclick = action;
    return b;
  }
  function field(parent, label, kind = 'text', max = 160) {
    const area = kind === 'textarea';
    const node = add(add(parent, 'label', label), area ? 'textarea' : 'input');
    if (area) node.rows = max > 600 ? 5 : 2;
    else node.type = kind;
    node.required = true;
    node.maxLength = max;
    node.autocomplete = 'off';
    return node;
  }
  function lock(value) {
    busy = editor.inert = list.inert = reload.disabled = value;
    root.setAttribute('aria-busy', String(value));
  }
  function clear() {
    controller?.abort();
    loaded = false;
    for (const node of root.querySelectorAll('input,textarea')) node.value = '';
    form.replaceChildren();
    form.onsubmit = form.oninput = null;
    editor.open = false;
    list.replaceChildren();
    notice.textContent = '';
    lock(false);
  }
  function failed(err) {
    if ([401,403,404].includes(err.status)) {
      clear();
      editor.hidden = true;
      notice.textContent = 'Không còn quyền xem hoặc không tìm thấy nội dung. Hãy tải lại.';
    } else if (err.status === 422) {
      notice.textContent = 'Kiểm tra ngày, câu trích và các số trong ý rút ra. Mỗi số phải có trong câu trích.';
    } else if (err.status === 409) {
      notice.textContent = 'Nguồn hoặc ý đã thay đổi. Hãy tải lại để kiểm tra.';
    } else {
      notice.textContent = [413,429].includes(err.status) ? err.message : 'Chưa xác nhận được kết quả. Hãy thử lại.';
    }
    notice.focus();
  }
  function submit(target, route, build, message) {
    // One key per edit. Retrying the same request needs no second copy of the document.
    let key;
    target.oninput = () => { key = null; };
    target.onsubmit = async event => {
      event.preventDefault();
      if (busy || !writing) return;
      const body = build();
      if (!body) return;
      const mine = controller;
      if (!await unsaved.mayLeave({within: list, except: target}) || mine !== controller || busy) return;
      key ??= crypto.randomUUID();
      lock(true);
      notice.textContent = 'Đang lưu…';
      try {
        await api(path + route, 'POST', {key, ...body}, false, mine.signal);
        if (mine !== controller) return;
        if (target === form) {
          for (const node of form.querySelectorAll('input,textarea')) node.value = '';
          editor.open = false;
          compose();
        }
        await load(target === form ? 0 : offset, message);
      } catch (err) {
        if (mine !== controller) return;
        lock(false);
        failed(err);
      }
    };
  }

  function compose() {
    form.replaceChildren();
    const sources = add(form, 'div'), rows = [];
    const more = button(form, 'Thêm nguồn', () => append(true));
    const statement = field(form, 'Ý rút ra', 'textarea', 600);
    button(form, 'Lưu ý nghiên cứu');
    function count() {
      more.disabled = rows.length >= 4;
      rows.forEach((row, i) => {
        row.legend.textContent = 'Nguồn ' + (i + 1);
        row.remove.hidden = rows.length === 1;
      });
      form.oninput();
    }
    function append(focus) {
      if (rows.length >= 4) return;
      const group = add(sources, 'fieldset', null, 'catalog-kpi-definition');
      const legend = add(group, 'legend');
      const publisher = field(group, 'Nhà phát hành'), documentName = field(group, 'Tên tài liệu');
      const date = field(group, 'Ngày tài liệu', 'date'), rights = field(group, 'Quyền sử dụng');
      const text = field(group, 'Nội dung tài liệu', 'textarea', 60000);
      text.placeholder = 'Dán tài liệu được phép dùng. Bôi một câu trong một đoạn.';
      text.spellcheck = false;
      const status = add(group, 'p');
      status.setAttribute('role','status');
      let selection;
      const lines = value => value.split('\n').filter(line => line.trim());
      text.oninput = () => {
        selection = null;
        status.textContent = text.value ? lines(text.value).length + ' đoạn' : '';
      };
      button(group, 'Dùng câu đã chọn', () => {
        const start = text.selectionStart, excerpt = text.value.slice(start, text.selectionEnd).trim();
        selection = null;
        form.oninput();
        if (!excerpt || excerpt.includes('\n') || excerpt.length > 600) {
          status.textContent = 'Chọn một câu trong một đoạn, tối đa 600 ký tự.';
          text.focus();
          return;
        }
        const at = text.value.indexOf(excerpt, start);
        const paragraph = lines(text.value.slice(0, text.value.lastIndexOf('\n', at) + 1)).length + 1;
        selection = {paragraph, excerpt};
        status.textContent = 'Đoạn ' + paragraph + ' · Đã chọn ' + excerpt.length + ' ký tự.';
      });
      const remove = button(group, 'Bỏ nguồn', () => {
        if (unsaved.hasPending(group) && !window.confirm('Bỏ nguồn đang nhập?')) return;
        rows.splice(rows.indexOf(row), 1);
        text.value = '';
        group.remove();
        count();
        rows[0].publisher.focus();
      });
      const row = {legend, remove, publisher, read() {
        if (!selection) {
          status.textContent = 'Bôi một câu rồi bấm «Dùng câu đã chọn».';
          text.focus();
          return null;
        }
        return {publisher:publisher.value, document:documentName.value, date:date.value,
          rights:rights.value, text:text.value, ...selection};
      }};
      rows.push(row);
      count();
      if (focus) publisher.focus();
    }
    submit(form, '', () => {
      const sources = rows.map(row => row.read());
      return sources.every(Boolean) ? {sources, statement:statement.value} : null;
    }, 'Đã lưu ý nghiên cứu.');
    append(false);
  }

  function show(item) {
    const box = add(list, 'details'), summary = add(box, 'summary');
    const chip = add(summary, 'span', item.transferred ? 'Đã chuyển' : item.ready ? 'Đạt' : 'Chưa đạt', 'state-chip');
    if (!item.ready) chip.dataset.tone = 'attention';
    summary.append(' ' + item.statement);
    for (const source of item.sources) {
      const detail = add(add(box, 'div', null, 'item'), 'div');
      add(detail, 'q', source.excerpt);
      add(detail, 'p', source.publisher + ' · ' + source.document + ' · Đoạn ' + source.paragraph);
      add(detail, 'small', source.date.split('-').reverse().join('/') + ' · ' + source.rights);
    }
    if (item.independent < 2) add(box, 'p', 'Cần ít nhất hai nguồn độc lập.');
    if (item.challenge) {
      add(box, 'strong', 'Cách hiểu khác');
      add(box, 'p', item.challenge.alternative);
      add(box, 'strong', 'Điều còn thiếu');
      add(box, 'p', item.challenge.missing);
    } else if (writing && item.can_challenge) {
      const challenge = add(box, 'form');
      const alternative = field(challenge, 'Cách hiểu khác', 'textarea', 600);
      const missing = field(challenge, 'Điều còn thiếu', 'textarea', 600);
      button(challenge, 'Gửi phản biện');
      submit(challenge, '/' + encodeURIComponent(item.id) + '/challenges',
        () => ({alternative:alternative.value, missing:missing.value}), 'Đã lưu phản biện.');
    } else add(box, 'p', 'Cần một người khác phản biện.');
    if (writing && item.ready && !item.transferred) {
      if (!item.can_transfer) add(box, 'p', 'Cần duyệt nguồn khớp nhà phát hành, tên tài liệu và câu trích.');
      else {
        const transfer = add(box, 'form');
        button(transfer, 'Chuyển sang quan sát');
        submit(transfer, '/' + encodeURIComponent(item.id) + '/transfer', () => ({}), 'Đã chuyển sang quan sát.');
      }
    }
  }
  async function load(next, saved = '') {
    lock(true);
    loaded = true;
    list.replaceChildren();
    notice.textContent = 'Đang tải…';
    const mine = controller;
    try {
      const page = await api(path + '?offset=' + next + '&limit=' + limit, 'GET', null, false, mine.signal);
      if (mine !== controller) return;
      offset = next;
      editor.hidden = !writing;
      if (writing && !form.childElementCount) compose();
      if (!page.items.length) add(list,'p',writing ? 'Chưa có ý nào. Lập ở Đưa tài liệu vào.' : 'Chưa có ý nào.', 'empty');
      page.items.forEach(show);
      if (offset) button(list, 'Trang trước', () => changePage(offset - limit));
      if (page.more) button(list, 'Trang sau', () => changePage(offset + limit));
      notice.textContent = saved;
      if (saved) notice.focus();
    } catch (err) {
      if (mine !== controller) return;
      failed(err);
      if (saved) notice.textContent = saved + ' ' + notice.textContent;
    } finally {
      if (mine === controller) lock(false);
    }
  }
  async function changePage(next) {
    const mine = controller;
    if (busy || !await unsaved.mayLeave({within:list}) || mine !== controller || busy) return;
    if (controller.signal.aborted) controller = new AbortController();
    await load(next);
  }
  function follow() {
    const {tenant, role, user} = workspace();
    const client = by('knowledge-client')?.value, brand = by('knowledge-brand')?.value;
    const next = tenant && user && client && brand && ['admin','owner','editor','viewer'].includes(role)
      ? [tenant,client,brand,user,role].join('/') : '';
    if (next !== scope) {
      clear();
      scope = next;
      root.hidden = !next;
      editor.hidden = true;
      if (!next) return;
      controller = new AbortController();
      path = '/api/tenants/' + encodeURIComponent(tenant) + '/clients/' + encodeURIComponent(client)
        + '/brands/' + encodeURIComponent(brand) + '/research-desk';
      writing = role !== 'viewer';
      offset = 0;
    }
    if (!scope || root.classList.contains('screen-off') || loaded) return;
    void load(0);
  }
  const leave = () => !unsaved.hasPending(root) || window.confirm('Bỏ nội dung nghiên cứu chưa lưu?');
  context.addEventListener('change', event => {
    if (!scope || leave()) return;
    event.stopImmediatePropagation();
    event.target.value = scope.split('/')[event.target.id === 'knowledge-client' ? 1 : 2];
  }, true);
  document.addEventListener('amc-open-brand', event => {
    if (scope && event.detail && event.detail !== scope.split('/')[2] && !leave()) event.stopImmediatePropagation();
  }, true);
  reload.onclick = () => changePage(0);
  new MutationObserver(follow).observe(context, {childList:true});
  new MutationObserver(follow).observe(root, {attributes:true, attributeFilter:['class']});
  return follow;
}
