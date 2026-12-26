/* Callbacks of the payment provider (WF-24), a section of the billing page for an administrator and the owner: what fits is booked
   by one press, what does not is worked off with a note, and the reconciliation names every difference. The billing page reads the
   data and owns the actions; this file draws. A note that was typed stays when the page is read again. Text goes in by textContent. */
function createBillingCallbacks({money, moment, act}) {
  const node=(parent,tag,text,className)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(className)n.className=className;parent.append(n);return n;};
  const kinds={payment:'Thanh toán',refund:'Hoàn tiền'};
  const reasons={
    ready:'Đã khớp, chờ ghi vào sổ',
    amount:'Số tiền khác số trong sổ (thanh toán phải đúng số còn phải trả của hóa đơn)',
    currency:'Sai loại tiền: sổ tính bằng VND',
    customer:'Mã khách hàng không phải của agency này',
    invoice_unknown:'Không tìm thấy hóa đơn được nêu, hoặc khoản hoàn nêu sai hóa đơn',
    invoice_paid:'Hóa đơn đã được trả, hoặc báo về khác đang chờ ghi cho hóa đơn này: có thể cổng đã thu hai lần',
    invoice_not_open:'Hóa đơn còn là nháp hoặc đã vô hiệu',
    duplicate:'Cổng báo lại một khoản đã có, cùng nội dung: không ghi lần thứ hai',
    conflict:'Cùng mã giao dịch hoặc cùng mã hoàn, nhưng nội dung khác với báo về kia: hỏi lại cổng thanh toán',
    refund_early:'Báo hoàn tiền đến trước khi khoản thanh toán được ghi sổ',
    refund_not_approved:'Chưa có yêu cầu hoàn tiền nào được duyệt đúng số tiền này',
    refund_too_large:'Số hoàn lớn hơn phần còn lại của khoản thanh toán',
    refund_unconfirmed:'Sổ đã ghi hoàn tiền nhưng cổng chưa báo về',
    invoice_status:'Trạng thái hóa đơn không khớp số tiền đã trả',
    subscription_status:'Trạng thái thuê bao không khớp các hóa đơn còn mở'};
  let notes={};
  const signed=n=>(n<0?'−':'')+money(Math.abs(n));
  const amount=(n,currency)=>currency==='VND' ? signed(n) : Number(n).toLocaleString('vi-VN')+' '+currency+' (đơn vị nhỏ nhất)';
  const why=reason=>reasons[reason] || reason;
  const facts=x=>kinds[x.kind]+' '+amount(x.amount_minor,x.currency)+' · '+(x.invoice_number ? 'hóa đơn số '+x.invoice_number : 'hóa đơn '+x.invoice_ref)
    +' · mã giao dịch '+x.payment_ref+(x.refund_ref ? ' · mã hoàn '+x.refund_ref : '')+' · cổng '+x.provider+' · nhận lúc '+moment(x.received_at);

  function reconciliation(panel,book) {
    const box=node(panel,'section',null,'billing-callback-book');
    node(box,'h4','Đối soát');
    node(box,'p',book.balanced ? 'Khớp: không còn chênh lệch nào chưa giải thích.'
      : 'Chưa khớp. Chênh lệch giữa cổng và sổ: '+signed(book.difference_minor)+'.','billing-callback-result').dataset.balanced=String(book.balanced);
    node(box,'p','Hóa đơn đã phát hành '+money(book.invoiced_minor)+' · tín dụng đã dùng '+money(book.credits_minor)+' · đã thanh toán '+money(book.payments_minor)
      +' · đã hoàn '+money(book.refunds_minor)+' · còn phải trả '+money(book.owed_minor));
    if(!book.lines.length)return;
    const list=node(box,'ul');
    for(const x of book.lines)node(list,'li',why(x.reason)+(x.amount_minor ? ': '+amount(x.amount_minor,x.currency) : '')+(x.invoice_number ? ' · hóa đơn số '+x.invoice_number : '')+(x.explained ? ' (đã có người giải thích)' : ''));
  }

  function problem(parent,x) {
    const li=node(parent,'li',null,'billing-callback');li.dataset.id=x.event_id;
    node(li,'strong',why(x.reason));
    node(li,'p',facts(x)+(x.kind==='payment' && x.reason==='amount' && x.due_minor!=null ? ' · hóa đơn còn phải trả '+money(x.due_minor) : ''));
    const form=node(li,'form'), label=node(form,'label','Đã xử lý thế nào'), note=node(label,'input');
    note.type='text';note.required=true;note.minLength=3;note.maxLength=500;note.autocomplete='off';note.value=notes[x.event_id] || '';
    note.addEventListener('input',()=>{notes[x.event_id]=note.value;});
    const button=node(form,'button','Đóng với ghi chú');button.type='submit';
    form.onsubmit=async event=>{
      event.preventDefault();
      if(!form.reportValidity())return;
      await act(button,'/'+encodeURIComponent(x.event_id)+'/close',{expected_reason:x.reason,note:note.value.trim()},()=>{delete notes[x.event_id];return 'Đã đóng báo về '+x.payment_ref+' với ghi chú';});
    };
  }

  function draw(box,data) {
    box.replaceChildren();
    box.hidden=!data;
    if(!data)return;
    const panel=node(box,'section',null,'panel billing-callback-panel');
    panel.setAttribute('aria-labelledby','billing-callbacks-title');
    node(panel,'h3','Báo về của cổng thanh toán').id='billing-callbacks-title';
    node(panel,'p','Cổng thanh toán giả định gửi báo về có chữ ký sau mỗi khoản thu hoặc hoàn. Báo về khớp hóa đơn chờ bạn ghi vào sổ; báo về không khớp không được ghi và nằm ở danh sách cần xử lý. Ghi sổ không thu thêm tiền.');
    if(data.error){node(panel,'p','Không đọc được báo về: '+data.error);return;}
    reconciliation(panel,data.reconciliation);
    const ready=data.items.filter(x=>x.state==='ready'), open=data.items.filter(x=>x.state!=='ready');
    const first=node(panel,'section',null,'billing-callback-ready');
    node(first,'h4','Đã khớp, chờ ghi sổ ('+ready.length+')');
    if(!ready.length)node(first,'p','Không có báo về nào chờ ghi.','empty');
    else {
      const batch=ready.slice(0,100), list=node(first,'ul');
      for(const x of batch)node(list,'li',facts(x));
      const button=node(first,'button','Ghi '+batch.length+' báo về vào sổ');button.type='button';
      button.addEventListener('click',()=>act(button,'/settle',{event_ids:batch.map(x=>x.event_id)},answer=>{
        const done=answer.results.filter(x=>x.state==='recorded').length;
        return 'Đã ghi '+done+' trên '+answer.results.length+' báo về vào sổ';
      }));
    }
    const second=node(panel,'section',null,'billing-callback-open');
    node(second,'h4','Cần người xử lý ('+open.length+')');
    if(!open.length)node(second,'p','Không có báo về nào cần xử lý.','empty');
    else {const list=node(second,'ul');for(const x of open)problem(list,x);}
    if(!data.done.length)return;
    const past=node(panel,'details',null,'billing-callback-done');
    node(past,'summary','Đã xong ('+data.done_count+')');
    const list=node(past,'ul');
    for(const x of data.done)node(list,'li',(x.state==='closed' ? 'Đã đóng' : 'Đã ghi sổ')+' · '+facts(x)+(x.state==='closed' ? ' · '+why(x.reason)+' · ghi chú: '+x.note : ''));
  }
  return {draw,forget:()=>{notes={};}};
}
