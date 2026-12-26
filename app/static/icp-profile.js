/* The customer profile of one product: explanations beside each other with the age of every source, and the decision after a source fell.
   Follows the brand chosen in the business profile, like knowledge-watch.js. Typed text lives in `typed` and `edit`, so that a refresh, an
   error or a new observation never clears it. Text from people is written with textContent only. */
function createIcpProfile(api, workspace) {
  const by=id=>document.getElementById(id);
  const root=by('icp-profile'), picker=by('icp-product'), board=by('icp-board'), notice=by('icp-status'), again=by('icp-reload'), context=by('knowledge-context');
  const aspects={who:'Họ là ai',situation:'Khi nào họ cần mua',need:'Họ muốn đạt điều gì',barrier:'Điều gì khiến họ ngại',alternative:'Họ đang dùng cách nào khác',channel:'Họ tìm hiểu ở đâu'};
  const fallen={withdrawn:'Nguồn đã bị thu hồi',disputed:'Nguồn đang có tranh chấp',superseded:'Nguồn đã có bản thay thế',expired:'Nguồn đã hết hạn'};
  const ages={current:'Còn mới',stale:'Đã cũ, nên kiểm tra lại',undated:'Không rõ ngày quan sát'};
  const messages=[['Somebody saved a newer','Có người vừa lưu bản mới hơn. Bấm «Tải lại» để xem, nội dung bạn đang gõ vẫn còn.'],
    ['A second person','Cần một người khác quyết định trên bản bạn viết.'],['This revision is already','Bản này đã được duyệt. Bấm «Tải lại» để xem.'],
    ['Nothing to decide','Đã có người quyết định. Bấm «Tải lại» để xem.'],['Another source fell','Vừa có thêm nguồn mất hiệu lực. Bấm «Tải lại» rồi quyết định.'],
    ['A cited source','Một nguồn được chọn không còn hiệu lực. Bấm «Tải lại» rồi chọn nguồn khác.'],
    ['Only a currently approved','Nguồn này không còn hiệu lực. Bấm «Tải lại» rồi chọn nguồn khác.'],
    ['The product or a cited','Sản phẩm hoặc một nguồn không còn hiệu lực. Hãy soạn bản mới.'],['The product changed','Sản phẩm vừa thay đổi. Bấm «Tải lại» rồi thử lại.'],
    ['The observation is dated after','Ngày quan sát phải trước ngày lưu tài liệu.'],['There is a newer revision','Đã có bản mới hơn. Bấm «Tải lại» để xem.']];
  let turn=0, key='', loaded='', reading=null, desk=null, edit=null, brand='', away=false;
  const typed=new Map();
  const add=(parent,tag,text,cls)=>{const node=document.createElement(tag);if(text!=null)node.textContent=text;if(cls)node.className=cls;parent.append(node);return node;};
  const chip=(parent,text,tone)=>{const node=add(parent,'span',text,'state-chip');if(tone)node.dataset.tone=tone;return node;};
  const day=value=>new Date(value).toLocaleDateString('vi-VN');
  const ago=days=>days===0?'trong 24 giờ qua':days+' ngày trước';
  const names={none:'chưa có',draft:'chờ duyệt',approved:'đã duyệt'};
  // An answer on its way redraws the board: what is typed into the old forms meanwhile would go nowhere.
  const wait=on=>{board.inert=on;if(on)board.setAttribute('aria-busy','true');else board.removeAttribute('aria-busy');};
  const mark=()=>{const dirty=typed.size>0 || edit?.changed;if(dirty)root.dataset.studioDirty='true';else delete root.dataset.studioDirty;return dirty;};
  const leave=()=>!mark() || window.confirm('Phần chân dung khách hàng còn nội dung chưa lưu. Bỏ nội dung đó?');
  function say(error) {
    const known=messages.find(([start])=>String(error.message).includes(start));
    if(known)return known[1];
    if([401,403,404].includes(error.status))return 'Bạn không có quyền làm việc này, hoặc mục này không còn.';
    if(error.status===422)return 'Nội dung chưa hợp lệ. Kiểm tra lại các ô đã nhập.';
    if(error.status===409)return 'Dữ liệu vừa thay đổi. Bấm «Tải lại» rồi thử lại.';
    return error.status===429 || error.reference ? error.message : 'Chưa kết nối được máy chủ. Nội dung bạn gõ vẫn còn, hãy thử lại.';
  }
  function forget() {typed.clear();edit=null;mark();}
  function clear() {turn++;reading?.abort();reading=null;loaded='';desk=null;forget();picker.replaceChildren();board.replaceChildren();notice.textContent='';wait(false);}
  // One key for one content: a second press after a lost answer never writes twice.
  function sender(button,path,build,done) {
    let sent,signature;
    return async()=>{
      if(button.disabled)return;
      button.parentElement.querySelector('.icp-error')?.remove();
      const mine=turn;let payload;
      const fail=text=>{const node=add(button.parentElement,'p',text,'icp-error');node.setAttribute('role','alert');};
      try{payload=build();}catch(error){return fail(error.message);}
      const next=JSON.stringify(payload);
      if(next!==signature){sent=crypto.randomUUID();signature=next;}
      button.disabled=true;wait(true);notice.textContent='Đang lưu…';
      try{
        await api(brand+path,'POST',{...payload,key:sent});
        if(mine!==turn)return;
        done?.();mark();
        if(await load())notice.textContent='Đã lưu.';
        notice.focus();
      }catch(error){if(mine===turn){wait(false);notice.textContent='';fail(say(error));button.disabled=false;button.focus();}}
    };
  }
  function kept(input,name,start='') {
    const event=input.type==='checkbox'||input.options?'change':'input', prop=input.type==='checkbox'?'checked':'value';
    input[prop]=typed.has(name)?typed.get(name):start;
    input.addEventListener(event,()=>{if(input[prop]===start)typed.delete(name);else typed.set(name,input[prop]);mark();});
    return input;
  }
  function field(parent,label,tag='textarea',type) {
    const input=add(add(parent,'label',label),tag);
    if(type)input.type=type;
    if(tag==='textarea'){input.rows=2;input.maxLength=1800;}
    return input;
  }
  function button(parent,text,run,cls='secondary') {const node=add(parent,'button',text,cls);node.type='button';if(run)node.onclick=run;return node;}
  function observation(list,row) {
    const item=add(list,'li');
    add(item,'q',row.excerpt);
    add(item,'small',row.source.document+' · '+row.source.publisher+' · '+row.source.locator);
    add(item,'small',(row.observed_at ? 'Quan sát '+ago(row.age_days)+' ('+day(row.observed_at)+')' : 'Tài liệu không ghi ngày quan sát')+' · Tài liệu lưu '+ago(row.source.filed_days));
    if(row.source.state!=='approved')chip(item,fallen[row.source.state]||'Nguồn không còn hiệu lực','attention');
    else chip(item,ages[row.date_state],row.date_state==='current'?'':'attention');
  }
  function decision(card,profile,p,n,line) {
    if(!desk.may_decide || profile.own){add(card,'p',profile.own?'Cần một người duyệt khác quyết định, vì bạn viết bản này.':'Chờ người duyệt quyết định.');return;}
    const name=[profile.id,p,n].join('/'), box=add(card,'div',null,'icp-decision'), reason=field(box,'Lý do quyết định');kept(reason,name);
    for(const [choice,label] of [['drop','Bỏ cách giải thích này'],['assumption','Giữ như giả định']]){
      const node=button(box,label);
      node.onclick=sender(node,'/icp/'+profile.id+'/decisions',()=>{
        if(!reason.value.trim())throw new Error('Hãy ghi lý do quyết định.');
        return {expected_digest:profile.digest,part:p,explanation:n,basis:line.basis,choice,reason:reason.value};
      },()=>typed.delete(name));
    }
  }
  function show(profile,title) {
    const box=add(board,'article',null,'icp-profile-card'), head=add(box,'h3',title+': '+profile.name);
    head.append(' ');chip(head,'Bản '+profile.revision+(profile.state==='approved'?', đã duyệt':', chờ duyệt'),profile.state==='approved'?'':'attention');
    if(profile.change_note)add(box,'p','Thay đổi: '+profile.change_note);
    for(const question of profile.closed_questions)add(box,'p','Bản này không còn câu hỏi đã nêu ở bản trước: '+question);
    if(profile.product.state!=='approved')add(box,'p','Sản phẩm đã thay đổi hoặc không còn hiệu lực. Chiến lược chưa được dùng bản này, hãy soạn bản mới.','icp-warning');
    profile.parts.forEach((part,p)=>{
      const block=add(box,'section');add(block,'h4',aspects[part.aspect]);
      if(part.contested)add(block,'p','Có '+part.explanations.length+' cách giải thích trái nhau.');
      if(part.withheld)add(block,'p',profile.state==='approved'?'Phần này mất nguồn. Chiến lược chưa được dùng phần này cho tới khi có người quyết định.':'Phần này mất nguồn nên bản nháp chưa duyệt được. Hãy soạn bản mới.','icp-warning');
      const grid=add(block,'div',null,'icp-side');
      part.explanations.forEach((line,n)=>{
        const card=add(grid,'div',null,'icp-explanation');add(card,'strong',line.statement);
        if(line.use==='dropped')chip(card,'Đã bỏ, không dùng nữa','attention');
        if(line.use==='assumption')chip(card,'Chỉ là giả định, nguồn đã mất','attention');
        const list=add(card,'ul');for(const row of line.observations)observation(list,row);
        if(line.decision)add(card,'p','Quyết định ngày '+day(line.decision.at)+': '+line.decision.reason);
        if(line.awaiting_decision)decision(card,profile,p,n,line);
      });
      if(part.open_question)add(block,'p','Câu hỏi còn mở: '+part.open_question,'icp-question');
    });
    if(profile.state==='approved')return;
    if(profile.own || !desk.may_decide)add(box,'p','Cần một người duyệt khác xem và duyệt bản này.');
    else if(!profile.parts.some(part=>part.withheld) && profile.product.state==='approved'){
      const node=button(box,'Duyệt bản '+profile.revision,null,'');node.onclick=sender(node,'/icp/'+profile.id+'/approval',()=>({expected_digest:profile.digest}));
    }
  }
  function drawer(name,title) {
    const box=add(board,'details');add(box,'summary',title);box.dataset.name=name;return box;
  }
  function observing() {
    const box=drawer('observe','Ghi lại một điều thấy trong nguồn'), form=add(box,'form');
    if(!desk.evidence.length){add(form,'p','Chưa có nguồn đã duyệt nào nói về sản phẩm này. Hãy thêm và duyệt nguồn trong Hồ sơ doanh nghiệp trước.');return;}
    const source=field(form,'Đoạn trong nguồn','select');
    source.add(new Option('Chọn đoạn…',''));
    for(const row of desk.evidence)source.add(new Option(row.document+' · '+row.locator+': '+row.excerpt.slice(0,90),row.source_revision+'/'+row.locator));
    kept(source,'source');
    const text=add(form,'p',null,'icp-excerpt'), chosen=()=>desk.evidence.find(row=>row.source_revision+'/'+row.locator===source.value);
    const preview=()=>{const row=chosen();text.textContent=row?'“'+row.excerpt+'” · '+row.publisher+', tài liệu lưu '+ago(row.filed_days):'Trích đoạn được chép nguyên văn từ nguồn.';};
    source.addEventListener('change',preview);preview();
    const when=kept(field(form,'Ngày quan sát','input','date'),'when');
    const unknown=add(form,'label',null,'icp-check'), box2=add(unknown,'input');box2.type='checkbox';unknown.append('Tài liệu không ghi ngày quan sát');kept(box2,'unknown',false);
    const sync=()=>{when.disabled=box2.checked;};box2.addEventListener('change',sync);sync();
    const fresh=field(form,'Coi là còn mới trong bao nhiêu ngày','input','number');fresh.min=1;fresh.max=730;kept(fresh,'fresh','90');
    const save=button(form,'Lưu điều đã thấy',null,'');
    const run=sender(save,'/market/observations',()=>{
      const row=chosen();
      if(!row)throw new Error('Hãy chọn một đoạn trong nguồn.');
      if(!box2.checked && !when.value)throw new Error('Hãy chọn ngày quan sát, hoặc đánh dấu là tài liệu không ghi ngày.');
      if(!fresh.checkValidity() || !fresh.value)throw new Error('Số ngày phải là số nguyên từ 1 đến 730.');
      return {source_revision:row.source_revision,source_digest:row.source_digest,locator:row.locator,
        observed_at:box2.checked?null:new Date(when.value+'T00:00').toISOString(),fresh_days:Number(fresh.value)};
    },()=>{for(const name of ['source','when','unknown','fresh'])typed.delete(name);});
    save.onclick=run;form.addEventListener('submit',event=>{event.preventDefault();run();});
  }
  const blank=()=>({statement:'',observations:[]}), section=()=>({aspect:'who',open_question:'',explanations:[blank()]});
  const usable=()=>{
    const all=new Map(desk.observations.map(row=>[row.id,row]));
    for(const part of [desk.current,desk.draft].flatMap(profile=>profile?.parts||[]))for(const line of part.explanations)for(const row of line.observations)all.set(row.id,row);
    return [...all.values()].filter(row=>row.source.state==='approved');
  };
  function start() {
    const last=desk.draft||desk.current, open=new Set(usable().map(row=>row.id));
    edit={changed:false,revision:desk.history[0]?.revision||0,name:last?.name||'',note:'',parts:last?last.parts.map(part=>({aspect:part.aspect,open_question:part.open_question||'',
      explanations:part.explanations.filter(line=>line.use!=='dropped').map(line=>({statement:line.statement,observations:line.observations.map(row=>row.id).filter(id=>open.has(id))}))}))
      .filter(part=>part.explanations.length):[section()]};
    if(!edit.parts.length)edit.parts=[section()];
  }
  function composing() {
    const box=drawer('write',desk.history.length?'Soạn bản mới':'Soạn chân dung khách hàng'), rows=usable();
    if(!rows.length && !edit?.changed){add(box,'p','Hãy ghi lại ít nhất một điều thấy trong nguồn trước.');return;}
    if(!edit?.changed)start();
    const form=add(box,'form');
    const bind=(input,target,name)=>{input.value=target[name];input.addEventListener(input.options?'change':'input',()=>{target[name]=input.value;edit.changed=true;mark();});return input;};
    const redraw=change=>{change();edit.changed=true;mark();const was=form.parentElement;draw();board.querySelector('[data-name=write]').open=was.open;board.querySelector('[data-name=write] summary').focus();};
    const name=bind(field(form,'Tên nhóm khách hàng','input','text'),edit,'name');name.maxLength=160;
    edit.parts.forEach((part,p)=>{
      const block=add(form,'fieldset');add(block,'legend','Phần '+(p+1));
      const aspect=field(block,'Nói về điều gì','select');for(const [id,label] of Object.entries(aspects))aspect.add(new Option(label,id));bind(aspect,part,'aspect');
      const grid=add(block,'div',null,'icp-side');
      part.explanations.forEach((line,n)=>{
        const card=add(grid,'div',null,'icp-explanation');
        bind(field(card,part.explanations.length>1?'Cách giải thích '+(n+1):'Điều rút ra'),line,'statement');
        const group=add(card,'div');group.setAttribute('role','group');group.setAttribute('aria-label','Dựa vào');add(group,'p','Dựa vào:');
        for(const row of rows){
          const label=add(group,'label',null,'icp-check'), box=add(label,'input');box.type='checkbox';box.checked=line.observations.includes(row.id);
          label.append(row.excerpt+' ('+row.source.document+', '+(row.age_days===null?'không rõ ngày':ago(row.age_days))+')');
          box.addEventListener('change',()=>{line.observations=line.observations.filter(id=>id!==row.id);if(box.checked)line.observations.push(row.id);edit.changed=true;mark();});
        }
        if(part.explanations.length>1)button(card,'Bỏ cách giải thích này',()=>redraw(()=>part.explanations.splice(n,1)));
      });
      if(part.explanations.length>1 || part.open_question)bind(field(block,'Câu hỏi còn mở (cần biết thêm gì để phân biệt?)'),part,'open_question');
      if(part.explanations.length<4)button(block,'Thêm cách giải thích trái ngược',()=>redraw(()=>part.explanations.push(blank())));
      if(edit.parts.length>1)button(block,'Bỏ phần '+(p+1),()=>redraw(()=>edit.parts.splice(p,1)));
    });
    if(edit.parts.length<12)button(form,'Thêm phần',()=>redraw(()=>edit.parts.push(section())));
    if(edit.revision)bind(field(form,'Thay đổi gì so với bản trước'),edit,'note');
    const save=button(form,'Lưu bản nháp để duyệt',null,'');
    save.onclick=sender(save,'/icp',()=>{
      const open=new Set(rows.map(row=>row.id));
      if(!edit.name.trim())throw new Error('Hãy đặt tên nhóm khách hàng.');
      const parts=edit.parts.map((part,p)=>{
        const explanations=part.explanations.map(line=>({statement:line.statement,observations:line.observations.filter(id=>open.has(id))}));
        if(explanations.some(line=>!line.statement.trim() || !line.observations.length))throw new Error('Phần '+(p+1)+': mỗi điều rút ra cần nội dung và ít nhất một điều đã thấy trong nguồn.');
        if(explanations.some(line=>line.observations.length>8))throw new Error('Phần '+(p+1)+': chọn nhiều nhất 8 điều đã thấy cho mỗi cách giải thích.');
        if(explanations.length>1 && !part.open_question.trim())throw new Error('Phần '+(p+1)+': hai cách giải thích trái nhau cần một câu hỏi còn mở.');
        return {aspect:part.aspect,open_question:part.open_question.trim()||null,explanations};
      });
      if(edit.revision && !edit.note.trim())throw new Error('Hãy ghi thay đổi gì so với bản trước.');
      return {product:desk.product.id,product_digest:desk.product.digest,expected_revision:edit.revision,name:edit.name,parts,change_note:edit.note.trim()||null};
    },()=>{edit=null;});
    form.addEventListener('submit',event=>event.preventDefault());
    if(edit.changed && edit.revision!==(desk.history[0]?.revision||0)){
      add(form,'p','Có người vừa lưu bản mới hơn bản bạn đang sửa. Xem bản đó ở trên trước khi lưu.','icp-warning');
      button(form,'Tôi đã xem, tiếp tục từ bản mới',()=>redraw(()=>{edit.revision=desk.history[0].revision;}));
    }
  }
  function draw() {
    const open=new Set([...board.querySelectorAll('details[open]')].map(node=>node.dataset.name));
    board.replaceChildren();
    if(desk.current)show(desk.current,'Đang dùng');
    if(desk.draft)show(desk.draft,'Bản nháp');
    if(!desk.history.length)add(board,'p','Sản phẩm này chưa có chân dung khách hàng.');
    if(desk.may_write){observing();composing();}
    if(desk.more)add(board,'p','Danh sách nguồn dài hơn số mục đang hiện, chỉ hiện các mục mới nhất.');
    if(desk.history.length>1){
      const list=add(drawer('history','Các bản đã lưu ('+desk.history.length+')'),'ul');
      for(const row of desk.history)add(list,'li','Bản '+row.revision+' · '+day(row.recorded_at)+' · '+(row.approved?'đã duyệt':'chưa duyệt')+(row.change_note?' · '+row.change_note:''));
    }
    for(const node of board.querySelectorAll('details'))node.open=open.has(node.dataset.name);
  }
  async function load() {
    const mine=++turn, subject=picker.value;
    reading?.abort();reading=new AbortController();
    if(!subject){board.replaceChildren();notice.textContent='';wait(false);return false;}
    wait(true);notice.textContent='Đang tải…';
    try{
      const seen=await api(brand+'/icp/products/'+encodeURIComponent(subject),'GET',null,false,reading.signal);
      if(mine!==turn)return false;
      desk=seen;draw();notice.textContent='';
      picker.selectedOptions[0].textContent=desk.product.name+' · '+names[desk.current?'approved':desk.draft?'draft':'none'];
      return true;
    }catch(error){
      if(mine===turn){notice.textContent=say(error);if([401,403,404].includes(error.status)){forget();board.replaceChildren();}}
      return false;
    }finally{if(mine===turn)wait(false);}
  }
  async function begin() {
    const was=picker.value;
    if(loaded!==key)clear();
    loaded=key;
    const mine=++turn;
    reading?.abort();reading=new AbortController();wait(true);notice.textContent='Đang tải…';
    try{
      const seen=await api(brand+'/icp','GET',null,false,reading.signal);
      if(mine!==turn)return;
      picker.replaceChildren(new Option('Chọn sản phẩm',''),...seen.products.map(row=>new Option(row.name+' · '+names[row.state],row.subject)));
      picker.value=was;if(picker.selectedIndex<0)picker.value='';
      if(!was && seen.products.length===1)picker.selectedIndex=1;
      if(picker.value!==was)forget();
      picker.dataset.shown=picker.value;
      if(picker.value)await load();
      else{board.replaceChildren();wait(false);notice.textContent=seen.products.length?'Chọn một sản phẩm để xem.':'Chưa có sản phẩm hoặc dịch vụ nào đã duyệt. Hãy thêm trong «Danh mục, điều khoản và mục tiêu».';}
    }catch(error){if(mine===turn){wait(false);loaded='';notice.textContent=say(error);}}
  }
  function follow() {
    const at={...workspace(),client:by('knowledge-client')?.value||'',brand:by('knowledge-brand')?.value||''};
    key=at.tenant && at.client && at.brand && at.role!=='client_viewer' ? [at.tenant,at.client,at.brand,at.role].join('/') : '';
    root.hidden=!key;
    if(loaded && key!==loaded)clear();
    if(root.classList.contains('screen-off')){away=true;return;}
    if(!key || key===loaded && !away)return;
    away=false;  // back on this screen: a source may have fallen meanwhile
    brand='/api/tenants/'+encodeURIComponent(at.tenant)+'/clients/'+encodeURIComponent(at.client)+'/brands/'+encodeURIComponent(at.brand);
    begin();
  }
  picker.addEventListener('change',()=>{
    if(!leave()){picker.value=picker.dataset.shown||'';return;}
    forget();desk=null;board.replaceChildren();picker.dataset.shown=picker.value;load();
  });
  again.addEventListener('click',()=>{if(key)begin();});
  // Before the business profile changes the brand: typed text here is asked about as well.
  context.addEventListener('change',event=>{
    if(!loaded || leave())return;
    const [,client,shown]=loaded.split('/');
    event.stopPropagation();event.target.value=event.target.id==='knowledge-client'?client:shown;
  },true);
  document.addEventListener('amc-open-brand',event=>{
    if(loaded && event.detail && event.detail!==loaded.split('/')[2] && !leave())event.stopImmediatePropagation();
  },true);
  new MutationObserver(follow).observe(context,{childList:true});
  new MutationObserver(follow).observe(root,{attributes:true,attributeFilter:['class']});
}
