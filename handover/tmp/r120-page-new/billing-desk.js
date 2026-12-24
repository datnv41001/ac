/* Billing (module SAA-05, sandbox without a payment provider): one subscription per tenant, divided into numbered periods. Staff read
   the plan catalogue with the assumed price of each plan, the period in force and what the tenant may still do in it; the owner and
   an administrator subscribe, change the plan (it takes effect from the next period) and cancel (the entitlement lasts until the
   period ends); every staff member from the role editor grants work, and sending the same draft again does not count twice. Part one
   of AD-59 adds the invoice section: the tax rates of the tenant and one invoice per period, which the owner and an administrator
   issue and void, a viewer reads and an editor is not shown. Each action is offered only to the role the API accepts it from, and a
   client contact has nothing on this page. Part two of AD-59 adds the trial on the subscribe form and on the card, the proration
   preview of a plan change (a pure calculation of the server, offered to a decider while the subscription runs) and the credit
   ledger of the tenant, which a viewer reads, an administrator and the owner write and an editor is not shown; an invoice paid with
   credit offers no void. When the server refuses because the page is out of date, the page is read again before
   anything else is offered. Every text is written with textContent. */
function createBillingDesk(api) {
  const by = id => document.getElementById(id);
  const section = by('billing-desk'), catalogue = by('billing-plans'), card = by('billing-subscription'), notice = by('billing-notice'),
        block = by('billing-invoices'), previewBox = by('billing-preview'), creditBox = by('billing-credits');
  const periodStates = {open:'đang mở',past:'đã qua',closed:'đã đóng'}, invoiceStates = {draft:'nháp',open:'đã phát hành',void:'đã vô hiệu'};
  const creditKinds = {grant:'Cấp',use:'Dùng',expire:'Hết hạn'};
  const deciders = ['admin','owner'], granters = ['editor','admin','owner'], readers = ['viewer','admin','owner'];
  let tenant='', role='', user='', plans=[], row=null, papers=null, ledger=null, epoch=0, focus=null, draft=null, rateDraft=null, creditDraft=null;
  const node=(parent,tag,text,className)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(className)n.className=className;parent.append(n);return n;};
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/billing';
  const when=value=>new Date(value).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'});
  const who=value=>value ? value.slice(0,8) : 'Chưa có';
  /* Money is an integer count of minor units. It is written with two decimals and without a currency: the real one is not chosen,
     and every amount of the sandbox is assumed. */
  const money=minor=>{const digits=String(minor).padStart(3,'0');return digits.slice(0,-2).replace(/\B(?=(\d{3})+(?!\d))/g,'.')+','+digits.slice(-2);};
  /* A moment of the invoice section is written with the day first. */
  const moment=value=>{const d=new Date(value),pad=n=>String(n).padStart(2,'0');return pad(d.getDate())+'/'+pad(d.getMonth()+1)+'/'+d.getFullYear()+' '+pad(d.getHours())+':'+pad(d.getMinutes());};
  const refused=e=>'Không thực hiện được: '+e.message;
  const decides=()=>deciders.includes(role);
  const reads=()=>readers.includes(role);
  const planOf=code=>plans.find(p=>p.code===code);
  const name=code=>{const found=planOf(code);return found ? found.name : 'mã '+(code || '').slice(0,8);};
  const state=x=>x.status==='canceled' ? 'Đã hủy; còn dùng đến '+when(x.entitlement.ends_at)+', sau đó kết thúc'
    : x.status==='ended' ? 'Đã kết thúc lúc '+when(x.ended_at) : 'Đang dùng';

  function input(parent,label,kind,extra) {
    const wrapper=node(parent,'label',label), el=node(wrapper,kind==='textarea'?'textarea':'input');
    if(kind!=='textarea')el.type=kind;
    el.required=true;
    for(const [name,value] of Object.entries(extra || {}))el.setAttribute(name,value);
    return el;
  }
  function choose(parent,label,options) {
    const wrapper=node(parent,'label',label), el=node(wrapper,'select');
    for(const [value,name] of options)el.add(new Option(name,value));
    el.required=true;
    return el;
  }

  async function load() {
    const generation=epoch;
    /* No subscription yet reads as an empty page; any other refusal is shown. */
    const [found, held] = await Promise.all([api(root()+'/plans'), api(root()+'/subscription').catch(e=>{if(e.status===404)return null;throw e;})]);
    if(generation!==epoch)return;
    plans=found;
    /* The invoices and the tax rates are read for the roles that have the invoice section, once the tenant has a subscription. A
       refusal of that read is told inside the section; the rest of the page is drawn all the same. */
    papers=null;
    ledger=null;
    if(held && reads()){
      papers={invoices:[],rates:[],error:''};
      try {
        const [bills, levies]=await Promise.all([api(root()+'/invoices'), api(root()+'/tax-rates')]);
        if(generation!==epoch)return;
        papers={invoices:bills,rates:levies,error:''};
      } catch(e) {
        if(generation!==epoch)return;
        papers.error=e.message;
      }
      /* The ledger is read the same way: its own refusal is told inside its section, and the rest of the page is drawn all the
         same. */
      ledger={entries:[],balance_minor:0,expired_minor:0,invoices:[],error:''};
      try {
        const book=await api(root()+'/credits');
        if(generation!==epoch)return;
        ledger={entries:book.entries,balance_minor:book.balance_minor,expired_minor:book.expired_minor,invoices:book.invoices,error:''};
      } catch(e) {
        if(generation!==epoch)return;
        ledger.error=e.message;
      }
    }
    show(held);
  }

  /* One action from the page. Its answer is drawn as the server sent it, unless `again` is given: it then names how the page is read
     again (a subscription that has just started brings the invoice section with it). A refusal that means the page is out of date
     (409: the subscription moved on; 403: the period is over or used up, and the periods were brought up to the clock) reads the
     page again first; any other refusal keeps what was typed. `after` names where the focus returns, and returns what to tell when
     the action was done. */
  async function act(button, action, after, again) {
    const generation=epoch;
    button.disabled=true;
    try {
      const answer=await action();
      if(generation!==epoch)return;
      notice.textContent=after(answer);
      if(again){await again();return;}
      show(answer);
      return;
    } catch(e){
      if(generation!==epoch)return;
      notice.textContent=refused(e);
      if(e.status!==409 && e.status!==403){button.disabled=false;return;}
    }
    after(null);
    await load();
  }

  /* After an action the card is drawn again; the focus returns to the same action, or to the heading of the card, of the invoice
     or of the rates when the action is gone. */
  function show(view) {
    row=view;
    catalogue.replaceChildren();
    card.replaceChildren();
    node(catalogue,'h3','Gói trong sandbox');
    const listing=node(catalogue,'ul');
    for(const plan of plans){
      /* The price of a sandbox plan is assumed, and the label travels with every amount so that it is never read as a real price. */
      const price=plan.price_kind==='assumed' ? ' · giá giả định của sandbox: '+money(plan.price_minor) : '';
      node(listing,'li',plan.name+' (mã '+plan.code+'): '+plan.period_days+' ngày một kỳ, '+plan.grants_per_period+' lượt việc mỗi kỳ'+price);
    }
    if(row)subscription(row);else empty();
    invoices();
    previewOf(view);
    creditsOf();
    if(!focus)return;
    const home=focus.number ? block.querySelector('article[data-number="'+focus.number+'"]') : focus.rates ? block.querySelector('.billing-rates')
      : focus.credits ? creditBox.querySelector('.billing-credit-panel') : focus.id ? card.querySelector('[data-id="'+focus.id+'"]') : card;
    const held=home && focus.label ? [...home.querySelectorAll('button')].find(b=>b.textContent===focus.label) : null;
    const again=held || (home && home.querySelector('h3,h4')) || by('billing-title');
    if(!held)again.tabIndex=-1;
    again.focus();
    focus=null;
  }

  /* No subscription: the tenant has no period and no work can be granted. Only the roles the API accepts a subscription from are
     offered the form. */
  function empty() {
    node(card,'p','Chưa có thuê bao: tenant chưa có kỳ nào và chưa cấp được việc nào.','empty');
    if(!decides() || !plans.length)return;
    const local=node(card,'form',null,'billing-new');
    const plan=choose(local,'Gói',plans.map(p=>[p.code,p.name]));
    /* The trial is optional: up to thirty days on the plan, with no invoice for the period that runs on it. The label carries no
       word of the plan, so the lookups of the form keep matching one field. */
    const trial=input(local,'Số ngày dùng thử (0 đến 30)','number',{min:'0',max:'30',step:'1',value:'0'});
    const button=node(local,'button','Đăng ký');button.type='submit';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      await act(button,()=>api(root()+'/subscription','POST',{plan_code:plan.value,trial_days:Number(trial.value)}),answer=>{
        focus={id:answer ? answer.id : '',label:'Đăng ký'};
        return answer ? 'Đã đăng ký gói '+name(answer.plan) : '';
      },load);
    };
  }

  function subscription(x) {
    const article=node(card,'article',null,'panel billing-card');article.dataset.id=x.id;
    const held=x.entitlement;
    node(article,'h3','Thuê bao: '+name(x.plan));
    node(article,'p','Trạng thái: '+state(x));
    /* A subscription may have started with a trial: while the period in force is that trial, nothing is invoiced for it. */
    if(x.trial_end)node(article,'p','Dùng thử: đến '+moment(x.trial_end)+(held.state!=='none' && held.period===1 && new Date(held.ends_at).getTime()===new Date(x.trial_end).getTime()?' · kỳ dùng thử: không có hóa đơn':''));
    node(article,'p',held.state==='none' ? 'Không có kỳ nào đang dùng.' : 'Kỳ hiện tại: '+held.period+' · '+name(held.plan)+' · '+when(held.starts_at)+' đến '+when(held.ends_at));
    if(held.state!=='none')node(article,'p','Mức dùng kỳ này: '+held.grants_used+' / '+held.grants_limit+' lượt việc'+(held.state==='limited'?' (đã hết lượt của kỳ này)':''));
    if(x.pending_plan)node(article,'p','Gói chờ, có hiệu lực từ kỳ kế: '+name(x.pending_plan));
    node(article,'p','Tổng số lượt đã cấp: '+x.granted+' · Lập lúc '+when(x.created_at)+' bởi '+who(x.author_id));
    const history=node(article,'details');
    node(history,'summary','Lịch sử các kỳ ('+x.periods.length+')');
    const entries=node(history,'ol');
    for(const p of x.periods)node(entries,'li','Kỳ '+p.period+' · '+name(p.plan)+' · '+when(p.starts_at)+' đến '+when(p.ends_at)+' · '+p.grants+' / '+(planOf(p.plan) ? planOf(p.plan).grants_per_period : '?')+' lượt · '+periodStates[p.state]);
    const actions=node(article,'div',null,'billing-actions');
    /* Nothing can be granted once the subscription is over, so the form is not offered then. */
    if(granters.includes(role) && held.state!=='none')grant(actions,x);
    if(decides() && x.status==='active'){
      change(actions,x);
      cancel(actions,x,held);
    }
  }

  /* A draft keeps its key until it is granted, so a request sent again is not counted twice; a draft that changed gets a new key. */
  function grant(parent,x) {
    const local=node(parent,'form',null,'billing-grant');
    const work=input(local,'Việc được cấp','text',{maxlength:'160',placeholder:'Một đơn vị việc của kỳ hiện tại',autocomplete:'off'});
    const button=node(local,'button','Cấp việc');button.type='submit';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      const text=work.value.trim(), key=draft && draft.work===text ? draft.key : crypto.randomUUID();
      draft={key,work:text};
      await act(button,async()=>{
        const answer=await api(root()+'/grants','POST',{request_key:key,work:text});
        if(draft && draft.key===key)draft=null;
        return answer;
      },answer=>{
        focus={id:x.id,label:'Cấp việc'};
        return answer ? 'Đã cấp việc: '+answer.grant.work+' (kỳ '+answer.grant.period+')' : '';
      });
    };
  }

  /* The plan the subscription moves to from the next period; the plan in force and a plan already waiting are not offered. The
     version sent is the one this page read. */
  function change(parent,x) {
    const local=node(parent,'form',null,'billing-change');
    const others=plans.filter(p=>p.code!==x.plan && p.code!==x.pending_plan);
    if(!others.length)return;
    const plan=choose(local,'Gói mới (từ kỳ kế)',others.map(p=>[p.code,p.name]));
    const button=node(local,'button','Đổi gói');button.type='submit';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      await act(button,()=>api(root()+'/subscription/change','POST',{plan_code:plan.value,version:x.version}),answer=>{
        focus={id:x.id,label:'Đổi gói'};
        return answer ? 'Đã ghi gói chờ: '+name(answer.pending_plan)+', có hiệu lực từ kỳ kế' : '';
      });
    };
  }

  /* The box states when the subscription ends, next to the button that ends it. */
  function cancel(parent,x,held) {
    const local=node(parent,'form',null,'billing-cancel');
    const wrapper=node(local,'label',null), box=node(wrapper,'input');box.type='checkbox';box.required=true;
    node(wrapper,'span','Tôi hiểu: thuê bao hết hiệu lực khi kỳ hiện tại kết thúc ('+when(held.ends_at)+'); không xóa gì');
    const button=node(local,'button','Hủy thuê bao');button.type='submit';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      await act(button,()=>api(root()+'/subscription/cancel','POST',{version:x.version}),()=>{focus={id:x.id,label:'Hủy thuê bao'};return '';});
    };
  }

  /* The invoice section: the tax rates of the tenant and one invoice per period. An administrator and the owner decide here and a
     viewer reads; an editor grants work but has no invoice page (the sheet of AD-59), and without a subscription there is nothing
     to invoice. The section learns a new period when the page is next read. */
  function invoices() {
    block.replaceChildren();
    if(!reads()){block.hidden=true;return;}
    block.hidden=false;
    if(!row){node(block,'p','Chưa có hóa đơn và tỷ lệ thuế: tenant chưa có thuê bao.','empty');return;}
    const panel=node(block,'section',null,'panel billing-papers');panel.setAttribute('aria-labelledby','billing-invoices-title');
    node(panel,'h3','Hóa đơn').id='billing-invoices-title';
    node(panel,'p','Mỗi kỳ thuê bao có một hóa đơn với một dòng ở giá giả định của gói. Thuế được ghi vào hóa đơn lúc phát hành, theo tỷ lệ thuế của tenant đang hiệu lực lúc đó; đổi tỷ lệ về sau không sửa hóa đơn đã phát hành. Tiền tính bằng đơn vị tiền tệ nhỏ (hai chữ số thập phân); đơn vị tiền tệ thật chưa chọn.');
    if(papers.error)node(panel,'p','Không đọc được hóa đơn và tỷ lệ thuế: '+papers.error);
    rates(panel);
    const listing=node(panel,'section',null,'billing-bills');
    node(listing,'h4','Hóa đơn theo kỳ ('+(papers ? papers.invoices.length : 0)+')');
    if(!papers || !papers.invoices.length)node(listing,'p','Chưa có hóa đơn nào.','empty');
    for(const x of papers ? papers.invoices : [])invoice(listing,x);
  }

  /* An action of the invoice section. On success the page is read again and drawn, and the focus returns as `home` says: to the
     control of that name in the invoice of that number or in the rates, or to the heading there when the control is gone. A refusal
     keeps what was typed, except one that means an invoice moved on since it was read (409): the page is read again first. */
  async function decide(button, action, told, home) {
    const generation=epoch;
    button.disabled=true;
    try {
      const answer=await action();
      if(generation!==epoch)return;
      notice.textContent=told(answer);
    } catch(e){
      if(generation!==epoch)return;
      notice.textContent=refused(e);
      if(e.status!==409){button.disabled=false;return;}
    }
    focus=home;
    await load().catch(e=>{if(generation===epoch)notice.textContent=refused(e);});
  }

  function rates(parent) {
    const box=node(parent,'section',null,'billing-rates');
    node(box,'h4','Tỷ lệ thuế của tenant ('+(papers ? papers.rates.length : 0)+')');
    if(papers && papers.rates.length){
      const list=node(box,'ul');
      for(const r of papers.rates)node(list,'li',r.name+' · '+r.rate_per_mille+' phần nghìn · hiệu lực từ '+moment(r.effective_from));
    }else node(box,'p','Chưa có tỷ lệ thuế nào: hóa đơn phát hành lúc này ghi «Chưa có tỷ lệ thuế», thuế 0.');
    if(!decides())return;
    const local=node(box,'form',null,'billing-rate');
    const title=input(local,'Tên tỷ lệ thuế','text',{maxlength:'80',placeholder:'Ví dụ: VAT của sandbox',autocomplete:'off'});
    const perMille=input(local,'Tỷ lệ phần nghìn (0 đến 1000)','number',{min:'0',max:'1000',step:'1'});
    const from=input(local,'Hiệu lực từ (giờ máy của bạn)','datetime-local');
    const button=node(local,'button','Thêm tỷ lệ thuế');button.type='submit';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      /* The moment is sent as an instant: the zone of the browser is applied to what was typed, and the server stores UTC. */
      const content={name:title.value.trim(),rate_per_mille:Number(perMille.value),effective_from:new Date(from.value).toISOString()};
      const seen=JSON.stringify(content);
      /* The key stays while the content is the same, so a request sent again is not a second rate; other content gets a new key. */
      const key=rateDraft && rateDraft.content===seen ? rateDraft.key : crypto.randomUUID();
      rateDraft={key,content:seen};
      await decide(button,async()=>{
        const answer=await api(root()+'/tax-rates','POST',Object.assign({request_key:key},content));
        if(rateDraft && rateDraft.key===key)rateDraft=null;
        return answer;
      },answer=>'Đã thêm tỷ lệ thuế: '+answer.name+' ('+answer.rate_per_mille+' phần nghìn), hiệu lực từ '+moment(answer.effective_from),{rates:true,label:'Thêm tỷ lệ thuế'});
    };
  }

  /* One invoice as the server sent it. A draft holds its line and its provisional sum alone; the tax in force, the totals and the
     issuing are written on it when it is issued, the reason when it is voided. The version sent is the one this page read. */
  function invoice(parent,x) {
    const article=node(parent,'article',null,'billing-invoice');article.dataset.number=x.number;
    node(article,'h4','Hóa đơn số '+x.number+' · '+invoiceStates[x.status]);
    for(const line of x.lines)node(article,'p','Dòng: '+line.label+' · '+line.quantity+' × '+money(line.unit_amount_minor)+' = '+money(line.amount_minor)+' (giá giả định của sandbox)');
    node(article,'p','Tạm tính: '+money(x.subtotal_minor));
    if(x.status==='draft'){
      node(article,'p','Thuế: chưa ghi; ghi theo tỷ lệ hiệu lực lúc phát hành');
    }else{
      node(article,'p','Thuế: '+x.tax_name+' · '+x.tax_rate_per_mille+' phần nghìn · '+money(x.tax_minor));
      node(article,'p','Tổng cộng: '+money(x.total_minor));
      node(article,'p','Phát hành lúc '+moment(x.issued_at)+' bởi '+who(x.issued_by));
    }
    if(x.status==='void')node(article,'p','Vô hiệu lúc '+moment(x.voided_at)+' · lý do: '+x.void_reason);
    if(!decides())return;
    if(x.status==='draft'){
      const local=node(article,'form',null,'billing-issue');
      const button=node(local,'button','Phát hành');button.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        await decide(button,()=>api(root()+'/invoices/'+encodeURIComponent(x.id)+'/issue','POST',{expected_version:x.version}),
          answer=>'Đã phát hành hóa đơn số '+answer.number+': tổng cộng '+money(answer.total_minor)+' (thuế '+answer.tax_name+', '+answer.tax_rate_per_mille+' phần nghìn)',
          {number:x.number,label:'Phát hành'});
      };
    }
    if(x.status==='open'){
      /* A use of the ledger holds on the invoice: what credit has paid cannot be taken back by a void, so the form is not
         offered and the invoice says why. */
      const paid=ledger ? (ledger.invoices.find(held=>held.invoice_id===x.id) || {credited_minor:0}).credited_minor : 0;
      if(paid>0)node(article,'p','Hóa đơn này đã dùng tín dụng nên không vô hiệu được.');
      else{
        const local=node(article,'form',null,'billing-void');
        const reason=input(local,'Lý do vô hiệu hóa đơn số '+x.number,'text',{maxlength:'200',autocomplete:'off'});
        const button=node(local,'button','Vô hiệu');button.type='submit';
        local.onsubmit=async event=>{
          event.preventDefault();
          if(!local.reportValidity())return;
          await decide(button,()=>api(root()+'/invoices/'+encodeURIComponent(x.id)+'/void','POST',{expected_version:x.version,reason:reason.value.trim()}),
            answer=>'Đã vô hiệu hóa đơn số '+answer.number,{number:x.number,label:'Vô hiệu'});
        };
      }
    }
  }

  /* The proration preview (part two of AD-59): what a plan change would cost, computed by the server on the period in force.
     Nothing is locked, written or audited, so the page is not read again after a preview; only a 409 (the subscription moved on
     or is cancelled) reads it again. The section is offered to a decider while the subscription runs. */
  function previewOf(x) {
    previewBox.replaceChildren();
    if(!decides() || !row || x.status!=='active'){previewBox.hidden=true;return;}
    previewBox.hidden=false;
    const panel=node(previewBox,'section',null,'panel billing-preview-panel');
    panel.setAttribute('aria-labelledby','billing-preview-title');
    node(panel,'h3','Xem trước khi đổi gói').id='billing-preview-title';
    node(panel,'p','Phép tính của một lần đổi gói: phần thời gian còn lại của kỳ hiện tại mang một phần mức chênh của giá, và mỗi kỳ kế chạy trên cả mức chênh đó. Không gì được ghi; theo quy tắc hiện hành gói mới chỉ có hiệu lực từ kỳ kế.');
    const others=plans.filter(p=>p.code!==x.plan && p.code!==x.pending_plan);
    if(!others.length)return;
    const local=node(panel,'form',null,'billing-preview');
    const plan=choose(local,'Gói cần tính',others.map(p=>[p.code,p.name]));
    const button=node(local,'button','Tính xem trước');button.type='submit';
    const drawn=node(panel,'div',null,'billing-preview-answer');
    /* A negative amount comes back to the tenant and a positive one costs more: the words travel with the money. */
    const tail=value=>value<0?' (tiền trả lại)':value>0?' (trả thêm)':'';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      const generation=epoch;
      button.disabled=true;
      try {
        const answer=await api(root()+'/subscription/change/preview','POST',{plan_code:plan.value,version:x.version});
        if(generation!==epoch)return;
        const rest=answer.lines.find(line=>line.kind==='remaining'), next=answer.lines.find(line=>line.kind==='next_period');
        drawn.replaceChildren();
        node(drawn,'p','Phần thời gian còn lại của kỳ hiện tại: '+money(rest.amount_minor)+(rest.amount_minor===0 && answer.in_trial?' · kỳ dùng thử không tính tiền':tail(rest.amount_minor)));
        node(drawn,'p','Mỗi kỳ kế: '+money(next.amount_minor)+tail(next.amount_minor));
        node(drawn,'p','Tổng của kỳ tới: '+money(answer.total_minor)+tail(answer.total_minor));
        node(drawn,'p','Có hiệu lực từ: '+moment(answer.effective_from));
        node(drawn,'p',answer.note);
        notice.textContent='Đã tính xem trước: không ghi gì';
      } catch(e){
        if(generation!==epoch)return;
        notice.textContent=refused(e);
        if(e.status!==409){button.disabled=false;return;}
        await load().catch(err=>{if(generation===epoch)notice.textContent=refused(err);});
        const again=previewBox.querySelector('button');
        if(again)again.focus();
        return;
      }
      button.disabled=false;
      button.focus();
    };
  }

  /* The credit ledger (part two of AD-59): the balance and what has been written off, the open invoices with what credit has
     paid on each, and the rows themselves, newest first. The roles that read the invoice section read it; an editor is not shown
     it; an administrator and the owner write one row from the form. */
  function creditsOf() {
    creditBox.replaceChildren();
    if(!reads() || !row){creditBox.hidden=true;return;}
    creditBox.hidden=false;
    const panel=node(creditBox,'section',null,'panel billing-credit-panel');
    panel.setAttribute('aria-labelledby','billing-credits-title');
    node(panel,'h3','Tín dụng').id='billing-credits-title';
    node(panel,'p','Sổ tín dụng của tenant: một lần cấp mang một số tiền và có thể hết hạn sau, một lần dùng trả một hóa đơn đã phát hành, một lần hết hạn xóa bớt một lần cấp. Tiền tính bằng đơn vị tiền tệ nhỏ (hai chữ số thập phân); tên tiền tệ chưa chọn.');
    if(!ledger || ledger.error){node(panel,'p','Không đọc được sổ tín dụng: '+(ledger ? ledger.error : ''),'empty');return;}
    node(panel,'p','Số dư tín dụng: '+money(ledger.balance_minor)+' · Đã hết hạn: '+money(ledger.expired_minor));
    const open=node(panel,'section',null,'billing-open-bills');
    node(open,'h4','Hóa đơn mở ('+ledger.invoices.length+')');
    if(!ledger.invoices.length)node(open,'p','Chưa có hóa đơn mở nào.','empty');
    else{
      const list=node(open,'ul');
      for(const held of ledger.invoices)node(list,'li','Hóa đơn số '+held.number+' · tổng cộng '+money(held.total_minor)+' · đã dùng tín dụng '+money(held.credited_minor)+' · còn phải trả '+money(held.due_minor));
    }
    const book=node(panel,'section',null,'billing-ledger');
    node(book,'h4','Sổ tín dụng ('+ledger.entries.length+')');
    if(!ledger.entries.length)node(book,'p','Chưa có dòng tín dụng nào.','empty');
    else{
      const list=node(book,'ul');
      for(const entry of ledger.entries)node(list,'li',ledgerLine(entry));
    }
    if(decides())creditForm(panel);
  }

  /* One row of the ledger as the server sent it: what it did and how much — a use names the invoice it paid (the id when that
     invoice is not open any more), an expire names the grant it came from. */
  function ledgerLine(entry) {
    const tail=(entry.note?' · '+entry.note:'')+' · lúc '+moment(entry.created_at)+' bởi '+who(entry.created_by);
    if(entry.kind==='grant')return 'Cấp · '+money(entry.amount_minor)+(entry.expires_at?' · hết hạn '+moment(entry.expires_at):'')+tail;
    if(entry.kind==='use'){
      const held=ledger && ledger.invoices.find(x=>x.invoice_id===entry.invoice_id);
      return 'Dùng · '+money(entry.amount_minor)+' · cho hóa đơn số '+(held ? held.number : entry.invoice_id)+tail;
    }
    return 'Hết hạn · '+money(entry.amount_minor)+' · của lần cấp '+(entry.credit_id || '').slice(0,8)+tail;
  }

  /* The form of a decider: the kind picks its own fields — a grant may carry an expiry and carries a note, a use names one open
     invoice that still owes something, an expire names one grant that still carries something. The fields of the other kinds
     leave the form and the tab order and stop being required; the expiry of a grant stays optional. */
  function creditForm(parent) {
    node(parent,'h4','Ghi một dòng tín dụng');
    const local=node(parent,'form',null,'billing-credit');
    const kind=choose(local,'Loại',[['grant','Cấp'],['use','Dùng'],['expire','Hết hạn']]);
    const amount=input(local,'Số tiền (đơn vị tiền nhỏ)','number',{min:'1',step:'1'});
    const expires=input(local,'Hết hạn sau (giờ máy của bạn)','datetime-local');
    const invoice=choose(local,'Hóa đơn',ledger.invoices.filter(x=>x.due_minor>0).map(x=>[x.invoice_id,'Hóa đơn số '+x.number+' (còn phải trả '+money(x.due_minor)+')']));
    const left=entry=>entry.amount_minor-ledger.entries.filter(x=>x.kind==='expire' && x.credit_id===entry.id).reduce((sum,x)=>sum+x.amount_minor,0);
    const source=choose(local,'Lần cấp',ledger.entries.filter(x=>x.kind==='grant' && left(x)>0).map(x=>[x.id,'Lần cấp '+x.id.slice(0,8)+' (còn '+money(left(x))+')']));
    const note=input(local,'Ghi chú','text',{maxlength:'160',placeholder:'Ví dụ: quà tặng của sandbox',autocomplete:'off'});
    const shape=()=>{
      const held=kind.value;
      for(const [el,mine] of [[expires,held==='grant'],[invoice,held==='use'],[source,held==='expire']]){
        el.closest('label').hidden=!mine;
        el.tabIndex=mine?0:-1;
        el.required=mine && el!==expires;
      }
    };
    kind.addEventListener('change',shape);
    shape();
    const button=node(local,'button','Ghi tín dụng');button.type='submit';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      const content={kind:kind.value,amount_minor:Number(amount.value),note:note.value.trim()};
      /* The moment is sent as an instant: the zone of the browser is applied to what was typed, and the server stores UTC. */
      if(kind.value==='grant' && expires.value)content.expires_at=new Date(expires.value).toISOString();
      if(kind.value==='use')content.invoice_id=invoice.value;
      if(kind.value==='expire')content.credit_id=source.value;
      /* The key stays while the content is the same, so a request sent again is not a second row; other content gets a new key. */
      const seen=JSON.stringify(content);
      const key=creditDraft && creditDraft.content===seen ? creditDraft.key : crypto.randomUUID();
      creditDraft={key,content:seen};
      await decide(button,async()=>{
        const answer=await api(root()+'/credits','POST',Object.assign({request_key:key},content));
        if(creditDraft && creditDraft.key===key)creditDraft=null;
        return answer;
      },answer=>'Đã ghi tín dụng: '+creditKinds[answer.kind]+' '+money(answer.amount_minor),{credits:true,label:'Ghi tín dụng'});
    };
  }

  function scope(t,r,u) {
    if(t!==tenant || r!==role || u!==user){epoch++;row=null;focus=null;draft=null;rateDraft=null;creditDraft=null;plans=[];papers=null;ledger=null;notice.textContent='';card.replaceChildren();catalogue.replaceChildren();block.replaceChildren();block.hidden=true;previewBox.replaceChildren();previewBox.hidden=true;creditBox.replaceChildren();creditBox.hidden=true;}
    tenant=t;role=r;user=u;
    /* The subscription of the agency is staff business: a client contact has nothing on this page. */
    section.hidden=!t || r==='client_viewer';
    if(!t || r==='client_viewer')return;
    load().catch(e=>{notice.textContent=refused(e);});
  }
  return {scope};
}
