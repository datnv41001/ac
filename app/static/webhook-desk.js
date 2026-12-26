/* Webhooks (AD-56): the endpoints a provider delivers signed events to, and the events received. The owner of the tenant creates
   an endpoint and reads its signing secret once: the secret stays on the page only until its panel is closed, and is in no list,
   no notice and nothing after a reload. Only the owner revokes; every staff member of the tenant reads both lists; a client
   contact has no link to this page and the server answers 404. After an action both lists are read again. Every text is written
   with textContent, so nothing a provider sent is read as markup. */
function createWebhookDesk(api) {
  const by = id => document.getElementById(id);
  const section = by('webhook-desk'), fresh = by('webhook-new'), form = by('webhook-form'), list = by('webhook-list'), events = by('webhook-events'), notice = by('webhook-notice');
  const panel = by('webhook-secret');
  const kinds = {spend:'Chi tiêu quảng cáo',post:'Đăng bài',mail:'Thư',invoice:'Hóa đơn'};
  const headers = 'X-AMC-Webhook-Endpoint, X-AMC-Webhook-Timestamp, X-AMC-Webhook-Signature';
  let tenant='', role='', user='', endpoints=[], received=[], epoch=0, focus=null, builtFor='';
  const node=(parent,tag,text,className)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(className)n.className=className;parent.append(n);return n;};
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/webhooks';
  const when=value=>new Date(value).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'});
  const who=value=>value ? value.slice(0,8) : 'Chưa có';
  const refused=e=>'Không thực hiện được: '+e.message;
  const owns=()=>role==='owner';
  const count=value=>Number(value).toLocaleString('vi-VN');
  /* What one delivery changed, in the words of the page; the fields come from the server typed and are written as text. */
  const effectText=e => ({spend:'Chi tiêu '+count(e.amount)+' '+(e.currency || '')+' của chiến dịch '+e.subject,
    post:'Bài đăng '+e.subject+' trên '+(e.detail.channel || ''),
    mail:'Thư '+e.subject+' gửi '+count(e.detail.recipient_count)+' người',
    invoice:({payment:'Thanh toán cho hóa đơn ',refund:'Hoàn tiền cho hóa đơn '}[e.detail.event] || 'Hóa đơn ')+e.subject+' trị giá '+count(e.amount)+' '+(e.currency || '')})[e.kind] || 'Hiệu ứng '+(kinds[e.kind] || e.kind);

  function input(parent,label,kind,extra) {
    const wrapper=node(parent,'label',label), el=node(wrapper,kind==='textarea'?'textarea':'input');
    if(kind!=='textarea')el.type=kind;
    el.required=true;
    for(const [name,value] of Object.entries(extra || {}))el.setAttribute(name,value);
    return el;
  }

  function buildForm() {
    /* One form per membership of the signed-in user; the server alone judges the name of the provider. */
    const key=[tenant,user,role].join(':');
    if(builtFor===key)return;
    builtFor=key;
    form.replaceChildren();
    const provider=input(form,'Nhà cung cấp','text',{maxlength:'40',autocomplete:'off',spellcheck:'false'});
    node(form,'p','Tên viết thường, không dấu: chữ cái, chữ số, gạch nối hoặc gạch dưới, từ 2 đến 40 ký tự.','webhook-hint');
    const button=node(form,'button','Lập điểm nhận');button.type='submit';
    form.onsubmit=async event=>{
      event.preventDefault();
      if(!form.reportValidity())return;
      button.disabled=true;
      const generation=epoch;
      try {
        /* The server answers the secret with the new endpoint this once; the page keeps it only in the panel it opens now. */
        const made=await api(root()+'/endpoints','POST',{provider:provider.value.trim()});
        if(generation!==epoch)return;
        form.reset();button.disabled=false;
        notice.textContent='Đã lập điểm nhận: '+made.provider;
        showSecret(made);
        await load();
      } catch(e){if(generation===epoch){notice.textContent=refused(e);button.disabled=false;}}
    };
  }

  /* The secret is shown once, here. Closing the panel clears the field and drops what was built; a change of tenant, role or
     user closes it too. Nothing else on the page ever holds the secret. */
  function showSecret(made) {
    const generation=epoch;
    panel.replaceChildren();
    const title=node(panel,'h3','Bí mật ký của điểm nhận '+made.provider);title.id='webhook-secret-title';title.tabIndex=-1;
    node(panel,'p','Bí mật chỉ hiện lần này. Sao chép ngay vào nơi giữ bí mật của nhà cung cấp; sau khi đóng sẽ không xem lại được. Nếu mất, thu hồi điểm nhận này và lập điểm nhận mới.','webhook-warning');
    const field=input(panel,'Bí mật ký','text',{readonly:'',autocomplete:'off',spellcheck:'false'});
    field.value=made.secret;
    const actions=node(panel,'div',null,'webhook-secret-actions');
    const copy=node(actions,'button','Sao chép bí mật');copy.type='button';
    const status=node(panel,'p','','webhook-copy-status');status.id='webhook-secret-status';status.setAttribute('role','status');status.setAttribute('aria-live','polite');
    const close=node(actions,'button','Đã lưu, đóng');close.type='button';
    const shut=()=>{
      if(generation!==epoch)return;
      panel.hidden=true;panel.replaceChildren();
      focus={id:made.id};
      render();
    };
    copy.addEventListener('click',async()=>{
      /* The clipboard needs a secure page and the gesture of the user; where it is refused the field is selected, so the
         keyboard copies it. */
      field.focus();field.select();
      try{await navigator.clipboard.writeText(field.value);status.textContent='Đã sao chép bí mật vào bộ nhớ tạm.';}
      catch{status.textContent='Trình duyệt không cho sao chép tự động: bí mật đã được chọn, nhấn Ctrl+C (hoặc ⌘C) để sao chép.';}
    });
    close.addEventListener('click',shut);
    const facts=node(panel,'dl',null,'webhook-facts');
    /* Each pair lies in a track of its own: two or more across on a wide screen, one under the other on a phone. */
    const fact=(term,value)=>{const pair=node(facts,'div');node(pair,'dt',term);node(pair,'dd',value);};
    fact('Mã điểm nhận',made.id);
    fact('Địa chỉ nhận sự kiện','/api/webhooks/'+made.provider);
    fact('Ba đầu đề của mỗi lần gửi',headers);
    fact('Cách ký','Chữ ký HMAC-SHA256 của bí mật, tính trên «dấu giờ.thân JSON thô», gửi kèm đầu đề X-AMC-Webhook-Signature dưới dạng sha256=; dấu giờ cách hiện tại không quá năm phút.');
    panel.hidden=false;
    title.focus();
  }

  async function load() {
    const generation=epoch;
    const [found, logged]=await Promise.all([api(root()+'/endpoints'),api(root()+'/events')]);
    if(generation!==epoch)return;
    endpoints=found;received=logged;
    render();
  }

  /* After an action both lists are drawn again; the focus returns to the endpoint the action was about, or to its heading when
     the action is gone. */
  function render() {
    list.replaceChildren();events.replaceChildren();
    if(!endpoints.length)node(list,'p','Chưa có điểm nhận nào.','empty');
    for(const x of endpoints)card(x);
    /* Newest first, as a person watching deliveries reads them; the server keeps the order in which they arrived. */
    if(!received.length)node(events,'p','Chưa có sự kiện nào.','empty');
    for(const x of [...received].reverse())eventCard(x);
    if(!focus)return;
    const target=list.querySelector('[data-id="'+focus.id+'"]');
    const heading=target && target.querySelector('h3');
    if(heading){heading.tabIndex=-1;heading.focus();}
    focus=null;
  }

  /* One action from a card. The refusal is shown and the card is offered again; the server decides, the page never assumes. */
  async function send(x,button,action,done) {
    const generation=epoch;
    button.disabled=true;
    try {
      await action();
      if(generation!==epoch)return;
      notice.textContent=done;
    } catch(e){
      if(generation!==epoch)return;
      notice.textContent=refused(e);button.disabled=false;return;
    }
    focus={id:x.id};
    await load();
  }

  function card(x) {
    const article=node(list,'article',null,'panel webhook-endpoint');article.dataset.id=x.id;
    const active=!x.revoked_at;
    node(article,'h3',x.provider);
    node(article,'p','Trạng thái: '+(active ? 'Đang nhận' : 'Đã thu hồi lúc '+when(x.revoked_at)+' bởi '+who(x.revoked_by)));
    node(article,'p','Lập lúc '+when(x.created_at)+' bởi '+who(x.created_by)+' · Mã điểm nhận: '+x.id);
    if(!active || !owns())return;
    /* Revoking is confirmed on the card it applies to: the box names what stops working. */
    const details=node(article,'details',null,'webhook-revoke');
    node(details,'summary','Thu hồi điểm nhận');
    const local=node(details,'form');
    const wrapper=node(local,'label',null), box=node(wrapper,'input');box.type='checkbox';box.required=true;
    node(wrapper,'span','Tôi hiểu rằng nhà cung cấp sẽ không gửi được sự kiện nào tới điểm nhận này nữa');
    const button=node(local,'button','Xác nhận thu hồi');button.type='submit';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      await send(x,button,()=>api(root()+'/endpoints/'+encodeURIComponent(x.id)+'/revoke','POST'),'Đã thu hồi điểm nhận: '+x.provider);
    };
  }

  function eventCard(x) {
    const article=node(events,'article',null,'panel webhook-event');article.dataset.id=x.id;
    node(article,'h4',(kinds[x.kind] || x.kind)+' · '+x.provider);
    node(article,'p','Nhận lúc '+when(x.received_at)+' · Mã sự kiện của nhà cung cấp: '+x.provider_event_id);
    node(article,'p',effectText(x.effect),'webhook-effect');
  }

  by('webhook-reload').addEventListener('click',async()=>{
    const button=by('webhook-reload'), generation=epoch;
    button.disabled=true;
    try{await load();}catch(e){if(generation===epoch)notice.textContent=refused(e);}
    finally{button.disabled=false;}
  });

  function scope(t,r,u) {
    const same=t===tenant && r===role && u===user;
    if(!same){epoch++;endpoints=[];received=[];focus=null;notice.textContent='';list.replaceChildren();events.replaceChildren();builtFor='';panel.hidden=true;panel.replaceChildren();}
    tenant=t;role=r;user=u;
    /* A client contact has no link to this page: it stays closed and asks the server for nothing. */
    section.hidden=!t || r==='client_viewer';
    fresh.hidden=!owns();
    if(!t || r==='client_viewer')return;
    buildForm();
    load().catch(e=>{notice.textContent=refused(e);});
  }
  return {scope};
}
