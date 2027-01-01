/* Change requests pinned to a passage of a shared version. The reader marks them under the text on «Phê duyệt»; the editor answers each one in
   the section below the panel. The points of a version are fetched together with it, so they stand there before any button that decides.
   Values are written as text only. */
function createChangePoints(panel, desk, api, notify) {
  const places = {here:'Đoạn này vẫn giữ nguyên chữ.', changed:'Đoạn này đã được viết lại.', gone:'Đoạn này không còn trong bài.'};
  const outcomes = {done:'Đã sửa', not_done:'Không sửa'};
  const typed = new Map(); // review id -> what the reader has not sent yet; a refresh draws the form again
  const keys = new Map(); // the same content after a lost answer is sent with the same key
  let scope = null, reader = null, request = 0, points = new Map(), forms = new Map();

  function add(parent, tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    parent.append(node);
    return node;
  }
  function control(parent, label, tag) { return add(add(parent, 'label', label), tag); }
  const keyOf = (path, body) => {
    const same = path + JSON.stringify(body);
    if (!keys.has(same)) keys.set(same, crypto.randomUUID());
    return keys.get(same);
  };
  const where = point => (point.field === 'title' ? 'Tiêu đề' : 'Dòng ' + point.line) + ' của phiên bản ' + point.version;

  function requested(parent, point) {
    add(parent, 'blockquote', point.quote);
    add(parent, 'p', point.reason_text + (point.note ? ': ' + point.note : ''), 'change-words');
    add(parent, 'small', where(point) + ' · ' + new Date(point.at).toLocaleString('vi-VN'));
  }
  // The request on one side, the text that is there now on the other.
  function comparison(parent, point, title) {
    const row = add(parent, 'div', undefined, 'claim-comparison');
    const asked = add(row, 'div'), now = add(row, 'div');
    add(asked, 'h5', 'Yêu cầu sửa');
    requested(asked, point);
    add(now, 'h5', title);
    add(now, 'p', point.place.state === 'moved' ? 'Đoạn này đã chuyển đến dòng ' + point.place.line + '.' : places[point.place.state]);
    if (point.place.after.length) add(now, 'pre', point.place.after.join('\n'), 'review-preview');
    return now;
  }
  function answerLine(parent, answer) {
    const line = add(parent, 'p', undefined, 'change-words');
    add(line, 'span', answer ? outcomes[answer.outcome] : 'Chưa được trả lời', 'state-chip').dataset.tone = answer?.outcome === 'done' ? 'done' : 'attention';
    if (answer?.note) line.append(' ' + answer.note);
  }

  /* ---- the reader of a version ---- */
  const count = text => Array.from(text).length; // the server counts characters, the page counts UTF-16 units
  function sentences(item) {
    const found = [{field:'title', start:0, quote:item.title}], cutter = new Intl.Segmenter('vi', {granularity:'sentence'});
    let at = 0;
    for (const line of item.preview.split('\n')) {
      let held = '';
      const parts = [...cutter.segment(line)].map(part => part.segment);
      parts.forEach((part, n) => {
        held += part;
        if (count(held.trim()) < 4 && n < parts.length - 1) return; // «1.» belongs to what it numbers
        const quote = Array.from(held.trim()).slice(0, 2000).join('');
        if (quote) found.push({field:'preview', start:at + count(held) - count(held.trimStart()), quote});
        at += count(held);
        held = '';
      });
      at += 1;
    }
    return found;
  }
  function marked(pre) {
    const chosen = getSelection();
    if (!chosen.rangeCount || chosen.isCollapsed) return null;
    const range = chosen.getRangeAt(0);
    if (!pre.contains(range.startContainer) || !pre.contains(range.endContainer)) return null;
    const before = document.createRange();
    before.setStart(pre, 0);
    before.setEnd(range.startContainer, range.startOffset);
    const text = range.toString(), quote = Array.from(text.trim()).slice(0, 2000).join('');
    return quote ? {field:'preview', start:count(before.toString()) + count(text) - count(text.trimStart()), quote} : null;
  }
  function highlight(pre, passage) {
    if (!window.CSS?.highlights) return;
    CSS.highlights.delete('change-passage');
    if (passage?.field !== 'preview' || !pre.firstChild) return;
    const start = Array.from(pre.textContent).slice(0, passage.start).join('').length, range = new Range();
    range.setStart(pre.firstChild, start);
    range.setEnd(pre.firstChild, start + passage.quote.length);
    CSS.highlights.set('change-passage', new Highlight(range));
  }
  document.addEventListener('selectionchange', () => {
    const passage = reader?.pre.isConnected && marked(reader.pre);
    if (passage) reader.choose(passage);
  });

  function mount(pre, {item, path, report}) {
    const host = document.createElement('section');
    host.className = 'change-points';
    pre.after(host);
    if (!report) { add(host, 'p', 'Chưa tải được các điểm cần sửa của phiên bản này. Hãy mở lại phiên bản trước khi quyết định.'); return; }
    if (report.earlier.length) {
      add(host, 'h4', 'Trả lời cho các điểm đã yêu cầu sửa');
      for (const point of report.earlier) answerLine(comparison(host, point, 'Phiên bản này'), point.answer);
    }
    const list = add(host, 'div');
    function draw(now) {
      list.replaceChildren();
      if (!now.points.length) return;
      add(list, 'h4', 'Điểm cần sửa ở phiên bản này (' + now.points.length + ')');
      const items = add(list, 'ol');
      for (const point of now.points) requested(add(items, 'li'), point);
    }
    draw(report);
    if (!report.can_mark) return;

    const form = add(host, 'form'), passages = sentences(item), kept = typed.get(item.id);
    add(form, 'h4', 'Yêu cầu sửa một đoạn');
    add(form, 'p', 'Bôi đen một đoạn trong bài ở trên, hoặc chọn một câu trong danh sách.');
    const pick = control(form, 'Đoạn cần sửa', 'select');
    pick.add(new Option('Chọn một câu', ''));
    const own = new Option('Đoạn đang bôi đen', 'own');
    own.disabled = true;
    pick.add(own);
    passages.forEach((passage, n) => {
      const letters = Array.from(passage.quote);
      pick.add(new Option((passage.field === 'title' ? 'Tiêu đề: ' : '') + (letters.length > 90 ? letters.slice(0, 89).join('') + '…' : passage.quote), n));
    });
    const shown = add(form, 'blockquote');
    shown.setAttribute('role', 'status');
    const reason = control(form, 'Cần sửa vì', 'select');
    reason.add(new Option('Chọn lý do', ''));
    for (const [value, label] of Object.entries(report.reasons)) reason.add(new Option(label, value));
    const note = control(form, 'Nói rõ hơn (không bắt buộc, trừ khi chọn «Ý khác»)', 'textarea');
    note.maxLength = 1000;
    const send = add(form, 'button', 'Thêm điểm cần sửa');
    send.type = 'submit';
    add(form, 'p', item.can_decide ? 'Khi đã đánh dấu đủ, ghi một câu tóm tắt ở ô «Ý kiến của bạn» rồi bấm «Yêu cầu sửa» để trả bản này lại.'
      : 'Các điểm được gửi ngay cho người biên tập. Người có quyền duyệt sẽ quyết định trả bản này lại.');
    let passage = null, marking = kept?.marking || null;
    function choose(next, value) {
      passage = next;
      own.disabled = !marking;
      pick.value = value;
      shown.textContent = next ? next.quote : 'Chưa chọn đoạn nào.';
      highlight(pre, next);
      keep();
    }
    const keep = () => typed.set(item.id, {passage, value:pick.value, reason:reason.value, note:note.value, marking});
    pick.onchange = () => choose(pick.value === '' ? null : pick.value === 'own' ? marking : passages[pick.value], pick.value);
    reason.onchange = note.oninput = keep;
    reader = {pre, choose:next => { marking = next; choose(next, 'own'); }};
    if (kept) { reason.value = kept.reason; note.value = kept.note; }
    choose(kept?.passage || null, kept?.value || '');
    if (kept?.note) note.dispatchEvent(new Event('input', {bubbles:true})); // the guard of unsaved text counts it again
    form.onsubmit = async event => {
      event.preventDefault();
      if (!passage) { pick.focus(); notify('Hãy chọn đoạn cần sửa trước.', true); return; }
      if (!reason.value) { reason.focus(); notify('Hãy chọn lý do cần sửa.', true); return; }
      if (reason.value === 'other' && count(note.value.trim()) < 5) { note.focus(); notify('Hãy nói rõ điều cần sửa (ít nhất 5 ký tự).', true); return; }
      const body = {digest:item.digest, ...passage, end:passage.start + count(passage.quote), reason:reason.value, note:note.value};
      send.disabled = true;
      try {
        const now = await api(path + '/points', 'POST', {...body, request_key:keyOf(path, body)});
        draw(now);
        reason.value = note.value = '';
        marking = null;
        choose(null, '');
        typed.delete(item.id);
        keys.clear();
        form.dispatchEvent(new Event('amc-saved', {bubbles:true}));
        notify('Đã thêm điểm cần sửa.');
      } catch (error) {
        notify(error.status === 409 ? 'Không thêm được: phiên bản này đã đóng, đã hết hạn hoặc đã đủ 50 điểm. Hãy tải lại.' : error.message, true);
      } finally { send.disabled = false; }
    };
  }
  // Keep the response with the exact review object, even for identical previews
  // and overlapping requests. A discarded response never mounts its controls.
  const reports = new WeakMap();
  function attach(pre, item) {
    const received = reports.get(item);
    if (received) mount(pre, {item, ...received});
  }

  /* ---- the editor ---- */
  function openDraft(id) {
    const pick = panel.querySelector('select[aria-label="Bản làm việc"]');
    if (!pick || ![...pick.options].some(option => option.value === id)) { notify('Hãy làm mới workspace rồi mở lại bản cần sửa.', true); return; }
    pick.closest('details').open = true;
    if (pick.value !== id) { pick.value = id; pick.dispatchEvent(new Event('change')); } // drawing it again would drop typed text
    pick.focus();
  }
  function answerForm(tenant, role, point) {
    const form = document.createElement('form'), last = point.answer || point.fallen;
    const outcome = control(form, 'Kết quả', 'select');
    outcome.add(new Option('Chọn kết quả', ''));
    for (const [value, label] of Object.entries(outcomes)) outcome.add(new Option(label, value));
    outcome.value = last?.outcome || '';
    const note = control(form, 'Đã làm gì, hoặc vì sao không sửa', 'textarea');
    note.maxLength = 1000;
    note.value = last?.note || '';
    const send = add(form, 'button', 'Lưu câu trả lời');
    send.type = 'submit';
    const before = [outcome.value, note.value];
    form.typed = () => outcome.value !== before[0] || note.value !== before[1];
    form.onsubmit = async event => {
      event.preventDefault();
      const {document:item, point:now} = points.get(point.id);
      if (!outcome.value) { outcome.focus(); notify('Hãy chọn «Đã sửa» hoặc «Không sửa».', true); return; }
      if (count(note.value.trim()) < 5 && (outcome.value === 'not_done' || now.place.state === 'here')) {
        note.focus();
        notify(outcome.value === 'not_done' ? 'Hãy ghi vì sao không sửa (ít nhất 5 ký tự).' : 'Đoạn này vẫn giữ nguyên chữ. Hãy ghi đã làm gì (ít nhất 5 ký tự).', true);
        return;
      }
      const path = '/api/tenants/' + tenant + '/deliverables/' + encodeURIComponent(item.id) + '/change-points/' + encodeURIComponent(point.id) + '/answers';
      const body = {outcome:outcome.value, note:note.value, expected_qa_revision:item.qa_revision, expected_content_digest:item.content_digest};
      send.disabled = true;
      try {
        await api(path, 'POST', {...body, key:keyOf(path, body)});
        forms.delete(point.id);
        notify('Đã lưu câu trả lời.');
        await show(tenant, role, point.id);
      } catch (error) {
        const stale = [409, 412].includes(error.status);
        notify(stale ? 'Bản nháp đã thay đổi hoặc đang chờ QA. Danh sách đã được tải lại, hãy xem rồi lưu lại.' : error.message, true);
        if (stale) await show(tenant, role);
      } finally { send.disabled = false; }
    };
    return form;
  }
  function draw(list, tenant, role, saved) {
    const focused = document.activeElement, writes = ['editor', 'admin', 'owner'].includes(role), old = forms;
    points = new Map(); forms = new Map();
    const body = document.createDocumentFragment();
    const title = add(body, 'h3', 'Điểm được yêu cầu sửa');
    title.id = 'change-points-title';
    title.tabIndex = -1;
    add(body, 'p', 'Trả lời từng điểm trước khi gửi bản sửa đi QA. Người yêu cầu đọc câu trả lời bên cạnh đoạn đã sửa của phiên bản sau.');
    for (const item of list.items) {
      const box = add(body, 'article'), head = add(box, 'h4', item.title + ' '), reading = ['submitted', 'approved'].includes(item.status);
      add(head, 'span', item.open ? 'Còn ' + item.open + '/' + item.points.length + ' điểm chưa trả lời' : 'Đã trả lời đủ', 'state-chip').dataset.tone = item.open ? 'attention' : 'done';
      add(box, 'small', scope.document(item));
      if (item.with_customer) add(box, 'p', 'Phiên bản này vẫn đang chờ duyệt, người đọc có thể thêm điểm.');
      if (item.approved) add(box, 'p', 'Phiên bản này đã được duyệt nhưng còn điểm cần xem. Trả lời để ghi lại cách xử lý, hoặc sửa bản nháp rồi gửi lại.');
      if (reading) add(box, 'p', 'Bản này đang ở bước QA. Muốn đổi câu trả lời, hãy sửa bản nháp trước.');
      if (writes && !reading) {
        const open = add(box, 'button', 'Mở bản để sửa', 'secondary');
        open.type = 'button';
        open.onclick = () => openDraft(item.id);
      }
      for (const point of item.points) {
        points.set(point.id, {document:item, point});
        const now = comparison(box, point, 'Bản nháp hiện tại');
        answerLine(now, point.answer);
        if (point.fallen) add(now, 'p', 'Đoạn này đã đổi sau câu trả lời trước. Hãy xem lại rồi lưu câu trả lời.');
        if (!writes || reading) continue;
        const kept = old.get(point.id), form = kept?.typed() ? kept : answerForm(tenant, role, point);
        forms.set(point.id, form);
        now.append(form);
      }
    }
    if (list.more) add(body, 'p', 'Danh sách chỉ hiện 50 tài liệu: bản đang sửa trước, rồi đến bản được chia sẻ gần nhất.');
    desk.replaceChildren(body);
    desk.hidden = !list.items.length;
    if (saved) (forms.get(saved)?.querySelector('button') || (desk.hidden ? panel.querySelector('h2') : title))?.focus();
    else if (focused?.isConnected && desk.contains(focused)) focused.focus();
  }
  async function show(tenant, role, saved, current = scope) {
    scope = current;
    if (role === 'client_viewer') { desk.hidden = true; return; }
    const ticket = ++request;
    let list;
    try { list = await api('/api/tenants/' + tenant + '/change-points'); }
    catch {
      if (ticket !== request) return;
      desk.hidden = false;
      desk.querySelector('.change-failed')?.remove();
      const line = add(desk, 'p', 'Chưa tải được danh sách điểm cần sửa. ', 'change-failed'), again = add(line, 'button', 'Thử lại');
      again.type = 'button';
      again.onclick = () => show(tenant, role);
      return;
    }
    if (ticket === request) draw(list, tenant, role, saved);
  }
  function reset() {
    request++;
    typed.clear(); keys.clear(); points.clear(); forms.clear();
    scope = reader = null;
    desk.replaceChildren();
    desk.hidden = true;
  }
  // The function the review panel calls the server with.
  async function watched(path, method = 'GET', ...rest) {
    if (method === 'GET' && /\/reviews\/[^/?]+$/.test(path)) {
      const [item, report] = await Promise.all([api(path, method, ...rest), api(path + '/points').catch(() => null)]);
      reports.set(item, {path, report});
      return item;
    }
    try { return await api(path, method, ...rest); }
    catch (error) {
      if (error.status === 409 && error.message.startsWith('Answer every marked change request')) {
        document.getElementById('change-points-title')?.focus();
        throw Object.assign(new Error('Chưa gửi QA được: còn điểm được yêu cầu sửa chưa có câu trả lời. Xem mục «Điểm được yêu cầu sửa».'), {status:409});
      }
      throw error;
    }
  }
  return {api:watched, attach, show, reset};
}
