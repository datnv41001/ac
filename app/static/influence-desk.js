/* Influence (module MKT-14): communication briefs whose items — image rights, claims and statements — the contact of the client
   approves before the brief is handed over. Staff write a brief for a client and add its items; changing an item adds a revision,
   and an approval of an older revision does not count. The client contact reads each current revision and approves it by its
   number and digest; staff hand the brief over when every item is approved at its current revision. Each action is offered only
   to the role the API accepts it from. When the server refuses a change because the item moved on, the list is read again before
   anything else is offered. Every text is written with textContent, so nothing a user typed is read as markup.
   A brief that was handed over opens its execution phase in its card: staff research prospects and move them to the shortlist, the
   contact of the client approves or rejects a shortlisted prospect by the version and the digest of the content they read, and staff
   record what happened outside on a prospect the client approved at its current content.
   After the hand-over staff also record what a post reached, with the source of the figures and its date, and reconcile a declared
   outcome once with the digest of its receipt; the totals are the server's, computed when they are read. */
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
  const draftKinds={outreach:'Thư ngỏ',press_release:'Thông cáo báo chí',statement:'Tuyên bố'}, scopes={within_scope:'Trong phạm vi',outside_scope:'Ngoài phạm vi'};
  const contractStates={drafted:'Đã soạn',sent_outside:'Đã gửi ra ngoài',signed:'Đã ký'}, lineFields=[['consent_form','Mẫu đơn đồng ý',200],['consent_digest','Mã bản đơn đồng ý',64],['fee_amount','Phí',40],['fee_currency','Đơn vị tiền',3],['fee_unit','Đơn vị tính',80]];
  /* The ten fields of a prospect in the order of the form: the field, its label and its longest value (a select names its kind). */
  const prospectFields=[['kind','Loại ứng viên','select'],['name','Tên ứng viên',160],['outlet','Kênh hoặc báo',120],['topic','Chủ đề',160],['region','Khu vực',80],
    ['language','Ngôn ngữ',32],['audience','Khách quan tâm',80],['fee','Phí như đã biết',80],['source_note','Ghi chú nguồn',400],['fit_reason','Lý do phù hợp',400]];
  let tenant='', role='', user='', clients=[], brands=[], rows=[], epoch=0, focus=null, builtFor='';
  let run=new Map(), papers=new Map(), deals=new Map(), plans=new Map(), marks=new Map(), opened=new Set(), runFocus=null;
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
    /* A reminder about the advertising notice of a statement: the writer can still change the text, the approver reads the same words. */
    if(draft && item.ad_notice){
      const hint=node(block,'div',null,'influence-ad-notice');hint.dataset.state=item.ad_notice.state;
      /* No warning colour: many statements are the company's own people, who are not paid for them. */
      node(hint,'span','Nhắc về quảng cáo','state-chip');
      node(hint,'p',item.ad_notice.text);
      if(item.ad_notice.basis)node(hint,'small',item.ad_notice.basis);
    }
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
    node(panel,'summary','Pha thực thi');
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
    const found=run.get(brief.id), written=papers.get(brief.id), agreed=deals.get(brief.id), worked=plans.get(brief.id), tally=marks.get(brief.id);
    if(!found || !written || !agreed || !worked || !tally){node(body,'p','Đang đọc pha thực thi…','empty');return;}
    /* One block a part of the execution; each shows only what the signed-in role may do. */
    const prospects=node(body,'section',null,'influence-part');
    node(prospects,'h3','Ứng viên');
    if(mayWrite())addProspect(prospects,brief);
    const column=node(prospects,'div',null,'influence-prospects');
    if(!found.length)node(column,'p','Chưa có ứng viên nào.','empty');
    for(const p of found)prospectCard(column,brief,p);
    const drafts=node(body,'section',null,'influence-part');
    node(drafts,'h3','Bản thảo');
    if(mayWrite())addDraft(drafts,brief);
    const shelf=node(drafts,'div',null,'influence-drafts');
    if(!written.length)node(shelf,'p','Chưa có bản thảo nào.','empty');
    for(const d of written)draftCard(shelf,brief,d);
    const file=node(body,'section',null,'influence-part');
    node(file,'h3','Hồ sơ thỏa thuận');
    if(mayWrite())addAgreement(file,brief,found);
    const book=node(file,'div',null,'influence-agreements');
    if(!agreed.length)node(book,'p','Chưa có dòng thỏa thuận nào.','empty');
    for(const a of agreed)agreementCard(book,brief,a,found);
    const work=node(body,'section',null,'influence-part');
    node(work,'h3','Việc của sự kiện');
    const crew=people(brief,found,written,agreed,worked);
    if(mayWrite())addTask(work,brief,crew);
    const board=node(work,'div',null,'influence-tasks');
    if(!worked.length)node(board,'p','Chưa có việc nào.','empty');
    for(const t of worked)taskCard(board,brief,t,crew);
    const gains=node(body,'section',null,'influence-part');
    node(gains,'h3','Đo lường kết quả');
    node(gains,'p','Tính lúc '+when(tally.summary.computed_at)+' · Đã đối soát: '+figures(tally.summary.reconciled)+' · Đã khai, chưa đối soát: '+figures(tally.summary.declared),'influence-outcome-totals');
    if(mayWrite())addOutcome(gains,brief,found,written);
    const ledger=node(gains,'div',null,'influence-outcomes');
    if(!tally.outcomes.length)node(ledger,'p','Chưa có kết quả đo nào.','empty');
    for(const o of tally.outcomes)outcomeCard(ledger,brief,o,found,written);
  }

  async function loadRun(brief) {
    const generation=epoch;
    run.set(brief.id,null);papers.set(brief.id,null);deals.set(brief.id,null);plans.set(brief.id,null);marks.set(brief.id,null);
    try {
      const base=root()+'/'+encodeURIComponent(brief.id);
      const found=await api(base+'/prospects'), written=await api(base+'/drafts'), agreed=await api(base+'/agreements'), worked=await api(base+'/tasks'), measured=await api(base+'/outcomes'), summed=await api(base+'/outcomes/summary');
      if(generation!==epoch)return;
      run.set(brief.id,found);papers.set(brief.id,written);deals.set(brief.id,agreed);plans.set(brief.id,worked);marks.set(brief.id,{outcomes:measured,summary:summed});
    } catch(e){
      if(generation!==epoch)return;
      run.delete(brief.id);papers.delete(brief.id);deals.delete(brief.id);plans.delete(brief.id);marks.delete(brief.id);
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

  function addDraft(parent,brief) {
    const local=node(parent,'form',null,'influence-draft-add');
    const kind=choose(local,'Loại bản thảo',[['outreach','Thư ngỏ'],['press_release','Thông cáo báo chí'],['statement','Tuyên bố']]);
    const title=input(local,'Tiêu đề','text');title.maxLength=160;
    const content=input(local,'Nội dung','textarea');content.maxLength=4000;
    const button=node(local,'button','Thêm bản thảo');button.type='submit';
    let request='';
    local.oninput=()=>{if(!request)request=crypto.randomUUID();};
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      const body={kind:kind.value,title:title.value.trim(),content:content.value.trim(),request_key:request || crypto.randomUUID()};
      /* The request key stays until the draft is recorded, so sending the same form again does not make a second draft. */
      if(await sendRun(brief,null,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/drafts','POST',body),'Đã thêm bản thảo: '+body.title)){
        request='';local.reset();
      }
    };
  }

  function draftCard(shelf,brief,d) {
    const block=node(shelf,'article',null,'influence-draft');block.dataset.id=d.id;
    const place=root()+'/'+encodeURIComponent(brief.id)+'/drafts/'+encodeURIComponent(d.id);
    const head=node(block,'h5',d.title+' · '+draftKinds[d.kind]);head.tabIndex=-1;
    /* The digest a check or a mark names is on the page, in full, next to the revision it belongs to. */
    node(block,'p','Phiên bản: '+d.current_revision+' · Mã nội dung (digest): '+d.digest,'influence-draft-digest');
    const now=d.revisions.find(r=>r.state==='current');
    if(now)node(block,'div',now.content,'influence-draft-content');
    if(d.revisions.length>1){
      const versions=node(block,'details',null,'influence-versions');
      node(versions,'summary','Các phiên bản ('+d.revisions.length+')');
      const entries=node(versions,'ol');
      for(const r of d.revisions.slice().reverse()){
        const entry=node(entries,'li','Phiên bản '+r.revision+' · '+states[r.state]+' · bởi '+who(r.author_id)+' lúc '+when(r.created_at));
        if(r!==now)node(entry,'div',r.content,'influence-draft-content');
      }
    }
    /* The check that counts is the newest one made for the revision that is current; its findings name what is not approved. */
    node(block,'p','Kiểm phạm vi: '+(d.scope ? scopes[d.scope] : 'chưa kiểm ở phiên bản hiện tại'),'influence-draft-scope');
    if(d.scope==='outside_scope'){
      const latest=d.checks.find(c=>c.counts), found=node(block,'ul',null,'influence-findings');
      for(const f of latest.findings)node(found,'li',(f.kind==='quote' ? 'Trích dẫn «'+f.text+'»' : 'Số liệu '+f.text)+' không có trong nội dung khách đã duyệt');
    }
    if(d.checks.length){
      const history=node(block,'details',null,'influence-draft-checks');
      node(history,'summary','Lịch sử kiểm ('+d.checks.length+')');
      const entries=node(history,'ol');
      for(const c of d.checks.slice().reverse())node(entries,'li','Lần '+c.seq+' · trên phiên bản '+c.revision+' · '+scopes[c.result]+(c.counts ? ' · còn tính' : ' · không còn tính')+' · bởi '+who(c.by)+' lúc '+when(c.created_at));
    }
    node(block,'p','Đã kiểm: '+(d.checked ? 'phiên bản '+d.current_revision+' bởi '+who(d.checked_by)+' lúc '+when(d.checked_at) : 'chưa đánh dấu ở phiên bản hiện tại'));
    node(block,'p','Lập lúc '+when(d.created_at)+' bởi '+who(d.author_id)+' · sửa lần cuối '+when(d.updated_at),'influence-draft-meta');
    if(mayWrite()){
      const actions=node(block,'div',null,'influence-actions');
      /* A new revision is made from the revision the editor read, named by its number and its digest. */
      const revise=node(actions,'details',null,'influence-draft-revise');
      node(revise,'summary','Lập phiên bản mới');
      const local=node(revise,'form',null,'influence-redraft');
      const content=input(local,'Nội dung mới','textarea');content.maxLength=4000;
      const save=node(local,'button','Lưu phiên bản '+(d.current_revision+1));save.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await sendRun(brief,d,save,()=>api(place+'/revisions','POST',{base_revision:d.current_revision,digest:d.digest,content:content.value.trim()}),'Đã lưu phiên bản '+(d.current_revision+1)+' của bản thảo: '+d.title);
      };
      const check=node(actions,'button','Kiểm phạm vi');check.type='button';
      check.addEventListener('click',()=>sendRun(brief,d,check,()=>api(place+'/scope-checks','POST',{revision:d.current_revision,digest:d.digest}),'Đã kiểm phạm vi phiên bản '+d.current_revision+' của bản thảo: '+d.title));
      /* The mark is offered only when a check found the revision that is current within scope. */
      if(d.scope==='within_scope' && !d.checked){
        const mark=node(actions,'button','Đánh dấu đã kiểm');mark.type='button';
        mark.addEventListener('click',()=>sendRun(brief,d,mark,()=>api(place+'/checked','PUT',{revision:d.current_revision,digest:d.digest}),'Đã đánh dấu đã kiểm phiên bản '+d.current_revision+' của bản thảo: '+d.title));
      }
    }
  }

  function lineForm(parent, prospects, a) {
    /* The five fields of an agreement line; given a line, the form starts from its current revision, and a new line also names
       the prospect of the brief it stands on. */
    const made={};
    if(prospects)made.prospect=choose(parent,'Ứng viên',prospects.map(p=>[p.id,p.name+' · '+kindsOf[p.kind]]));
    for(const [field,label,limit] of lineFields){
      made[field]=input(parent,label,'text');made[field].maxLength=limit;
      if(a)made[field].value=a.revisions.find(r=>r.state==='current')[field];
    }
    /* The fee is written in digits, and the currency as three capital letters, so both read the same on every market. */
    made.consent_digest.minLength=64;
    made.fee_amount.pattern='[0-9]+([.][0-9]{1,2})?';
    made.fee_currency.pattern='[A-Z]{3}';
    return ()=>{const body={};for(const [field] of lineFields)body[field]=made[field].value.trim();return body;};
  }

  function addAgreement(parent,brief,found) {
    /* A line stands on a prospect of the brief: without one there is nothing to write a line on. */
    if(!found.length){node(parent,'p','Chưa có ứng viên nào để lập dòng thỏa thuận.','empty');return;}
    const local=node(parent,'form',null,'influence-agreement-add');
    const read=lineForm(local,found), mine=local.querySelector('select');
    const button=node(local,'button','Thêm dòng thỏa thuận');button.type='submit';
    let request='';
    local.oninput=()=>{if(!request)request=crypto.randomUUID();};
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      /* The request key stays until the line is recorded, so sending the same form again does not make a second line. */
      const nameOf=found.find(p=>p.id===mine.value);
      const body={prospect_id:mine.value,request_key:request || crypto.randomUUID(),...read()};
      if(await sendRun(brief,null,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/agreements','POST',body),'Đã thêm dòng thỏa thuận với '+(nameOf ? nameOf.name : 'ứng viên'))){
        request='';local.reset();
      }
    };
  }

  function agreementCard(book,brief,a,found) {
    const block=node(book,'article',null,'influence-agreement');block.dataset.id=a.id;
    const place=root()+'/'+encodeURIComponent(brief.id)+'/agreements/'+encodeURIComponent(a.id);
    const maker=found.find(p=>p.id===a.prospect_id), name=maker ? maker.name : 'mã '+(a.prospect_id || '').slice(0,8);
    const head=node(block,'h5','Dòng thỏa thuận · '+name);head.tabIndex=-1;
    /* The digest an approval or a revision names is on the page, in full, next to the revision it belongs to. */
    node(block,'p','Phiên bản: '+a.current_revision+' · Mã nội dung (digest): '+a.digest,'influence-agreement-digest');
    const now=a.revisions.find(r=>r.state==='current');
    if(now){
      node(block,'p','Mẫu đơn đồng ý: '+now.consent_form);
      node(block,'p','Mã bản đơn đồng ý (digest): '+now.consent_digest);
      node(block,'p','Phí: '+now.fee_amount+' '+now.fee_currency+' · Đơn vị tính: '+now.fee_unit);
    }
    if(a.revisions.length>1){
      const versions=node(block,'details',null,'influence-versions');
      node(versions,'summary','Các phiên bản ('+a.revisions.length+')');
      const entries=node(versions,'ol');
      for(const r of a.revisions.slice().reverse())node(entries,'li','Phiên bản '+r.revision+' · '+states[r.state]+' · bởi '+who(r.author_id)+' lúc '+when(r.created_at)
                                                        +' · '+r.consent_form+' · '+r.fee_amount+' '+r.fee_currency+' '+r.fee_unit);
    }
    node(block,'p','Hợp đồng: '+contractStates[a.contract],'influence-agreement-contract');
    /* The approval that lets the contract be signed is the one for the revision that is current. */
    node(block,'p','Duyệt của khách: '+(a.approval ? 'Chấp thuận bởi '+who(a.approval.by)+' lúc '+when(a.approval.at)+' (tính cho nội dung hiện tại)' : 'chưa có lần duyệt nào tính cho nội dung hiện tại'));
    if(a.approvals.length){
      const history=node(block,'details',null,'influence-agreement-approvals');
      node(history,'summary','Lịch sử duyệt ('+a.approvals.length+')');
      const entries=node(history,'ol');
      a.approvals.slice().reverse().forEach((x,n)=>node(entries,'li','Lần '+(a.approvals.length-n)+' · trên phiên bản '+x.revision+(x.counts ? ' · còn tính' : ' · không còn tính')+' · bởi '+who(x.by)+' lúc '+when(x.at)));
    }
    node(block,'p','Lập lúc '+when(a.created_at)+' bởi '+who(a.author_id)+' · sửa lần cuối '+when(a.updated_at),'influence-draft-meta');
    if(mayWrite() && a.contract!=='signed'){
      const actions=node(block,'div',null,'influence-actions');
      /* A new revision is made from the revision the editor read, named by its number and its digest. */
      const revise=node(actions,'details',null,'influence-agreement-revise');
      node(revise,'summary','Lập phiên bản mới');
      const local=node(revise,'form',null,'influence-reline');
      const read=lineForm(local,null,a);
      const save=node(local,'button','Lưu phiên bản '+(a.current_revision+1));save.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await sendRun(brief,a,save,()=>api(place+'/revisions','POST',{...read(),base_revision:a.current_revision,digest:a.digest}),'Đã lưu phiên bản '+(a.current_revision+1)+' của dòng thỏa thuận với '+name);
      };
      /* The contract goes drafted, then sent outside, then signed; signed only after the client approved the current revision. */
      if(a.contract==='drafted'){
        const send=node(actions,'button','Ghi đã gửi hợp đồng');send.type='button';
        send.addEventListener('click',()=>sendRun(brief,a,send,()=>api(place+'/contract','PUT',{contract:'sent_outside',expected_revision:a.current_revision}),'Đã ghi: hợp đồng với '+name+' đã gửi ra ngoài'));
      } else if(a.approval){
        const sign=node(actions,'button','Ghi đã ký');sign.type='button';
        sign.addEventListener('click',()=>sendRun(brief,a,sign,()=>api(place+'/contract','PUT',{contract:'signed',expected_revision:a.current_revision}),'Đã ghi: hợp đồng với '+name+' đã ký'));
      }
    } else if(role==='client_viewer' && a.contract!=='signed' && !a.approval){
      /* The contact approves by the revision and the digest they read, after saying so. */
      const local=node(block,'form',null,'influence-agreement-approve');
      const wrapper=node(local,'label',null), box=node(wrapper,'input');box.type='checkbox';box.required=true;
      node(wrapper,'span','Tôi đã đọc phiên bản '+a.current_revision+' của dòng thỏa thuận với '+name+' như trên');
      const button=node(local,'button','Ghi duyệt');button.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await sendRun(brief,a,button,()=>api(place+'/approvals','POST',{revision:a.current_revision,digest:a.digest}),'Đã ghi duyệt phiên bản '+a.current_revision+' của dòng thỏa thuận với '+name);
      };
    }
  }

  /* The fourth block of the execution panel (AD-60, part four): the event tasks of the brief. Whether a task is overdue is computed
     by the server at the time of reading; a task is finished once and then takes no change. The page has no list of the staff of the
     tenant, so the staff member in charge is chosen among the people this brief already names, or is named by their code. */
  function people(brief,...groups) {
    const ids=new Set([user]);
    for(const rows of groups)for(const row of rows)ids.add(row.author_id);
    for(const t of plans.get(brief.id) || [])ids.add(t.assignee_id);
    return [...ids].filter(Boolean);
  }
  const crewName=id=>id===user ? 'Tôi' : 'mã '+(id || '').slice(0,8);

  function inCharge(parent,ids) {
    /* A select among the people the brief names, or the code of another staff member; the code is needed only when that is chosen. */
    const pick=choose(parent,'Người phụ trách',[...ids.map(id=>[id,crewName(id)]),['other','Nhân viên khác (nhập mã)']]);
    const wrapper=node(parent,'label','Mã nhân viên'), code=node(wrapper,'input');code.type='text';code.maxLength=36;code.required=false;code.pattern='[0-9a-fA-F-]{36}';
    pick.addEventListener('change',()=>{code.required=pick.value==='other';});
    return ()=>pick.value==='other' ? code.value.trim() : pick.value;
  }

  function addTask(parent,brief,ids) {
    const local=node(parent,'form',null,'influence-task-add');
    const title=input(local,'Tên việc','text');title.maxLength=160;
    const due=input(local,'Hạn','datetime-local');
    const read=inCharge(local,ids);
    const button=node(local,'button','Thêm việc');button.type='submit';
    node(parent,'p','Ô «Mã nhân viên» chỉ cần điền khi chọn «Nhân viên khác».','influence-draft-meta');
    let request='';
    local.oninput=()=>{if(!request)request=crypto.randomUUID();};
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      /* The deadline is written in the time zone of the browser and sent with its offset from UTC. */
      const body={title:title.value.trim(),deadline:new Date(due.value).toISOString().replace('Z','+00:00'),assignee_id:read(),request_key:request || crypto.randomUUID()};
      /* The request key stays until the task is recorded, so sending the same form again does not make a second task. */
      if(await sendRun(brief,null,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/tasks','POST',body),'Đã thêm việc: '+body.title)){
        request='';local.reset();
      }
    };
  }

  function taskCard(board,brief,t,ids) {
    const block=node(board,'article',null,'influence-task');block.dataset.id=t.id;block.dataset.status=t.status;block.dataset.overdue=String(t.overdue);
    const place=root()+'/'+encodeURIComponent(brief.id)+'/tasks/'+encodeURIComponent(t.id);
    const head=node(block,'h5',t.title+' · '+(t.status==='done' ? 'Đã hoàn thành' : 'Cần làm'+(t.overdue ? ' · quá hạn' : '')));head.tabIndex=-1;
    node(block,'p','Người phụ trách: '+crewName(t.assignee_id)+' · Hạn: '+when(t.deadline));
    if(t.status==='done')node(block,'p','Hoàn thành lúc '+when(t.done_at)+' bởi '+who(t.done_by));
    node(block,'p','Phiên bản: '+t.version+' · Lập lúc '+when(t.created_at)+' bởi '+who(t.author_id)+' · sửa lần cuối '+when(t.updated_at),'influence-draft-meta');
    if(mayWrite() && t.status!=='done'){
      const actions=node(block,'div',null,'influence-actions');
      /* The staff member in charge changes from the version the page read. */
      const swap=node(actions,'details',null,'influence-task-reassign');
      node(swap,'summary','Đổi người phụ trách');
      const local=node(swap,'form',null,'influence-reassign');
      const read=inCharge(local,ids);
      const save=node(local,'button','Lưu người phụ trách');save.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await sendRun(brief,t,save,()=>api(place+'/assignee','PUT',{assignee_id:read(),expected_version:t.version}),'Đã đổi người phụ trách của việc: '+t.title);
      };
      /* A task is finished once, from the version the page read. */
      const done=node(actions,'button','Ghi đã hoàn thành');done.type='button';
      done.addEventListener('click',()=>sendRun(brief,t,done,()=>api(place+'/done','PUT',{expected_version:t.version}),'Đã ghi hoàn thành việc: '+t.title));
    }
  }

  /* Part five (AD-60): the outcomes of the brief. A staff member declares what a post reached, about one prospect or one draft, with
     the source of the figures and its date; a declared outcome is reconciled once with the digest of its receipt. The digest of a
     receipt file chosen here is computed by the browser: the file is not sent, only its digest. The totals are the server's, computed
     when they are read. A declared outcome that was recorded wrong is withdrawn by staff with a reason (then declared again);
     a reconciled or a withdrawn outcome takes no change. */
  const subjectName=(id,found,written)=>{const p=found.find(p=>p.id===id);if(p)return 'Ứng viên: '+p.name;const d=written.find(d=>d.id===id);return d ? 'Bản thảo: '+d.title : 'mã '+(id || '').slice(0,8);};
  const day=value=>{const [y,m,d]=value.split('-');return d+'/'+m+'/'+y;};
  const amount=value=>new Intl.NumberFormat('vi-VN').format(value);
  const figures=t=>t.count+' kết quả · tiếp cận '+amount(t.reach)+', lượt xem '+amount(t.views)+', tương tác '+amount(t.interactions)+', chia sẻ lại '+amount(t.reposts);

  function addOutcome(parent,brief,found,written) {
    const local=node(parent,'form',null,'influence-outcome-add');
    const about=choose(local,'Về',[...found.map(p=>[p.id,'Ứng viên: '+p.name]),...written.map(d=>[d.id,'Bản thảo: '+d.title])]);
    const address=input(local,'Địa chỉ bài đăng','text');address.maxLength=240;
    const posted=input(local,'Ngày đăng','date');
    const numbers={};
    for(const [field,label] of [['reach','Tiếp cận'],['views','Lượt xem'],['interactions','Tương tác'],['reposts','Chia sẻ lại']]){
      const el=input(local,label,'number');el.min='0';el.max='1000000000000';el.step='1';numbers[field]=el;
    }
    const origin=input(local,'Nguồn số liệu','text');origin.maxLength=160;
    const dated=input(local,'Ngày của nguồn','date');
    const button=node(local,'button','Ghi kết quả đo');button.type='submit';
    node(parent,'p','Nguồn số liệu không được cũ hơn ngày đăng. Một kết quả đã khai sai thì rút lại rồi ghi kết quả mới; kết quả đã đối soát không rút lại được.','influence-draft-meta');
    let request='';
    local.oninput=()=>{if(!request)request=crypto.randomUUID();};
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      const id=about.value, prospect=found.some(p=>p.id===id);
      const body={post_address:address.value.trim(),posted_on:posted.value,reach:Number(numbers.reach.value),views:Number(numbers.views.value),interactions:Number(numbers.interactions.value),
        reposts:Number(numbers.reposts.value),source:origin.value.trim(),source_date:dated.value,request_key:request || crypto.randomUUID(),[prospect ? 'prospect_id' : 'draft_id']:id};
      /* The request key stays until the outcome is recorded, so sending the same form again does not make a second outcome. */
      if(await sendRun(brief,null,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/outcomes','POST',body),'Đã ghi kết quả đo: '+about.options[about.selectedIndex].text)){
        request='';local.reset();
      }
    };
  }

  function outcomeCard(ledger,brief,o,found,written) {
    const block=node(ledger,'article',null,'influence-outcome');block.dataset.id=o.id;block.dataset.status=o.status;
    const place=root()+'/'+encodeURIComponent(brief.id)+'/outcomes/'+encodeURIComponent(o.id), about=subjectName(o.prospect_id || o.draft_id,found,written);
    const head=node(block,'h5',about+' · '+(o.status==='reconciled' ? 'Đã đối soát' : o.status==='withdrawn' ? 'Đã rút lại' : 'Đã khai, chưa đối soát'));head.tabIndex=-1;
    node(block,'p','Bài đăng: '+o.post_address+' · Ngày đăng: '+day(o.posted_on));
    node(block,'p','Tiếp cận: '+amount(o.reach)+' · Lượt xem: '+amount(o.views)+' · Tương tác: '+amount(o.interactions)+' · Chia sẻ lại: '+amount(o.reposts));
    node(block,'p','Nguồn số liệu: '+o.source+' · Ngày của nguồn: '+day(o.source_date));
    if(o.status==='reconciled')node(block,'p','Đối soát lúc '+when(o.reconciled_at)+' bởi '+who(o.reconciled_by)+' · Mã biên lai: '+o.receipt_digest,'influence-draft-digest');
    if(o.status==='withdrawn')node(block,'p','Rút lại lúc '+when(o.withdrawn_at)+' bởi '+who(o.withdrawn_by)+' · Lý do: '+o.withdraw_reason,'influence-outcome-withdrawn');
    node(block,'p','Phiên bản: '+o.version+' · Ghi lúc '+when(o.created_at)+' bởi '+who(o.author_id)+' · sửa lần cuối '+when(o.updated_at),'influence-draft-meta');
    if(mayWrite() && o.status==='declared'){
      const actions=node(block,'div',null,'influence-actions');
      /* A declared outcome is reconciled once, from the version the page read, with the digest of its receipt. */
      const proof=node(actions,'details',null,'influence-outcome-reconcile');
      node(proof,'summary','Đối soát bằng biên lai');
      const local=node(proof,'form',null,'influence-reconcile');
      /* The file is read here and gives its digest; where the browser has no such API the digest is written by hand. */
      if(crypto.subtle){
        const wrapper=node(local,'label','Tệp biên lai'), file=node(wrapper,'input');file.type='file';file.required=false;
        file.addEventListener('change',async()=>{
          const picked=file.files[0];if(!picked)return;
          try{const hash=await crypto.subtle.digest('SHA-256',await picked.arrayBuffer());code.value=[...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,'0')).join('');}
          catch(e){notice.textContent='Không đọc được tệp biên lai: '+e.message;}
        });
      }
      const code=input(local,'Mã biên lai','text');code.maxLength=64;code.pattern='[0-9a-fA-F]{64}';code.spellcheck=false;
      const save=node(local,'button','Ghi đã đối soát');save.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await sendRun(brief,o,save,()=>api(place+'/receipt','PUT',{receipt_digest:code.value.trim().toLowerCase(),expected_version:o.version}),'Đã đối soát kết quả đo: '+about);
      };
      /* A declared outcome recorded wrong is never edited: staff withdraw it with a reason, from the version the page read, and
         declare the outcome again. A reconciled or a withdrawn outcome offers nothing here. */
      const undo=node(actions,'details',null,'influence-outcome-withdraw');
      node(undo,'summary','Rút lại kết quả đo');
      const take=node(undo,'form',null,'influence-withdraw');
      const reason=input(take,'Lý do rút lại','textarea');reason.maxLength=240;
      const pull=node(take,'button','Rút lại');pull.type='submit';
      take.onsubmit=async event=>{
        event.preventDefault();
        if(!take.reportValidity())return;
        await sendRun(brief,o,pull,()=>api(place+'/withdraw','PUT',{reason:reason.value.trim(),expected_version:o.version}),'Đã rút lại kết quả đo: '+about);
      };
    }
  }

  function scope(t,r,c,u,b) {
    if(t!==tenant || r!==role || u!==user){epoch++;rows=[];focus=null;notice.textContent='';list.replaceChildren();builtFor='';run.clear();papers.clear();deals.clear();plans.clear();marks.clear();opened.clear();runFocus=null;}
    tenant=t;role=r;user=u;clients=c || [];brands=b || [];
    section.hidden=!t;
    fresh.hidden=!mayWrite();
    if(!t)return;
    buildForm();
    load().catch(e=>{notice.textContent=refused(e);});
  }
  return {scope};
}
