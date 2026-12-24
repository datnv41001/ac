/* Influence (module MKT-14): communication briefs whose items — image rights, claims and statements — the contact of the client
   approves before the brief is handed over. Staff write a brief for a client and add its items; changing an item adds a revision,
   and an approval of an older revision does not count. The client contact reads each current revision and approves it by its
   number and digest; staff hand the brief over when every item is approved at its current revision. Each action is offered only
   to the role the API accepts it from. When the server refuses a change because the item moved on, the list is read again before
   anything else is offered. Every text is written with textContent, so nothing a user typed is read as markup. */
function createInfluenceDesk(api) {
  const by = id => document.getElementById(id);
  const section = by('influence-desk'), fresh = by('influence-new'), form = by('influence-form'), list = by('influence-list'), notice = by('influence-notice');
  const states = {current:'Bản hiện tại',superseded:'Đã bị thay'};
  const kinds = {claim:'Claim',image:'Quyền hình ảnh',statement:'Phát ngôn'};
  const writers = ['editor','admin','owner'];
  let tenant='', role='', user='', clients=[], brands=[], rows=[], epoch=0, focus=null, builtFor='';
  const node=(parent,tag,text,className)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(className)n.className=className;parent.append(n);return n;};
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/influence/briefs';
  const when=value=>new Date(value).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'});
  const who=value=>value ? value.slice(0,8) : 'Chưa có';
  const refused=e=>'Không thực hiện được: '+e.message;
  const mayWrite=()=>writers.includes(role);
  const clientName=id=>{const found=clients.find(c=>c.id===id);return found ? found.name : 'mã '+(id || '').slice(0,8);};
  const brandName=id=>{const found=brands.find(b=>b.id===id);return found ? found.name : '';};

  function input(parent,label,kind) {
    const wrapper=node(parent,'label',label), el=node(wrapper,kind==='textarea'?'textarea':'input');
    if(kind!=='textarea')el.type=kind;
    el.required=true;
    return el;
  }
  function choose(parent,label,options) {
    const wrapper=node(parent,'label',label), el=node(wrapper,'select');
    for(const [value,name] of options)el.add(new Option(name,value));
    el.required=true;
    return el;
  }

  function buildForm() {
    /* One request key per filled form: sending the same draft again does not create a second brief. */
    const key=[tenant,user,role,clients.length].join(':');
    if(builtFor===key)return;
    builtFor=key;
    let request='';
    form.replaceChildren();
    if(!clients.length){node(form,'p','Chưa có khách hàng nào. Lập khách hàng ở «Thiết lập nghiệp vụ» trước.');return;}
    form.oninput=()=>{if(!request)request=crypto.randomUUID();};
    const client=choose(form,'Khách hàng',clients.map(c=>[c.id,c.name]));
    /* The brand is not required; the list holds the brands of the chosen client, or the whole client when none is chosen. */
    const brand=node(node(form,'label','Thương hiệu (không bắt buộc)'),'select');
    const fill=()=>{const keep=brand.value;brand.replaceChildren(new Option('Không chọn thương hiệu',''));for(const b of brands.filter(b=>b.client_id===client.value))brand.add(new Option(b.name,b.id));brand.value=[...brand.options].some(o=>o.value===keep) ? keep : '';};
    client.addEventListener('change',fill);
    fill();
    const title=input(form,'Tiêu đề','text');title.maxLength=160;
    const button=node(form,'button','Lập brief');button.type='submit';
    form.onsubmit=async event=>{
      event.preventDefault();
      if(!form.reportValidity())return;
      const generation=epoch;
      button.disabled=true;
      try {
        const made=await api(root(),'POST',{request_key:request || crypto.randomUUID(),client_id:client.value,...(brand.value ? {brand_id:brand.value} : {}),title:title.value.trim()});
        if(generation!==epoch)return;
        request='';form.reset();fill();
        notice.textContent='Đã lập brief: '+made.title;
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

  /* After an action the list is drawn again; the focus returns to the same action, or to the heading of the item it belonged to,
     or to the brief when the action is gone. */
  function render() {
    list.replaceChildren();
    if(!rows.length)node(list,'p','Chưa có brief nào.','empty');
    for(const brief of rows)card(brief);
    if(!focus)return;
    const target=list.querySelector('[data-id="'+focus.id+'"]');
    const part=focus.item && target ? target.querySelector('[data-id="'+focus.item+'"]') : target;
    const held=part && focus.label ? [...part.querySelectorAll('button')].find(b=>b.textContent===focus.label && !b.disabled) : null;
    const again=held || (part && part.querySelector(focus.item ? 'h4' : 'h3'));
    if(again){
      if(!held)again.tabIndex=-1;
      again.focus();
    }
    focus=null;
  }

  /* One action from a card. A refusal that means the brief or the item moved on (409) reads the list again first, so the next
     try starts from what is current; any other refusal keeps what was typed. */
  async function send(brief,button,action,done,item) {
    const generation=epoch;
    button.disabled=true;
    try {
      await action();
      if(generation!==epoch)return;
      notice.textContent=done;
    } catch(e){
      if(generation!==epoch)return;
      notice.textContent=refused(e);
      if(e.status!==409){button.disabled=false;return;}
    }
    focus={id:brief.id,item,label:button.textContent};
    await load();
  }

  function card(x) {
    const article=node(list,'article',null,'panel influence-card');article.dataset.id=x.id;
    const draft=x.status==='draft';
    const left=Object.values(x.waiting).reduce((sum,n)=>sum+n,0);
    node(article,'h3',x.title);
    node(article,'p',(role==='client_viewer' ? '' : 'Khách: '+clientName(x.client_id)+(brandName(x.brand_id) ? ' · Thương hiệu: '+brandName(x.brand_id) : '')+' · ')
      +'Trạng thái: '+(draft ? 'Bản nháp' : 'Đã bàn giao lúc '+when(x.handed_over_at)+' bởi '+who(x.handed_over_by)));
    /* What still keeps the brief from being handed over, counted from the revisions that are current now. */
    if(draft)node(article,'p',!x.items.length ? 'Chưa có mục nào.' : left ? 'Còn '+left+' mục chờ duyệt ở bản hiện tại.' : 'Mọi mục đều đã được duyệt ở bản hiện tại.','influence-waiting');
    for(const item of x.items)itemCard(article,x,item,draft);
    const actions=node(article,'div',null,'influence-actions');
    if(draft && mayWrite()){
      const local=node(actions,'form',null,'influence-add');
      const kind=choose(local,'Loại mục',Object.entries(kinds));
      const content=input(local,'Nội dung mục mới','textarea');content.maxLength=1000;
      const button=node(local,'button','Thêm mục');button.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await send(x,button,()=>api(root()+'/'+encodeURIComponent(x.id)+'/items','POST',{kind:kind.value,content:content.value.trim()}),'Đã thêm mục: '+kinds[kind.value]);
      };
      /* Handing over is offered once every item is approved at its current revision; the server counts again. */
      const hand=node(actions,'button','Bàn giao brief');hand.type='button';hand.disabled=!x.ready;
      hand.addEventListener('click',()=>send(x,hand,()=>api(root()+'/'+encodeURIComponent(x.id)+'/handover','POST'),'Đã bàn giao brief: '+x.title));
    }
  }

  function itemCard(article,brief,item,draft) {
    const block=node(article,'div',null,'influence-item');block.dataset.id=item.id;block.dataset.kind=item.kind;
    const current=item.revisions.find(r=>r.state==='current');
    const name=kinds[item.kind];
    node(block,'h4',name+' · Bản hiện tại: '+item.current_revision+' · '+(item.approved ? 'Đã duyệt bởi '+who(current.approved_by)+' lúc '+when(current.approved_at) : 'Chờ duyệt'));
    node(block,'p',current.content);
    node(block,'p','Mã bản (digest): '+current.digest);
    const history=node(block,'details');
    node(history,'summary','Lịch sử các bản ('+item.revisions.length+')');
    const entries=node(history,'ol');
    for(const r of item.revisions)node(entries,'li','Bản '+r.revision+' · '+states[r.state]+' · '+(r.approved_by?'đã duyệt bởi '+who(r.approved_by):'chưa duyệt')+' · '+r.content);
    if(!draft)return;
    const actions=node(block,'div',null,'influence-actions');
    if(mayWrite()){
      /* The new revision starts from the text of the current one, so only what changed is typed. */
      const local=node(actions,'form',null,'influence-revise');
      const content=input(local,'Nội dung của bản mới','textarea');content.maxLength=1000;content.value=current.content;
      const button=node(local,'button','Lập bản mới');button.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await send(brief,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/items/'+encodeURIComponent(item.id)+'/revisions','POST',{base_revision:item.current_revision,content:content.value.trim()}),
                  'Đã lập bản '+(item.current_revision+1)+' của mục '+name,item.id);
      };
    } else if(role==='client_viewer' && !item.approved){
      const local=node(actions,'form',null,'influence-approve');
      const wrapper=node(local,'label',null), box=node(wrapper,'input');box.type='checkbox';box.required=true;
      node(wrapper,'span','Tôi đã đọc bản '+current.revision+' của mục '+name+' như trên');
      const button=node(local,'button','Duyệt bản '+current.revision);button.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await send(brief,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/items/'+encodeURIComponent(item.id)+'/approvals','POST',{revision:current.revision,digest:current.digest}),
                  'Đã duyệt bản '+current.revision+' của mục '+name,item.id);
      };
    }
  }

  function scope(t,r,c,u,b) {
    if(t!==tenant || r!==role || u!==user){epoch++;rows=[];focus=null;notice.textContent='';list.replaceChildren();builtFor='';}
    tenant=t;role=r;user=u;clients=c || [];brands=b || [];
    section.hidden=!t;
    fresh.hidden=!mayWrite();
    if(!t)return;
    buildForm();
    load().catch(e=>{notice.textContent=refused(e);});
  }
  return {scope};
}
