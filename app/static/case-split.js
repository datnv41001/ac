/* E8a · The catalog owns the lifetime and authority of this pane. Only the server assigns pieces to SKUs. */
function createCaseSplit({el, guard, api, canWrite, signal, brand, route, openItem}) {
  const root = el('section'), toggle = button('Quy đổi thùng và cái', expand), body = el('div');
  root.id = 'case-split';
  root.setAttribute('aria-label', 'Quy đổi thùng và cái');
  body.id = 'case-split-body';
  toggle.setAttribute('aria-controls', body.id);
  toggle.setAttribute('aria-expanded', 'false');
  body.hidden = true;
  root.append(toggle, body);

  const labels = {
    case_not_approved: 'Thùng chưa có bản được duyệt.',
    composition_missing: 'Chưa có quy cách đóng thùng.',
    component_not_current: 'Cần kiểm tra lại phiên bản của mã hàng trong thùng.',
    nested_case: 'Có một thùng khác bên trong. Cần khai từng mã hàng.',
    sku_quantity_missing: 'Chưa biết số cái của từng mã hàng.',
  };
  const number = n => n == null ? 'chưa rõ' : n.toLocaleString('vi-VN');
  const caption = item => [item.sku, item.name].filter(Boolean).join(' · ');
  function button(text, action) {
    const b = el('button', text);
    b.type = 'button';
    b.className = 'secondary';
    b.onclick = action;
    return b;
  }
  function note(id) {
    const p = el('p');
    p.id = 'case-split-' + id + '-notice';
    p.setAttribute('aria-live', 'polite');
    return p;
  }
  function question(parent, item, gap) {
    const link = el('a', 'Xem trong danh mục');
    link.href = '#/knowledge?brand=' + encodeURIComponent(brand);
    link.onclick = event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      guard(() => openItem(item.revision));
    };
    const reason = el('p', [labels[gap.reason], ...gap.skus].join(' '));
    parent.append(reason, link);
  }
  const tabs = el('div'), panels = [el('div'), el('div')], buttons = [];
  const [calculator, queue] = panels;
  const status = note('result'), queueStatus = note('queue'), waiting = el('div'), results = el('div');
  const reload = button('Tải lại quy cách', () => guard(options));
  const form = el('form'), inputs = el('div'), lines = [];
  const more = button('Thêm dòng', () => add(true)), submit = el('button', 'Quy đổi');
  const actions = el('div');
  actions.className = 'catalog-tools';
  actions.append(more, submit);
  submit.type = 'submit';
  form.append(inputs, actions);
  form.hidden = true;
  calculator.append(reload, form, status, results);
  queue.append(button('Đọc lại câu hỏi', () => guard(questions)), queueStatus, waiting);
  tabs.setAttribute('role', 'tablist');
  tabs.setAttribute('aria-label', 'Quy cách thùng');
  let active = canWrite ? 0 : 1, choices = [], pending = null, reading = 0, busy = false;
  ['Tính số lượng', 'Câu hỏi cho danh mục'].forEach((name, i) => {
    const tab = button(name, () => select(i));
    tab.id = 'case-tab-' + i;
    panels[i].id = 'case-panel-' + i;
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', panels[i].id);
    panels[i].setAttribute('role', 'tabpanel');
    panels[i].setAttribute('aria-labelledby', tab.id);
    tab.onkeydown = event => {
      const target = {ArrowLeft: 1-i, ArrowRight: 1-i, Home: 0, End: 1}[event.key];
      if (canWrite && target != null) {
        event.preventDefault();
        buttons[target].focus();
        select(target);
      }
    };
    buttons.push(tab);
    if (i || canWrite) tabs.append(tab);
  });
  body.append(tabs, ...(canWrite ? panels : [queue]));
  function expand() {
    body.hidden = !body.hidden;
    toggle.setAttribute('aria-expanded', String(!body.hidden));
    if (!body.hidden) select(active);
  }
  function select(i) {
    active = i;
    panels.forEach((panel, n) => {
      panel.hidden = n !== i;
      buttons[n].setAttribute('aria-selected', String(n === i));
      buttons[n].tabIndex = n === i ? 0 : -1;
    });
    if (i) guard(questions);
    else if (form.hidden) guard(options);
  }
  function invalidate() {
    pending = null;
    results.replaceChildren();
    if (choices.length) status.textContent = '';
  }
  function choose(picker) {
    const previous = picker.value;
    picker.replaceChildren(new Option('Chọn thùng', ''));
    for (const item of choices) picker.add(new Option(caption(item) + ' · ' + number(item.total_units) + ' cái', item.subject));
    if (choices.some(c => c.subject === previous)) picker.value = previous;
  }
  function controls(locked) {
    busy = locked;
    reload.disabled = locked;
    submit.disabled = locked || !choices.length;
    more.disabled = locked || !choices.length || lines.length >= 24;
    lines.forEach(({row, legend, drop}, i) => {
      row.disabled = locked;
      legend.textContent = 'Dòng ' + (i + 1);
      drop.hidden = lines.length === 1;
    });
  }
  function add(focus) {
    if (busy || lines.length >= 24) return;
    const row = el('fieldset'), legend = el('legend'), fields = el('div');
    row.className = 'catalog-kpi-definition';
    fields.className = 'catalog-form';
    function field(title, node) {
      const label = el('label', title);
      node.required = true;
      label.append(node);
      fields.append(label);
      return node;
    }
    const box = field('Thùng', el('select')), unit = field('Đơn vị', el('select')), quantity = field('Số lượng', el('input'));
    choose(box);
    unit.add(new Option('Thùng', 'box'));
    unit.add(new Option('Cái', 'piece'));
    quantity.inputMode = 'numeric';
    quantity.placeholder = '1 – 1.000.000';
    quantity.oninput = () => {
      const ok = /^[0-9]+$/.test(quantity.value) && Number(quantity.value) >= 1 && Number(quantity.value) <= 1000000;
      quantity.setCustomValidity(ok ? '' : 'Nhập số nguyên từ 1 đến 1.000.000.');
    };
    const drop = button('Bỏ dòng', () => {
      const i = lines.findIndex(line => line.row === row);
      lines.splice(i, 1);
      row.remove();
      invalidate();
      controls(false);
      lines[Math.min(i, lines.length - 1)].box.focus();
    });
    fields.append(drop);
    row.append(legend, fields);
    inputs.append(row);
    lines.push({row, legend, drop, box, unit, quantity});
    invalidate();
    controls(false);
    if (focus) box.focus();
  }
  form.oninput = invalidate;
  function failed(err, target, text) {
    if (signal.aborted) return;
    if ([401, 403, 404].includes(err.status)) throw err;
    target.textContent = text;
  }
  async function options() {
    if (busy) return;
    invalidate();
    controls(true);
    choices = [];
    status.textContent = 'Đang đọc quy cách…';
    try {
      const answer = await api(route + '/options', 'GET', null, false, signal);
      if (signal.aborted) return;
      choices = answer.items;
      for (const line of lines) choose(line.box);
      controls(false);
      form.hidden = !choices.length;
      if (choices.length && !lines.length) add(false);
      status.textContent = choices.length ? '' : 'Chưa có thùng nào được duyệt quy cách.';
    } catch (err) {
      failed(err, status, 'Chưa đọc được quy cách. Hãy tải lại.');
    } finally { controls(false); }
  }
  function show(line, i) {
    const item = el('div'), detail = el('div');
    item.className = 'item';
    detail.append(el('strong', (i + 1) + '. ' + caption(line.case)),
      el('p', number(line.cases) + ' thùng · Tổng ' + number(line.pieces) + ' cái'));
    for (const sku of line.skus)
      detail.append(el('p', caption(sku) + ' · ' + (sku.quantity == null ? 'Chưa rõ số lượng' : number(sku.quantity) + ' cái')));
    if (line.remainder_pieces) detail.append(el('p', 'Lẻ ' + number(line.remainder_pieces) + ' cái, chưa biết là mã nào.'));
    if (line.unassigned_pieces) detail.append(el('p', number(line.unassigned_pieces) + ' cái trong thùng chưa rõ phân bổ.'));
    if (line.question) question(detail, line.case, line.question);
    item.append(detail);
    results.append(item);
  }
  form.onsubmit = event => {
    event.preventDefault();
    if (busy || !canWrite || !choices.length) return;
    const request = lines.map(({box, unit, quantity}) => ({
      case: choices.find(c => c.subject === box.value).revision, unit: unit.value, quantity: Number(quantity.value),
    }));
    pending ??= {key: crypto.randomUUID(), lines: request};
    controls(true);
    results.replaceChildren();
    status.textContent = 'Đang quy đổi…';
    guard(async () => {
      try {
        const answer = await api(route, 'POST', pending, false, signal);
        if (signal.aborted) return;
        pending = null;
        answer.lines.forEach(show);
        status.textContent = 'Đã quy đổi ' + answer.lines.length + ' dòng.' + (answer.questions ? ' Có ' + answer.questions + ' dòng cần kiểm tra quy cách.' : '');
        if (active === 1) guard(questions);
      } catch (err) {
        if (err.status === 409) {
          choices = [];
          status.textContent = 'Danh mục đã thay đổi. Hãy tải lại quy cách rồi kiểm tra số lượng.';
          reload.disabled = false;
          reload.focus();
        } else failed(err, status, 'Chưa quy đổi được. Hãy thử lại.');
      } finally { controls(false); }
    });
  };
  async function questions() {
    const ticket = ++reading;
    waiting.replaceChildren();
    queueStatus.textContent = 'Đang đọc câu hỏi…';
    try {
      const answer = await api(route, 'GET', null, false, signal);
      if (ticket !== reading || signal.aborted) return;
      queueStatus.textContent = answer.questions.length ? '' : 'Không có câu hỏi cho danh mục.';
      for (const gap of answer.questions) {
        const item = el('div'), detail = el('div');
        item.className = 'item';
        detail.append(el('strong', caption(gap.case)), el('p', gap.waiting.length + ' lượt chờ'));
        question(detail, gap.case, gap);
        item.append(detail);
        waiting.append(item);
      }
    } catch (err) {
      if (ticket === reading) failed(err, queueStatus, 'Chưa đọc được câu hỏi. Hãy thử lại.');
    }
  }
  return root;
}
