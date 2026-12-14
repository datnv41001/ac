/* Influence (module MKT-14): communication briefs whose items — image rights, claims and statements — the contact of the client
   approves before the brief is handed over. Staff write a brief for a client and add its items; changing an item adds a revision,
   and an approval of an older revision does not count. The client contact reads each current revision and approves it by its
   number and digest; staff hand the brief over when every item is approved at its current revision. Each action is offered only
   to the role the API accepts it from. When the server refuses a change because the item moved on, the list is read again before
   anything else is offered. Every text is written with textContent, so nothing a user typed is read as markup.
   A brief that was handed over opens its execution phase in its card: staff research prospects and move them to the shortlist, the
   contact of the client approves or rejects a shortlisted prospect by the version and the digest of the content they read, and staff
   record what happened outside on a prospect the client approved at its current content. */
function createInfluenceDesk(api) {
  const by = id => document.getElementById(id);
  const section = by('influence-desk'), fresh = by('influence-new'), form = by('influence-form'), list = by('influence-list'), notice = by('influence-notice');
  const states = {current:'Bản hiện tại',superseded:'Đã bị thay'};
  const kinds = {claim:'Claim',image:'Quyền hình ảnh',statement:'Phát ngôn'};
  const writers = ['editor','admin','owner'];
  /* The execution phase of a handed-over brief (AD-60, part one): the prospects staff researched and the list they are on; whether
     the client approved one is computed by the server for the content that is current, so a decision names a version and a digest. */
  const kindsOf={kol:'KOL',koc:'KOC',media:'Báo đài'}, lists={researched:'Danh sách nghiên cứu',shortlisted:'Danh sách chọn'};
  const verdicts={approved:'Chấp thuận',rejected:'Từ chối'}, results={contacted:'Đã liên hệ',agreed:'Đã thỏa thuận',declined:'Đã từ chối'};
  /* The ten fields of a prospect in the order of the form: the field, its label and its longest value (a select names its kind). */
  const prospectFields=[['kind','Loại ứng viên','select'],['name','Tên ứng viên',160],['outlet','Kênh hoặc báo',120],['topic','Chủ đề',160],['region','Khu vực',80],
    ['language','Ngôn ngữ',32],['audience','Khách quan tâm',80],['fee','Phí như đã biết',80],['source_note','Ghi chú nguồn',400],['fit_reason','Lý do phù hợp',400]];
  let tenant='', role='', user='', clients=[], brands=[], rows=[], epoch=0, focus=null, builtFor='';
  let run=new Map(), opened=new Set(), runFocus=null;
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
    for(const brief of rows)if(opened.has(brief.id) && !run.has(brief.id))loadRun(brief);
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
    if(!draft)runPanel(article,x);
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

  /* The execution panel of a handed-over brief sits in its card and reads its prospects when it is opened; each action reads the
     list of that brief again, so what the page offers comes from what the server holds now. */
  function runPanel(article,brief) {
    const panel=node(article,'details',null,'influence-run');panel.dataset.id='run';
    if(opened.has(brief.id))panel.open=true;
    node(panel,'summary','Pha thực thi · Ứng viên');
    const body=node(panel,'div',null,'influence-run-body');
    panel.addEventListener('toggle',()=>{
      if(!panel.open)return;
      opened.add(brief.id);
      if(!run.has(brief.id))loadRun(brief);
    });
    drawRun(body,brief);
  }

  function drawRun(body,brief) {
    body.replaceChildren();
    const found=run.get(brief.id);
    if(!found){node(body,'p','Đang đọc danh sách ứng viên…','empty');return;}
    if(mayWrite())addProspect(body,brief);
    const column=node(body,'div',null,'influence-prospects');
    if(!found.length)node(column,'p','Chưa có ứng viên nào.','empty');
    for(const p of found)prospectCard(column,brief,p);
  }

  async function loadRun(brief) {
    const generation=epoch;
    run.set(brief.id,null);
    try {
      const found=await api(root()+'/'+encodeURIComponent(brief.id)+'/prospects');
      if(generation!==epoch)return;
      run.set(brief.id,found);
    } catch(e){
      if(generation!==epoch)return;
      run.delete(brief.id);
      notice.textContent=refused(e);
      return;
    }
    renderRun(brief);
  }

  /* After an action the prospects of the brief are drawn again; the focus returns to the same action, or to the heading of the
     prospect it belonged to, or to the button of the form it came from. */
  function renderRun(brief) {
    const body=list.querySelector('article[data-id="'+brief.id+'"] .influence-run-body');
    if(!body)return;
    drawRun(body,brief);
    if(!runFocus)return;
    const part=runFocus.prospect ? body.querySelector('[data-id="'+runFocus.prospect+'"]') : null;
    const shown=b=>!b.disabled && !b.closest('details:not([open])');
    const held=part ? [...part.querySelectorAll('button')].find(b=>b.textContent===runFocus.label && shown(b))
                    : [...body.querySelectorAll('button')].find(b=>b.textContent===runFocus.label && shown(b));
    const again=held || (part && part.querySelector('h5'));
    if(again){
      if(!held)again.tabIndex=-1;
      again.focus();
    }
    runFocus=null;
  }

  /* A refusal that means the prospect moved on (409) reads the list again first, so the next try starts from what is current; any
     other refusal keeps what was typed. Says whether the action was carried out. */
  async function sendRun(brief,prospect,button,action,done) {
    const generation=epoch;
    button.disabled=true;
    let carried=false;
    try {
      await action();
      if(generation!==epoch)return false;
      carried=true;
      notice.textContent=done;
    } catch(e){
      if(generation!==epoch)return false;
      notice.textContent=refused(e);
      if(e.status!==409){button.disabled=false;return false;}
    }
    runFocus={prospect:prospect ? prospect.id : null,label:button.textContent};
    await loadRun(brief);
    return carried;
  }

  function prospectForm(parent,prospect) {
    /* The ten fields of a prospect; given a prospect, the form starts from its current content. */
    const made={};
    for(const [field,label,limit] of prospectFields){
      made[field]=limit==='select' ? choose(parent,label,[['kol','KOL'],['koc','KOC'],['media','Báo đài']]) : input(parent,label,limit>100 ? 'textarea' : 'text');
      if(limit!=='select')made[field].maxLength=limit;
      if(prospect)made[field].value=prospect[field];
    }
    return ()=>{const body={};for(const [field,label,limit] of prospectFields)body[field]=limit==='select' ? made[field].value : made[field].value.trim();return body;};
  }

  function addProspect(parent,brief) {
    const local=node(parent,'form',null,'influence-prospect-add');
    const read=prospectForm(local);
    const button=node(local,'button','Thêm ứng viên');button.type='submit';
    let request='';
    local.oninput=()=>{if(!request)request=crypto.randomUUID();};
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      const name=read().name;
      /* The request key stays until the prospect is recorded, so sending the same form again does not make a second prospect. */
      if(await sendRun(brief,null,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/prospects','POST',{request_key:request || crypto.randomUUID(),...read()}),'Đã thêm ứng viên: '+name)){
        request='';local.reset();
      }
    };
  }

  function prospectCard(column,brief,p) {
    const block=node(column,'article',null,'influence-prospect');block.dataset.id=p.id;block.dataset.status=p.status;block.dataset.outcome=p.outcome || '';
    const short=p.status==='shortlisted', signed=p.approval ? p.approval.state : '', ended=p.outcome==='agreed' || p.outcome==='declined';
    const place=root()+'/'+encodeURIComponent(brief.id)+'/prospects/'+encodeURIComponent(p.id);
    const head=node(block,'h5',p.name+' · '+kindsOf[p.kind]+' · '+lists[p.status]);head.tabIndex=-1;
    node(block,'p','Kênh hoặc báo: '+p.outlet+' · Chủ đề: '+p.topic+' · Khu vực: '+p.region+' · Ngôn ngữ: '+p.language);
    node(block,'p','Khách quan tâm: '+p.audience+' · Phí như đã biết: '+p.fee);
    node(block,'p','Ghi chú nguồn: '+p.source_note);
    node(block,'p','Lý do phù hợp: '+p.fit_reason);
    /* The digest the client decides by is on the page, in full, next to the version it belongs to. */
    node(block,'p','Phiên bản: '+p.version+' · Mã nội dung (digest): '+p.digest,'influence-prospect-digest');
    node(block,'p','Quyết định của khách: '+(p.approval ? verdicts[p.approval.state]+' bởi '+who(p.approval.by)+' lúc '+when(p.approval.at)+' (tính cho nội dung hiện tại)' : 'chưa có quyết định nào tính cho nội dung hiện tại'));
    node(block,'p','Kết quả ngoài hệ thống: '+(p.outcome ? results[p.outcome]+' lúc '+when(p.outcome_at)+' bởi '+who(p.outcome_by) : 'chưa ghi'));
    node(block,'p','Ghi nhận lúc '+when(p.created_at)+' bởi '+who(p.author_id)+' · sửa lần cuối '+when(p.updated_at),'influence-prospect-meta');
    if(p.decisions.length){
      const history=node(block,'details');
      node(history,'summary','Lịch sử quyết định ('+p.decisions.length+')');
      const entries=node(history,'ol');
      for(const d of p.decisions)node(entries,'li','Quyết định '+d.seq+' · '+verdicts[d.decision]+' · trên phiên bản '+d.version+(d.counts ? ' · còn tính' : ' · không còn tính')
                                     +(d.reason ? ' · lý do: '+d.reason : '')+' · bởi '+who(d.by)+' lúc '+when(d.at));
    }
    const actions=node(block,'div',null,'influence-actions');
    if(mayWrite() && !ended){
      /* Staff edit the content from the version the page read; an edit makes every earlier decision stop counting. */
      const edit=node(actions,'details',null,'influence-prospect-edit');
      node(edit,'summary','Sửa nội dung');
      const local=node(edit,'form',null,'influence-edit');
      const read=prospectForm(local,p);
      const save=node(local,'button','Lưu nội dung đã sửa');save.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await sendRun(brief,p,save,()=>api(place,'PUT',{...read(),expected_version:p.version}),'Đã lưu phiên bản '+(p.version+1)+' của ứng viên: '+read().name);
      };
      if(!p.outcome){
        const move=node(actions,'button',short ? 'Trả về danh sách nghiên cứu' : 'Thêm vào danh sách chọn');move.type='button';
        move.addEventListener('click',()=>sendRun(brief,p,move,()=>api(place+'/status','PUT',{status:short ? 'researched' : 'shortlisted',expected_version:p.version}),
                                                'Đã chuyển ứng viên '+p.name+' sang '+(short ? lists.researched : lists.shortlisted)));
      }
      /* What happened outside is recorded only on a shortlisted prospect the client approved at its current content. */
      if(short && signed==='approved'){
        if(!p.outcome){
          const first=node(actions,'button','Ghi đã liên hệ');first.type='button';
          first.addEventListener('click',()=>sendRun(brief,p,first,()=>api(place+'/outcome','PUT',{outcome:'contacted',expected_version:p.version}),'Đã ghi: đã liên hệ với '+p.name));
        } else if(p.outcome==='contacted'){
          for(const [outcome,label] of [['agreed','Ghi đã thỏa thuận'],['declined','Ghi từ chối']]){
            const last=node(actions,'button',label);last.type='button';
            last.addEventListener('click',()=>sendRun(brief,p,last,()=>api(place+'/outcome','PUT',{outcome,expected_version:p.version}),'Đã ghi: '+results[outcome]+' với '+p.name));
          }
        }
      }
    } else if(role==='client_viewer' && short){
      /* The contact decides on the version and the digest they read; a rejection says why. */
      const local=node(actions,'form',null,'influence-decide');
      const wrapper=node(local,'label',null), box=node(wrapper,'input');box.type='checkbox';box.required=true;
      node(wrapper,'span','Tôi đã đọc phiên bản '+p.version+' của ứng viên '+p.name+' như trên');
      const choice=choose(local,'Quyết định',[['approved','Chấp thuận'],['rejected','Từ chối']]);
      const reason=input(local,'Lý do từ chối','textarea');reason.maxLength=400;reason.required=false;
      choice.addEventListener('change',()=>{reason.required=choice.value==='rejected';});
      const button=node(local,'button','Ghi quyết định');button.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await sendRun(brief,p,button,()=>api(place+'/decisions','POST',{decision:choice.value,expected_version:p.version,digest:p.digest,reason:choice.value==='rejected' ? reason.value.trim() : null}),
                      'Đã ghi quyết định: '+verdicts[choice.value]+' phiên bản '+p.version+' của ứng viên '+p.name);
      };
    }
  }

  function scope(t,r,c,u,b) {
    if(t!==tenant || r!==role || u!==user){epoch++;rows=[];focus=null;notice.textContent='';list.replaceChildren();builtFor='';run.clear();opened.clear();runFocus=null;}
    tenant=t;role=r;user=u;clients=c || [];brands=b || [];
    section.hidden=!t;
    fresh.hidden=!mayWrite();
    if(!t)return;
    buildForm();
    load().catch(e=>{notice.textContent=refused(e);});
  }
  return {scope};
}
