/* One guard against losing typed text on refresh, workspace switch, account switch or close. Values live only in this closure.

   A control counts as unsaved while it is still on the page, belongs to a writing form and differs from the value it had before the
   person's first change. A redrawn or reset form therefore stops counting by itself.
   Counted kinds: KINDS below. Never counted:
   - password, file, radio, search, month, week, range and color inputs, and read-only controls;
   - anything outside the workspace and the account page (sign-in, theme, top bar);
   - filters: a control whose label starts with «Tìm» or «Lọc», or [role=search];
   - selectors of what is shown, by their label in SCOPE: workspace, client, brand, campaign, page, month, period, version, scene, role at work;
   - a select outside a <form>, unless a text field stands beside it in the same block;
   - [data-unsaved="never"], for a panel that knows better.
   data-studio-dirty="true" on a panel counts as one unsaved thing. A panel that saves without redrawing its form dispatches a bubbling
   «amc-saved» event on it. */
function createUnsavedGuard({open}) {
  const KINDS = new Set(['textarea', 'text', 'email', 'url', 'tel', 'number', 'date', 'datetime-local', 'time', 'select-one', 'select-multiple', 'checkbox']);
  const FILTER = /^(tìm|lọc)(?=\s|$)/iu;
  const SCOPE = /^(không gian làm việc|khách hàng|thương hiệu|chiến dịch|bản làm việc|lịch sử bản|cảnh cần sửa|vai trò đang làm việc)(?=\s|$)|^(trang|tháng|kỳ)( đang xem| báo cáo)?$/iu;
  const AREA = '#workspace,#onboarding', DIRTY = '[data-studio-dirty="true"]';
  const seen = new Map(); // control -> {before, touched}
  const dropped = new WeakSet(); // studio panels whose edits the person let go: not asked about again until someone types there
  let attached = false, answer = null;

  const words = node => [...node.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join(' ').replace(/\s+/g, ' ').trim();
  const label = el => el.getAttribute('aria-label') || (el.labels?.[0] && words(el.labels[0])) || el.placeholder || 'Ô nhập';
  const value = el => el.type === 'checkbox' ? String(el.checked)
    : el.type === 'select-multiple' ? JSON.stringify([...el.selectedOptions].map(o => o.value)) : el.value;
  // Used when a script changed a control nobody had focused before.
  const initial = el => {
    if (el.type === 'checkbox') return String(el.defaultChecked);
    if (!el.options) return el.defaultValue;
    const chosen = [...el.options].filter(o => o.defaultSelected);
    return el.multiple ? JSON.stringify(chosen.map(o => o.value)) : (chosen.at(-1) || el.options[0])?.value ?? '';
  };
  function writes(el) {
    if (!KINDS.has(el.type) || el.readOnly || !el.closest(AREA) || el.closest('[data-unsaved="never"],[role=search]') || FILTER.test(label(el))) return false;
    if (!el.options) return true;
    if (SCOPE.test(label(el))) return false;
    const block = (el.closest('label') || el).parentElement;
    return Boolean(el.closest('form') || block.querySelector(':scope > textarea,:scope > label > textarea,:scope > label > input:not([type=checkbox])'));
  }
  function place(el) {
    const screen = el.closest('[data-screen]')?.dataset.screen;
    const name = document.querySelector('a[data-route="' + screen + '"]')?.getAttribute('aria-label') || 'Không gian làm việc';
    const part = el.closest('#workspace-forms form')?.querySelector('h4');
    return part ? name + ' · ' + words(part) : name;
  }
  function pending(keeps) {
    for (const el of seen.keys()) if (!el.isConnected) seen.delete(el);
    const found = [...document.querySelectorAll(DIRTY)].filter(host => host.closest(AREA) && !dropped.has(host));
    for (const [el, was] of seen) if (was.touched && !el.closest(DIRTY) && writes(el) && value(el) !== was.before) found.push(el);
    return found.filter(el => !keeps || !el.closest(keeps))
      .sort((a, b) => a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1);
  }
  const unsaved = () => pending().map(el => ({panel: place(el), control: el.matches(DIRTY) ? 'Studio' : label(el)}));

  function warn(event) {
    if (pending().length) { event.preventDefault(); event.returnValue = true; }
  }
  function update() {
    const needed = pending().length > 0;
    if (needed === attached) return;
    attached = needed;
    window[needed ? 'addEventListener' : 'removeEventListener']('beforeunload', warn);
  }
  const settle = root => {
    for (const el of seen.keys()) if (root.contains(el)) seen.set(el, {before: value(el), touched: false});
    update();
  };

  // Capture: some panels stop the event or dispatch one that does not bubble.
  const control = event => event.target?.matches?.('input,textarea,select') ? event.target : null;
  document.addEventListener('focusin', event => {
    const el = control(event);
    if (el && !seen.get(el)?.touched) seen.set(el, {before: value(el), touched: false});
  }, true);
  for (const kind of ['input', 'change']) document.addEventListener(kind, event => {
    const el = control(event);
    if (!el) return;
    dropped.delete(el.closest(DIRTY));
    if (seen.has(el)) seen.get(el).touched = true; else seen.set(el, {before: initial(el), touched: true});
    update();
  }, true);
  document.addEventListener('reset', event => queueMicrotask(() => settle(event.target)), true);
  document.addEventListener('amc-saved', event => settle(event.target));
  new MutationObserver(update).observe(document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['data-studio-dirty']});

  const dialog = document.createElement('dialog'), text = document.createElement('p'), row = document.createElement('div');
  dialog.className = 'unsaved-dialog';
  text.id = 'unsaved-question';
  dialog.setAttribute('aria-labelledby', text.id);
  const buttons = [['Ở lại', false], ['Bỏ thay đổi', true]].map(([title, leave]) => {
    const button = document.createElement('button');
    button.type = 'button'; button.textContent = title; button.className = leave ? 'secondary' : '';
    button.onclick = () => finish(leave);
    return button;
  });
  buttons[0].autofocus = true;
  row.append(...buttons); dialog.append(text, row); document.body.append(dialog);
  dialog.addEventListener('cancel', event => { event.preventDefault(); finish(false); });
  dialog.addEventListener('close', () => { if (!dialog.open) finish(false); }); // a browser may close it without the cancel event
  function finish(leave, silent = false) {
    if (!answer) return;
    const {resolve, items} = answer;
    answer = null;
    dialog.close();
    if (leave) items.forEach(drop);
    else if (!silent) show(items.find(el => el.isConnected));
    update();
    resolve(leave);
  }
  // Put the old value back and tell the panel, so that a draft it holds in memory is dropped too.
  function drop(el) {
    if (el.matches(DIRTY)) { dropped.add(el); return; }
    const was = seen.get(el);
    if (!was || !el.isConnected) return;
    seen.delete(el);
    if (el.type === 'checkbox') el.checked = was.before === 'true';
    else if (el.type === 'select-multiple') for (const o of el.options) o.selected = JSON.parse(was.before).includes(o.value);
    else el.value = was.before;
    el.dispatchEvent(new Event(el.options || el.type === 'checkbox' ? 'change' : 'input', {bubbles: true}));
    seen.delete(el);
  }
  function show(el) {
    if (!el) return;
    const screen = el.closest('[data-screen]')?.dataset.screen;
    if (screen && document.body.dataset.screen !== screen) open(screen);
    for (let box = el.parentElement; box; box = box.parentElement) {
      if (box.tagName === 'DETAILS') box.open = true;
      if (box.hidden && box.id) document.querySelector('button[aria-controls="' + box.id + '"]')?.click();
    }
    (el.matches(DIRTY) ? el.querySelector('textarea,input,button') : el)?.focus();
  }

  return {
    unsaved,
    hasPending: within => pending().some(el => within.contains(el)),
    /* True when nothing is lost or the person lets it go. `keeps` is a selector of forms the next step leaves as they are. */
    async mayLeave({keeps, within, except} = {}) {
      if (answer) return false;
      // A local redraw replaces one panel, and may be saving one form inside that panel.
      const items = pending(keeps).filter(el => (!within || within.contains(el)) && !except?.contains(el));
      if (!items.length) return true;
      text.textContent = 'Bạn còn nội dung chưa lưu ở: ' + [...new Set(items.map(place))].join(', ') + '. Bỏ các thay đổi này?';
      return new Promise(resolve => { answer = {resolve, items}; dialog.showModal(); buttons[0].focus(); });
    },
    /* The screen is being cleared (new workspace, lost session or rights): nothing is asked, an open question goes away. */
    forget() { finish(false, true); seen.clear(); update(); },
  };
}
