/* Commercial (module AGY-03): statements of work with numbered revisions. Staff write a statement of work for a client and change
   its price or scope, which adds a revision; the client contact reads the current revision and signs it by its number and digest.
   The list holds what the signed-in member may see; each action is offered only to the role the API accepts it from. When the
   server refuses a change because the statement of work moved on, the list is read again before anything else is offered. Every
   text is written with textContent, so nothing a user typed is read as markup. */
function createCommercialDesk(api) {
  const by = id => document.getElementById(id);
  const section = by('commercial-desk'), fresh = by('commercial-new'), form = by('commercial-form'), list = by('commercial-list'), notice = by('commercial-notice');
  const states = {current:'Bản hiện tại',superseded:'Đã bị thay'};
  const writers = ['editor','admin','owner'];
  let tenant='', role='', user='', clients=[], rows=[], epoch=0, focus=null, builtFor='';
  const node=(parent,tag,text,className)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(className)n.className=className;parent.append(n);return n;};
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/commercial/sows';
  const when=value=>new Date(value).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'});
  const who=value=>value ? value.slice(0,8) : 'Chưa có';
  /* The server sends the price as a decimal string with two places; grouping the digits for reading does not touch the value. */
  const money=(amount,currency)=>{const [whole,cents]=amount.split('.');return whole.replace(/\B(?=(\d{3})+(?!\d))/g,'.')+','+cents+' '+currency;};
  const refused=e=>'Không thực hiện được: '+e.message;
  const mayWrite=()=>writers.includes(role);
  const clientName=id=>{const found=clients.find(c=>c.id===id);return found ? found.name : 'mã '+(id || '').slice(0,8);};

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

  /* The price, the currency and the scope of one revision; a revision that exists fills them in, so only what changed is typed. */
  function terms(parent,revision) {
    const price=input(parent,'Giá','text',revision ? {} : {inputmode:'decimal',pattern:'[0-9]{1,12}([.][0-9]{1,2})?',placeholder:'12000000 hoặc 12000000.50',maxlength:'15',autocomplete:'off'});
    const cash=input(parent,'Tiền tệ (mã ba chữ cái)','text',revision ? {maxlength:'3',autocomplete:'off'} : {pattern:'[A-Z]{3}',placeholder:'VND',maxlength:'3',autocomplete:'off'});
    const scope=input(parent,'Phạm vi','textarea');scope.maxLength=4000;
    const rounds=input(parent,'Số vòng sửa cho mỗi tài liệu (để trống nếu không nêu)','number',{min:'0',max:'99',step:'1',inputmode:'numeric'});rounds.required=false;
    cash.addEventListener('input',()=>{cash.value=cash.value.toUpperCase();});
    if(revision){price.value=revision.price_amount;cash.value=revision.currency;scope.value=revision.scope_text;rounds.value=revision.revision_rounds ?? '';}
    return ()=>({price_amount:price.value.trim(),currency:cash.value.trim(),scope:scope.value.trim(),revision_rounds:rounds.value===''?null:Number(rounds.value)});
  }

  function buildForm() {
    /* One request key per filled form: sending the same draft again does not create a second statement of work. */
    const key=[tenant,user,role,clients.length].join(':');
    if(builtFor===key)return;
    builtFor=key;
    let request='';
    form.replaceChildren();
    if(!clients.length){node(form,'p','Chưa có khách hàng nào. Lập khách hàng ở «Thiết lập nghiệp vụ» trước.');return;}
    form.oninput=()=>{if(!request)request=crypto.randomUUID();};
    const client=choose(form,'Khách hàng',clients.map(c=>[c.id,c.name]));
    const title=input(form,'Tiêu đề','text');title.maxLength=160;
    const body=terms(form,null);
    const button=node(form,'button','Lập hợp đồng');button.type='submit';
    form.onsubmit=async event=>{
      event.preventDefault();
      if(!form.reportValidity())return;
      const generation=epoch;
      button.disabled=true;
      try {
        const made=await api(root(),'POST',{request_key:request || crypto.randomUUID(),client_id:client.value,title:title.value.trim(),...body()});
        if(generation!==epoch)return;
        request='';form.reset();notice.textContent='Đã lập hợp đồng: '+made.title;
        focus={id:made.id};
        await load();
      } catch(e){if(generation===epoch){notice.textContent=refused(e);button.disabled=false;}}
    };
  }

  async function load() {
    const generation=epoch;
    const found=await api(root());
    if(generation!==epoch)return;
    rows=found;
    render();
  }

  /* After an action the list is drawn again; the focus returns to the same action, or to the statement of work when the action is gone. */
  function render() {
    list.replaceChildren();
    if(!rows.length)node(list,'p','Chưa có hợp đồng nào.','empty');
    for(const sow of rows)card(sow);
    if(!focus)return;
    const target=list.querySelector('[data-id="'+focus.id+'"]');
    const held=target && focus.label ? [...target.querySelectorAll('button')].find(b=>b.textContent===focus.label) : null;
    const again=held || (target && target.querySelector('h3'));
    if(again){
      if(!held)again.tabIndex=-1;
      again.focus();
    }
    focus=null;
  }

  /* One action from a card. A refusal that means the statement of work moved on (409) reads the list again first, so the next
     try starts from what is current; any other refusal keeps what was typed. */
  async function send(sow,button,action) {
    const generation=epoch;
    button.disabled=true;
    try {
      await action();
      if(generation!==epoch)return;
      notice.textContent='';
    } catch(e){
      if(generation!==epoch)return;
      notice.textContent=refused(e);
      if(e.status!==409){button.disabled=false;return;}
    }
    focus={id:sow.id,label:button.textContent};
    await load();
  }

  function card(x) {
    const article=node(list,'article',null,'panel commercial-card');article.dataset.id=x.id;
    const current=x.revisions.find(r=>r.state==='current');
    node(article,'h3',x.title);
    node(article,'p',(role==='client_viewer' ? '' : 'Khách: '+clientName(x.client_id)+' · ')+'Bản hiện tại: '+x.current_revision+' · '+(x.effective ? 'Có hiệu lực' : 'Chưa có hiệu lực'));
    const block=node(article,'div',null,'commercial-terms');
    node(block,'p','Giá: '+money(current.price_amount,current.currency));
    node(block,'p','Phạm vi: '+current.scope);
    if(current.reason)node(block,'p','Lý do của bản này: '+current.reason);
    node(block,'p','Mã bản (digest): '+current.digest);
    node(block,'p',current.signed_by ? 'Đã ký bởi '+who(current.signed_by)+' lúc '+when(current.signed_at) : 'Chưa ký');
    const history=node(article,'details');
    node(history,'summary','Lịch sử các bản ('+x.revisions.length+')');
    const entries=node(history,'ol');
    for(const r of x.revisions)node(entries,'li','Bản '+r.revision+' · '+states[r.state]+' · '+money(r.price_amount,r.currency)+(r.reason?' · '+r.reason:'')+' · '+(r.signed_by?'đã ký bởi '+who(r.signed_by):'chưa ký'));
    const actions=node(article,'div',null,'commercial-actions');
    if(mayWrite()){
      const local=node(actions,'form',null,'commercial-revise');
      const body=terms(local,current);
      const reason=input(local,'Lý do thay đổi','text');reason.maxLength=400;reason.minLength=3;
      const button=node(local,'button','Lập bản mới');button.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await send(x,button,()=>api(root()+'/'+encodeURIComponent(x.id)+'/revisions','POST',{base_revision:x.current_revision,...body(),reason:reason.value.trim()}));
      };
    }
    if(role==='client_viewer' && !current.signed_by){
      const local=node(actions,'form',null,'commercial-sign');
      const wrapper=node(local,'label',null), box=node(wrapper,'input');box.type='checkbox';box.required=true;
      node(wrapper,'span','Tôi đã đọc bản '+current.revision+': giá '+money(current.price_amount,current.currency)+', phạm vi như trên');
      const button=node(local,'button','Ký bản '+current.revision);button.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await send(x,button,()=>api(root()+'/'+encodeURIComponent(x.id)+'/signoffs','POST',{revision:current.revision,digest:current.digest}));
      };
    }
  }

  function scope(t,r,c,u,show) {
    if(t!==tenant || r!==role || u!==user){epoch++;rows=[];focus=null;notice.textContent='';list.replaceChildren();builtFor='';}
    tenant=t;role=r;user=u;clients=c || [];
    section.hidden=!t;
    fresh.hidden=!mayWrite();
    if(!t)return;
    buildForm();
    if(show)focus={id:show};
    load().catch(e=>{notice.textContent=refused(e);});
  }
  return {scope};
}
