/* The quarter strategy of a brand (WF-04), and what a campaign plan takes from it: the strategy it serves and the state of its primary KPI.
   planApi wraps the calls of the campaign control room, so the plan form gains one choice without a second plan editor. */
function createQuarterStrategy(api, mayLeave) {
  const by=id=>document.getElementById(id);
  const panel=by('quarter-strategy'), picker=by('quarter-brand'), board=by('quarter-board'), notice=by('quarter-notice'), again=by('quarter-reload');
  const states={proposed:'Chờ duyệt',approved:'Đã duyệt',superseded:'Đã thay thế'};
  const parts={name:'tên',unit:'đơn vị',formula:'cách tính',baseline:'mốc ban đầu',baseline_source:'nguồn của mốc ban đầu',source:'nguồn của mốc ban đầu',target:'mục tiêu',due:'ngày đạt'};
  const levels=[['low','Thấp'],['base','Vừa'],['high','Cao']];
  const messages=[
    ['The strategy of this quarter has a newer revision','Quý này đã có bản mới hơn. Chép lại phần bạn viết, bấm Tải lại rồi sửa trên bản mới.'],
    ['Approve the current proposed revision','Bản này vừa đổi hoặc đã được duyệt. Bấm Tải lại để đọc bản hiện tại.'],
    ['Another approver must approve','Cần một người duyệt khác duyệt chiến lược bạn viết.'],
    ['The date of the primary KPI','Ngày đạt của KPI chính phải là một ngày sắp tới, nằm trong quý của chiến lược.'],
    ['The customer profile changed','Nhóm khách hàng đã đổi sau khi viết. Hãy viết bản kế tiếp với nhóm khách hàng hiện tại.'],
    ['Revision lacks current approved authority','Nhóm khách hàng không còn được duyệt. Hãy viết bản kế tiếp và chọn lại nhóm khách hàng.'],
    ['The customer profile of this quarter strategy','Nhóm khách hàng của chiến lược quý này đã đổi. Viết và duyệt bản kế tiếp của chiến lược trước.'],
    ['The quarter of this strategy is over','Quý của chiến lược này đã qua. Lưu một đề xuất mới và chọn chiến lược của quý này hoặc quý tới.'],
    ['The quarter strategy is not the approved one','Chiến lược quý mà kế hoạch này gắn vào đã được thay. Lưu một đề xuất mới và chọn chiến lược đang được duyệt.'],
  ];
  const known=text=>messages.find(([start])=>String(text).startsWith(start))?.[1];
  const number=value=>Number(value).toLocaleString('vi-VN',{maximumFractionDigits:6}), money=value=>number(value)+' ₫';
  const day=value=>value.split('-').reverse().join('/'), title=quarter=>'Quý '+quarter.slice(-1)+' năm '+quarter.slice(0,4);
  const who=id=>id===actor?'bạn':'mã '+id.slice(0,8);
  const lacking=list=>'Còn thiếu: '+list.map(part=>parts[part]).join(', ')+'.';
  let tenant='', actor='', role='', campaigns=[], brands=[], chosen='', turn=0;
  const planners=new Map(); // campaign -> the waiting and the active plan last read by the control room

  function add(parent,tag,text,cls) {
    const node=document.createElement(tag);
    if(text!=null)node.textContent=text;
    if(cls)node.className=cls;
    parent.append(node);return node;
  }
  function field(form,label,type,value,required=true) {
    const input=add(add(form,'label',label),type==='textarea'?'textarea':'input');
    if(type!=='textarea')input.type=type;
    if(type==='number')input.step='any';
    input.value=value??'';input.required=required;
    input.maxLength=type==='textarea'?1800:160;
    return input;
  }
  const root=brand=>'/api/tenants/'+encodeURIComponent(tenant)+'/clients/'+encodeURIComponent(brand.client_id)+'/brands/'+encodeURIComponent(brand.id)+'/quarter-strategies';
  function clear() {turn++;board.replaceChildren();notice.textContent='';board.removeAttribute('aria-busy');}

  // One id per intent: the same content sent again after a lost answer is recognised by the server.
  function sender(button,path,build) {
    let key, signature;
    return async event=>{
      event.preventDefault();if(button.disabled)return;
      const mine=turn, host=button.parentElement;
      host.querySelector('.engine-error')?.remove();
      button.disabled=true;
      try{
        const payload=build(), next=JSON.stringify(payload);
        if(next!==signature){key=crypto.randomUUID();signature=next;}
        await api(path,'POST',{...payload,key});
        if(mine===turn && await load()){notice.textContent='Đã ghi nhận.';notice.focus();}
      }catch(error){
        if(mine!==turn)return;
        add(host,'small',known(error.message)||error.message,'engine-error').setAttribute('role','alert');
        button.disabled=false;button.focus();
      }
    };
  }

  function quarters(today) {
    let [year,month]=today.split('-').map(Number), quarter=Math.ceil(month/3);
    return Array.from({length:5},()=>{const id=year+'-Q'+quarter;if(++quarter>4){quarter=1;year++;}return id;});
  }
  function editor(parent,seen,old) {
    const taken=new Set(seen.strategies.map(row=>row.quarter)), free=quarters(seen.today).filter(id=>!taken.has(id));
    if(!old && !free.length)return;
    const box=add(parent,'details');
    add(box,'summary',old?'Viết bản kế tiếp':'Viết chiến lược cho một quý');
    const form=add(box,'form');
    let quarter=null;
    if(!old){quarter=add(add(form,'label','Quý'),'select');for(const id of free)quarter.add(new Option(title(id),id));}
    const goal=field(form,'Mục tiêu của quý','textarea',old?.goal);
    const audience=add(add(form,'label','Nhóm khách hàng đã duyệt (nếu có)'),'select');
    audience.add(new Option('Chưa chọn',''));
    for(const row of seen.audiences)audience.add(new Option(row.name,row.id));
    audience.value=old?.audience?.id||'';if(audience.selectedIndex<0)audience.value='';
    const name=field(form,'Phương án được chọn','text',old?.chosen.name), reason=field(form,'Vì sao chọn','textarea',old?.chosen.reason);
    const others=add(form,'fieldset'), options=[];
    add(others,'legend','Phương án không chọn');
    const more=document.createElement('button');more.type='button';more.className='secondary';more.textContent='Thêm phương án không chọn';
    function option(value) {
      const first=!options.length;
      options.push([field(others,'Phương án','text',value?.name,first),field(others,'Vì sao không chọn','textarea',value?.why_not,first)]);
      others.append(more);more.hidden=options.length>=5;
    }
    for(const value of old?.rejected||[null])option(value);
    more.onclick=()=>{option();options.at(-1)[0].focus();};
    const money=add(form,'fieldset'), budget={};
    add(money,'legend','Ngân sách của quý theo ba mức (VND)');
    for(const [level,label] of levels){
      const amount=field(money,'Mức '+label.toLowerCase(),'number',old?.budget[level].amount_vnd);amount.step=1;amount.min=0;
      budget[level]=[amount,field(money,'Làm được gì ở mức '+label.toLowerCase(),'text',old?.budget[level].buys)];
    }
    const kpi=add(form,'fieldset'), was=old?.primary_kpi||{};
    add(kpi,'legend','KPI chính (chỉ một)');
    add(kpi,'small','Có thể lưu khi còn thiếu. Chiến lược chỉ được duyệt khi đủ các ô này.');
    const inputs={name:field(kpi,'Tên KPI','text',was.name,false),unit:field(kpi,'Đơn vị','text',was.unit,false),formula:field(kpi,'Cách tính','textarea',was.formula,false),
      baseline:field(kpi,'Mốc ban đầu','number',was.baseline,false),baseline_source:field(kpi,'Mốc ban đầu lấy từ đâu','text',was.baseline_source,false),
      target:field(kpi,'Mục tiêu','number',was.target,false),due:field(kpi,'Ngày đạt mục tiêu','date',was.due,false)};
    // The date lies inside the quarter; the approval checks it again.
    function limit() {
      const [year,part]=(old?.quarter||quarter.value).split('-Q').map(Number), end=new Date(Date.UTC(year,part*3,0)).toISOString().slice(0,10);
      const first=year+'-'+String(part*3-2).padStart(2,'0')+'-01';
      inputs.due.min=first>seen.today?first:seen.today;inputs.due.max=end;
    }
    quarter?.addEventListener('change',limit);limit();
    const button=add(form,'button',old?'Lưu bản '+(old.revision+1)+' để duyệt':'Lưu để duyệt');button.type='submit';
    form.addEventListener('submit',sender(button,root(brands.find(row=>row.id===chosen)),()=>{
      const [low,base,high]=levels.map(([level])=>budget[level][0].valueAsNumber), written=options.filter(pair=>pair.some(input=>input.value.trim()));
      if(!(low < base && base < high))throw Error('Ba mức ngân sách phải tăng dần: mức thấp nhỏ hơn mức vừa, mức vừa nhỏ hơn mức cao.');
      if(!written.length || written.some(pair=>pair.some(input=>!input.value.trim())))throw Error('Mỗi phương án không chọn cần có tên và lý do. Cần ít nhất một phương án.');
      const names=[name,...written.map(([what])=>what)].map(input=>input.value.trim().replace(/\s+/g,' ').toLowerCase());
      if(new Set(names).size<names.length)throw Error('Mỗi phương án cần một tên riêng, khác với phương án được chọn.');
      return {quarter:old?.quarter||quarter.value,expected_revision:old?.revision||0,goal:goal.value,audience:audience.value||null,chosen:{name:name.value,reason:reason.value},
        rejected:written.map(([what,why])=>({name:what.value,why_not:why.value})),
        budget:Object.fromEntries(levels.map(([level])=>[level,{amount_vnd:budget[level][0].valueAsNumber,buys:budget[level][1].value}])),
        primary_kpi:Object.fromEntries(Object.entries(inputs).map(([part,input])=>[part,input.value.trim()||null]))};
    }));
  }
  function facts(parent,rows) {
    const list=add(parent,'dl',null,'engine-facts');
    for(const [term,value] of rows){add(list,'dt',term);add(list,'dd',value);}
  }
  function card(parent,row,seen,newest) {
    const box=add(parent,'article',null,'engine-preview');
    add(box,'h4',title(row.quarter)+' · bản '+row.revision);
    add(box,'span',states[row.status],'state-chip');
    add(box,'p',row.goal);
    if(row.audience)add(box,'p','Khách hàng: '+row.audience.name);
    if(!row.audience_holds)add(box,'p','Nhóm khách hàng này đã đổi hoặc không còn được duyệt. Viết bản kế tiếp và chọn lại nhóm khách hàng.');
    add(box,'p','Chọn: '+row.chosen.name+'. Vì: '+row.chosen.reason);
    const list=add(box,'ul');
    for(const option of row.rejected)add(list,'li','Không chọn: '+option.name+'. Vì: '+option.why_not);
    add(box,'strong','Ngân sách của quý');
    facts(box,levels.map(([level,label])=>['Mức '+label.toLowerCase(),money(row.budget[level].amount_vnd)+' · '+row.budget[level].buys]));
    const kpi=row.primary_kpi, unit=kpi.unit?' '+kpi.unit:'', none='Chưa có';
    add(box,'strong','KPI chính: '+(kpi.name||'chưa đặt tên'));
    facts(box,[['Mốc ban đầu',kpi.baseline===null?none:number(kpi.baseline)+unit+(kpi.baseline_source?' · '+kpi.baseline_source:'')],
      ['Mục tiêu',kpi.target===null?none:number(kpi.target)+unit],['Cách tính',kpi.formula||none],['Ngày đạt',kpi.due?day(kpi.due):none]]);
    add(box,'small','Người viết: '+who(row.author)+(row.approval?' · Người duyệt: '+who(row.approval.actor):'')+' · mã đối chiếu '+row.digest.slice(0,12));
    if(row.status==='proposed'){
      if(row.missing_kpi_parts.length)add(box,'p',lacking(row.missing_kpi_parts)+' Viết bản kế tiếp cho đủ KPI chính rồi mới duyệt được.');
      else if(row.audience_holds && row.author===actor)add(box,'p','Cần một người duyệt khác duyệt chiến lược bạn viết.');
      else if(row.audience_holds && !seen.can_approve)add(box,'p','Đang chờ quản trị viên duyệt.');
      else if(row.audience_holds){
        const place=add(box,'div'), button=add(place,'button','Duyệt '+title(row.quarter).toLowerCase()+', bản '+row.revision);button.type='button';
        button.addEventListener('click',sender(button,root(brands.find(item=>item.id===chosen))+'/'+encodeURIComponent(row.id)+'/approval',
          ()=>({expected_revision:row.revision,expected_digest:row.digest})));
      }
    }
    if(newest && seen.can_write)editor(box,seen,row);
  }
  async function load() {
    const brand=brands.find(row=>row.id===chosen);
    clear();if(!brand)return false;
    const mine=turn;
    board.setAttribute('aria-busy','true');notice.textContent='Đang tải…';
    try{
      const seen=await api(root(brand));
      if(mine!==turn)return false;
      notice.textContent='';board.removeAttribute('aria-busy');
      const current=seen.strategies.filter(row=>row.status!=='superseded'), old=seen.strategies.filter(row=>row.status==='superseded'), first=new Set();
      if(!current.length)add(board,'p','Thương hiệu này chưa có chiến lược quý nào.');
      for(const row of current){card(board,row,seen,!first.has(row.quarter));first.add(row.quarter);}
      if(seen.can_write)editor(board,seen,null);
      offer(brand.id,seen);
      if(old.length){const box=add(board,'details');add(box,'summary','Các bản cũ ('+old.length+')');for(const row of old)card(box,row,seen,false);}
      return true;
    }catch(error){
      if(mine!==turn)return false;
      board.removeAttribute('aria-busy');
      notice.textContent=[401,403,404].includes(error.status)?'Bạn không còn quyền xem mục này.':error.status===429?error.message:'Chưa tải được dữ liệu. Kiểm tra kết nối rồi bấm Tải lại.';
      return false;
    }
  }
  const mine=['input','select','textarea'].map(tag=>tag+':not(#quarter-strategy *)').join(',');
  async function open(id) {
    if(!await mayLeave({keeps:mine})){picker.value=chosen;return;}
    chosen=picker.value=id;load();
  }
  picker.addEventListener('change',()=>open(picker.value));
  again.addEventListener('click',()=>open(chosen));
  function scope(nextTenant,nextRole,campaignRows,brandRows,user) {
    const kept=nextTenant===tenant && nextRole===role && user===actor && brandRows.some(row=>row.id===chosen);
    if(!kept){clear();chosen='';planners.clear();}
    tenant=nextTenant;role=nextRole;actor=user;campaigns=campaignRows;brands=brandRows;
    panel.hidden=!tenant || role==='client_viewer' || !brands.length;
    picker.replaceChildren(new Option('Chọn thương hiệu',''),...brands.map(row=>new Option(row.name,row.id)));picker.value=chosen;
    if(panel.hidden)return;
    // A refresh reads again, unless somebody has a form open here.
    if(kept){if(!board.querySelector('details[open]>form'))load();}
    else if(brands.length===1){chosen=picker.value=brands[0].id;load();}
  }

  // The plan form of the control room: which approved strategy the plan serves, and what the KPI of the waiting plan still lacks.
  const engine=by('engine-dashboard');
  const planForm=()=>by('engine-approved-outcomes')?.closest('form');
  const planBrand=cid=>brands.find(row=>row.id===campaigns.find(item=>item.id===cid)?.brand_id);
  // Fills the choice with what is approved now and keeps the picked quarter, also when its strategy has a newer approved revision.
  function offer(brandId,seen,quarter) {
    const select=by('quarter-plan-strategy');
    if(!select || planBrand(by('engine-select').value)?.id!==brandId)return;
    const picked=quarter||select.selectedOptions[0]?.dataset.quarter, running=quarters(seen.today)[0];
    select.replaceChildren(new Option('Không gắn chiến lược quý',''));
    for(const row of seen.strategies.filter(item=>item.status==='approved' && item.audience_holds && item.quarter>=running)){
      const on=row.quarter===picked, option=new Option(title(row.quarter)+' · bản '+row.revision+' · '+row.primary_kpi.name,JSON.stringify({id:row.id,digest:row.digest}),on,on);
      option.dataset.quarter=row.quarter;select.add(option);
    }
  }
  async function choice(form,planner,cid) {
    const select=document.createElement('select'), label=document.createElement('label'), first=new Option('Không gắn chiến lược quý','');
    label.append('Chiến lược quý mà kế hoạch này phục vụ',select);select.id='quarter-plan-strategy';select.add(first);
    form.insertBefore(label,form.querySelector('button[type=submit]'));
    const brand=planBrand(cid);
    if(!brand)return;
    try{offer(brand.id,await api(root(brand)),(planner.proposed||planner.active)?.quarter_strategy?.quarter);
    }catch{first.textContent='Chưa tải được chiến lược quý. Tải lại trạng thái để thử lại.';}
  }
  function describe(plan) {
    const kpi=plan.primary_kpi, rows=[];
    if(kpi){
      const value=part=>kpi[part]==null?'chưa có':number(kpi[part])+' '+kpi.unit;
      rows.push(['KPI chính',kpi.name+' · mốc ban đầu: '+value('baseline')+' · mục tiêu: '+value('target')+' · đo đến ngày '+kpi.due_day+' của kế hoạch']);
    }
    if(plan.quarter_strategy)rows.push(['Chiến lược quý',title(plan.quarter_strategy.quarter)+' · bản '+plan.quarter_strategy.revision]);
    return rows;
  }
  new MutationObserver(()=>{
    const cid=by('engine-select').value, planner=planners.get(cid), form=planForm(), list=engine.querySelector('.engine-facts');
    if(!planner)return;
    if(form && !by('quarter-plan-strategy'))choice(form,planner,cid);
    if(!list || list.dataset.quarter)return;
    list.dataset.quarter='shown';
    const {active,proposed}=planner, shown=active||proposed;
    if(shown)for(const [term,value] of describe(shown)){add(list,'dt',term);add(list,'dd',value);}
    const mark=proposed && [...engine.querySelectorAll('small')].find(node=>node.textContent.endsWith(proposed.digest));
    if(!mark)return;
    const box=document.createElement('div');box.id='quarter-plan-kpi';mark.before(box);
    facts(box,describe(proposed));
    const gaps=['baseline','target'].filter(part=>proposed.primary_kpi && proposed.primary_kpi[part]==null);
    if(gaps.length)add(box,'p',lacking(gaps)+' Kế hoạch chưa duyệt được. Mở Hồ sơ doanh nghiệp, mục «Danh mục, điều khoản và mục tiêu», bổ sung vào chỉ số này và duyệt nó, rồi chuẩn bị lại hồ sơ cho kế hoạch.','engine-error');
  }).observe(engine,{childList:true,subtree:true});
  async function planApi(path,method='GET',body=null,...rest) {
    const posted=method==='POST' && path.match(/\/engine\/plans(\/[^/]+\/approve)?$/);
    const strategy=posted && !posted[1] && by('quarter-plan-strategy')?.value;
    try{
      const answer=await api(path,method,strategy?{...body,quarter_strategy:JSON.parse(strategy)}:body,...rest);
      if(method==='GET' && path.endsWith('/engine/planner'))planners.set(decodeURIComponent(path.split('/').at(-3)),{active:answer.active,proposed:answer.proposed});
      return answer;
    }catch(error){
      if(posted){
        const gaps=error.message.match(/^The primary KPI(?: «(.*)»)? of this campaign plan is incomplete: (.*)$/);
        const text=gaps?'KPI chính'+(gaps[1]?' «'+gaps[1]+'»':'')+' của kế hoạch chưa đủ. '+lacking(['baseline','baseline_source','target']
          .filter(part=>gaps[2].split(', ').includes({baseline:'no baseline',baseline_source:'no source of the baseline',target:'no target'}[part]))):known(error.message);
        if(text)error.message=text;
      }
      throw error;
    }
  }
  return {scope,planApi};
}
