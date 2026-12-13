/* Billing (module SAA-05, sandbox without a payment provider): one subscription per tenant, divided into numbered periods. Staff read
   the plan catalogue, the period in force and what the tenant may still do in it; the owner and an administrator subscribe, change the
   plan (it takes effect from the next period) and cancel (the entitlement lasts until the period ends); every staff member from the
   role editor grants work, and sending the same draft again does not count twice. Each action is offered only to the role the API
   accepts it from, and a client contact has nothing on this page. When the server refuses because the page is out of date, the page is
   read again before anything else is offered. Every text is written with textContent. */
function createBillingDesk(api) {
  const by = id => document.getElementById(id);
  const section = by('billing-desk'), catalogue = by('billing-plans'), card = by('billing-subscription'), notice = by('billing-notice');
  const periodStates = {open:'đang mở',past:'đã qua',closed:'đã đóng'};
  const deciders = ['admin','owner'], granters = ['editor','admin','owner'];
  let tenant='', role='', user='', plans=[], row=null, epoch=0, focus=null, draft=null;
  const node=(parent,tag,text,className)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(className)n.className=className;parent.append(n);return n;};
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/billing';
  const when=value=>new Date(value).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'});
  const who=value=>value ? value.slice(0,8) : 'Chưa có';
  const refused=e=>'Không thực hiện được: '+e.message;
  const decides=()=>deciders.includes(role);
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
    show(held);
  }

  /* One action from the page. Its answer is drawn as the server sent it. A refusal that means the page is out of date (409: the
     subscription moved on; 403: the period is over or used up, and the periods were brought up to the clock) reads the page again
     first; any other refusal keeps what was typed. `after` names where the focus returns, and returns what to tell when the action
     was done. */
  async function act(button, action, after) {
    const generation=epoch;
    button.disabled=true;
    try {
      const answer=await action();
      if(generation!==epoch)return;
      const told=after(answer);
      notice.textContent=told;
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

  /* After an action the card is drawn again; the focus returns to the same action, or to the card heading when the action is gone. */
  function show(view) {
    row=view;
    catalogue.replaceChildren();
    card.replaceChildren();
    node(catalogue,'h3','Gói trong sandbox');
    const listing=node(catalogue,'ul');
    for(const plan of plans)node(listing,'li',plan.name+' (mã '+plan.code+'): '+plan.period_days+' ngày một kỳ, '+plan.grants_per_period+' lượt việc mỗi kỳ');
    if(row)subscription(row);else empty();
    if(!focus)return;
    const target=focus.id ? card.querySelector('[data-id="'+focus.id+'"]') : card;
    const held=target && focus.label ? [...target.querySelectorAll('button')].find(b=>b.textContent===focus.label) : null;
    const again=held || (target && target.querySelector('h3')) || by('billing-title');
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
    const button=node(local,'button','Đăng ký');button.type='submit';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      await act(button,()=>api(root()+'/subscription','POST',{plan_code:plan.value}),answer=>{
        focus={id:answer ? answer.id : '',label:'Đăng ký'};
        return answer ? 'Đã đăng ký gói '+name(answer.plan) : '';
      });
    };
  }

  function subscription(x) {
    const article=node(card,'article',null,'panel billing-card');article.dataset.id=x.id;
    const held=x.entitlement;
    node(article,'h3','Thuê bao: '+name(x.plan));
    node(article,'p','Trạng thái: '+state(x));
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

  function scope(t,r,u) {
    if(t!==tenant || r!==role || u!==user){epoch++;row=null;focus=null;draft=null;plans=[];notice.textContent='';card.replaceChildren();catalogue.replaceChildren();}
    tenant=t;role=r;user=u;
    /* The subscription of the agency is staff business: a client contact has nothing on this page. */
    section.hidden=!t || r==='client_viewer';
    if(!t || r==='client_viewer')return;
    load().catch(e=>{notice.textContent=refused(e);});
  }
  return {scope};
}
