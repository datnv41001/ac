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
  const managedSheets=new Map();
  function clear() {turn++;managedSheets.clear();board.replaceChildren();notice.textContent='';board.removeAttribute('aria-busy');}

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
  // A brand can change planners while every quarterly strategy stays the same.
  // Reopen the sheets against the new authority, leaving unrelated strategy drafts alone.
  function resetSheets(){
    for(const [host,row] of managedSheets){
      host.replaceChildren();
      salesTargets(host,row);
    }
  }
  function lostSales(){
    for(const box of board.querySelectorAll('.sales-targets,.sales-planner'))box.remove();
    managedSheets.clear();
    notice.textContent='Quyền Sales đã thay đổi. Tải lại chiến lược quý để kiểm tra quyền hiện tại.';
  }
  function memberCode(){
    const row=add(board,'div',null,'sales-person');
    add(row,'span','Mã thành viên của bạn');
    const code=add(row,'code',actor);
    const select=add(row,'button','Chọn mã để sao chép','secondary');select.type='button';
    select.onclick=()=>window.getSelection()?.selectAllChildren(code);
  }
  function salesPlanner(brand){
    const path=root(brand)+'/sales-planner';
    const mine=turn, box=add(board,'details',null,'sales-planner');
    const summary=add(box,'summary','Phân công trưởng Sales');
    const head=add(box,'div',null,'sales-head');
    const note=add(head,'p');note.setAttribute('role','status');
    const reload=add(head,'button','Đọc lại quyền','secondary');reload.type='button';
    const body=add(box,'div',null,'sales-body');
    const current=()=>mine===turn && box.isConnected;
    let busy=false, authority=null;
    async function mayReset(){
      for(const sheet of board.querySelectorAll('.sales-targets')){
        if(!await mayLeave({within:sheet}))return false;
      }
      return current();
    }
    box.ontoggle=()=>{if(box.open && !body.children.length)read();};
    reload.onclick=async()=>{if(!busy && await mayLeave({within:box}) && await mayReset())read();};

    async function read(payload){
      if(!current() || busy)return;
      busy=reload.disabled=body.inert=true;
      note.textContent=payload?'Đang cập nhật quyền…':'Đang kiểm tra phân công…';
      let saved=false, conflict=false;
      try{
        if(payload){
          try{
            await api(path,'POST',payload);
            saved=true;
          }catch(e){
            if(e.status!==409)throw e;
            conflict=true;
          }
          if(!current())return;
          resetSheets();
        }
        body.replaceChildren();
        delete box.dataset.revision;
        const data=await api(path);
        if(!current())return;
        // A second manager may have reassigned the role or a membership may have lapsed.
        const state=[data.revision,data.subject,data.effective].join('/');
        if(!payload && authority!==null && authority!==state)resetSheets();
        authority=state;
        draw(data);
        box.dataset.revision=data.revision;
        note.textContent=conflict?'Chưa thay đổi quyền. Kiểm tra lại phân công và thành viên hiện tại.':
          (saved?'Đã cập nhật quyền. ':'')+brand.name+' · Lần thay đổi '+data.revision;
      }catch(e){
        if(!current())return;
        if([401,403,404].includes(e.status)){lostSales();return;}
        if(saved)note.textContent='Đã cập nhật quyền. Chọn Đọc lại quyền để kiểm tra.';
        else if(e.status===422)note.textContent='Kiểm tra mã thành viên trước khi phân công.';
        else note.textContent=payload?'Chưa rõ kết quả. Đọc lại quyền trước khi thay đổi tiếp.':
          'Chưa đọc được phân công. Kiểm tra kết nối rồi thử lại.';
      }finally{
        busy=reload.disabled=body.inert=false;
        if(current() && box.open && document.activeElement===document.body)summary.focus();
      }
    }
    function draw(data){
      const title=m=>(m.role==='viewer'?'Người xem':'Biên tập viên')+' · '+m.id;
      const member=data.members.find(m=>m.id===data.subject);
      add(body,'strong',!data.subject?'Chưa giao quyền lập chỉ tiêu':
        (data.effective?'Đang phụ trách · ':'Quyền hết hiệu lực · ')+(member?title(member):data.subject),'sales-holder');
      add(body,'p','Mỗi thương hiệu có một trưởng Sales. Người này được xem doanh nghiệp theo nguồn và đề xuất chỉ tiêu. Quản trị viên duyệt riêng.');
      if(data.subject)add(body,'p','Bàn giao hoặc thu hồi sẽ dừng các đề xuất chưa duyệt của người này. Chỉ tiêu đã duyệt vẫn có hiệu lực nếu nguồn còn hợp lệ.');
      let last, key;
      async function change(subject){
        if(busy || !await mayReset())return;
        if(!body.contains(identity) || !current())return;
        if(last!==subject){last=subject;key=crypto.randomUUID();}
        read({key,expected_revision:data.revision,subject});
      }
      const eligible=data.members.filter(m=>!data.effective || m.id!==data.subject);
      const identity=add(body,'div');
      if(eligible.length){
        const form=add(identity,'form');
        const select=add(add(form,'label','Người nhận quyền'),'select');select.required=true;
        select.add(new Option('Chọn thành viên nội bộ',''));
        for(const member of eligible)select.add(new Option(title(member),member.id));
        const check='Đối chiếu với mã thành viên trong mục Chiến lược quý của người nhận.';
        const hint=add(form,'small',check);hint.setAttribute('role','status');
        const apply=add(form,'button',data.effective?'Bàn giao quyền':'Giao quyền');apply.type='submit';apply.disabled=true;
        select.onchange=()=>{
          apply.disabled=!select.value;
          hint.textContent=select.value?'Mã người nhận · '+select.value:check;
        };
        form.onsubmit=e=>{e.preventDefault();if(select.value)change(select.value);};
      }else add(identity,'p','Chưa có người xem hoặc biên tập viên khác đủ điều kiện nhận quyền.');
      if(data.subject){
        const stop=add(body,'details',null,'sales-revoke');
        add(stop,'summary','Thu hồi quyền');
        add(stop,'p','Dừng quyền lập chỉ tiêu của '+data.subject+' tại '+brand.name+' ngay khi xác nhận.');
        const button=add(stop,'button','Xác nhận thu hồi','secondary');button.type='button';
        button.onclick=()=>change(null);
      }
      if(data.history.length){
        const history=add(body,'details',null,'sales-grants');
        add(history,'summary','Lịch sử phân công · '+data.history.length+' lần');
        const list=add(history,'ul');
        const format=new Intl.DateTimeFormat('vi-VN',{dateStyle:'short',timeStyle:'short',timeZone:'Asia/Ho_Chi_Minh'});
        for(const item of data.history){
          const line=add(list,'li');
          add(line,'strong','Lần '+item.revision+' · '+(item.subject?'Giao cho '+item.subject:'Thu hồi'));
          add(line,'small',format.format(new Date(item.at))+' · Giờ Việt Nam');
        }
      }
    }
  }

  // Each approved strategy owns its target sheet. Refreshing it must not replace a separate quarterly draft.
  function salesTargets(parent,strategy,grantId=null){
    const path=root(brands.find(item=>item.id===chosen))+'/'+encodeURIComponent(strategy.id)+'/sales-targets';
    const mine=turn, box=add(parent,'details',null,'sales-targets');
    const summary=add(box,'summary','Phân bổ mục tiêu Sales');
    const header=add(box,'div',null,'sales-head');
    const info=add(header,'p');info.setAttribute('role','status');
    const reload=add(header,'button','Đọc lại phân bổ','secondary');reload.type='button';
    const body=add(box,'div',null,'sales-body');
    let busy=false;
    const current=()=>turn===mine && box.isConnected;
    const vnd=n=>number(n)+' VND';
    box.ontoggle=async()=>{
      if(!box.open || busy)return;
      if(!body.querySelector('form') || await mayLeave({within:box}))refresh();
    };
    reload.onclick=async()=>{if(await mayLeave({within:box}))refresh();};

    async function refresh(write,payload){
      if(!current() || busy)return;
      const restore=box.contains(document.activeElement);
      busy=reload.disabled=body.inert=true;
      info.textContent=write?'Đang ghi nhận…':'Đang đọc chỉ tiêu…';
      let conflict=false, saved=false;
      try{
        if(write){
          try{
            await api(write,'POST',payload);
            saved=true;
          }catch(e){
            if(e.status!==409)throw e;
            conflict=true;
          }
          if(!current())return;
        }
        // Never keep the old company names on screen after a source or role change.
        body.replaceChildren();
        delete box.dataset.revision;
        const data=await api(path);
        if(!current())return;
        // A new grant to the same person must never authenticate an old form.
        if(grantId && data.grant_id!==grantId){lostSales();return;}
        draw(data);
        box.dataset.revision=data.revision;
        info.textContent=conflict?'Chưa lưu. Kiểm tra lại nguồn, quyền và phiên bản vừa cập nhật.':
          (saved?'Đã ghi nhận. ':'')+title(data.quarter)+' · Bản chiến lược '+strategy.revision;
      }catch(e){
        if(!current())return;
        if([401,403,404].includes(e.status)){
          if(grantId){lostSales();return;}
          body.replaceChildren();delete box.dataset.revision;
          info.textContent='Không còn quyền xem phân bổ này. Tải lại chiến lược quý.';
        }else if(saved){
          info.textContent='Đã ghi nhận. Chọn Đọc lại phân bổ để xem kết quả.';
        }else if(e.status===422){
          info.textContent='Kiểm tra đội, khu vực, doanh nghiệp, chỉ tiêu và giả định năng lực. Không ghi thông tin liên hệ.';
        }else{
          info.textContent=write?'Chưa rõ kết quả. Thử lại với cùng nội dung để kiểm tra.':
            'Chưa đọc được phân bổ. Kiểm tra kết nối rồi thử lại.';
        }
      }finally{
        busy=reload.disabled=body.inert=false;
        if(current() && restore && box.open && document.activeElement===document.body)summary.focus();
      }
    }

    const territoryKey=(team,region)=>JSON.stringify([team,region].map(
      name=>name.normalize('NFKC').trim().replace(/\s+/g,' ').toLocaleLowerCase('vi').replaceAll('ß','ss').replaceAll('ς','σ')));
    const horizon='Ước tính đủ 3 tháng với nhân sự riêng cho từng đội và khu vực. Đây là giả định lập kế hoạch, chưa phải doanh thu thực tế.';
    function comparison(capacity,shortfall,surplus){
      if(capacity==null)return 'Chưa ước tính năng lực';
      const gap=shortfall>0?'Thiếu '+vnd(shortfall):surplus>0?'Dư '+vnd(surplus):'Vừa đủ chỉ tiêu';
      return 'Ước tính '+vnd(capacity)+' · '+gap;
    }
    function reviewCapacity(section,review){
      if(!review)return;
      const box=add(section,'div',null,'capacity-review');
      add(box,'strong','Năng lực bán hàng theo địa bàn');
      add(box,'p',review.shortfall_vnd==null?
        'Chưa tính được tổng thiếu. Còn '+review.missing_count+' địa bàn chưa có giả định.':
        'Tổng thiếu '+vnd(review.shortfall_vnd)+' · Không bù trừ giữa các địa bàn.','capacity-total');
      add(box,'small',horizon);
      const rows=add(box,'div',null,'capacity-grid');
      for(const area of review.territories){
        const item=add(rows,'div',null,'capacity-area');
        add(item,'strong',area.team+' · '+area.region);
        add(item,'p','Chỉ tiêu '+vnd(area.assigned_vnd));
        const a=area.assumptions;
        if(a)add(item,'small',number(a.staff)+' người × '+number(a.monthly_opportunities)+' cơ hội đủ điều kiện/người/tháng × 3 tháng × '+
          number(a.win_percent)+'% thắng × '+vnd(a.average_vnd)+'/đơn');
        const result=add(item,'p',comparison(area.capacity_vnd,area.shortfall_vnd,area.surplus_vnd),'capacity-result');
        result.classList.toggle('capacity-short',area.shortfall_vnd>0);
      }
      if(review.territories.some(t=>t.shortfall_vnd>0)){
        add(box,'p','Kiểm tra nguồn cơ hội và nhân sự tại nơi thiếu trước khi chốt chỉ tiêu.');
      }
    }

    function capacityEditor(form,prior){
      const editor=add(form,'details',null,'sales-assumptions');
      const heading=add(editor,'summary','Ước tính năng lực bán hàng (tùy chọn)');
      add(editor,'p',horizon);
      add(editor,'p','Mỗi cặp đội và khu vực dùng chung một bộ giả định. Không tính một người ở nhiều nơi. Để trống cả bốn ô nếu chưa có căn cứ.');
      add(editor,'small','Dùng số nguyên. Tối đa 10.000 người và 10.000 cơ hội mỗi người mỗi tháng. Nhân số người, số cơ hội, 3 tháng, tỷ lệ thắng và giá trị đơn rồi làm tròn xuống đến đồng.');
      const host=add(editor,'div',null,'capacity-fields');
      const active=new Map(), saved=new Map();
      // Use the server's allocation labels, even if the submitted assumption used a spelling variant.
      for(const a of prior?.capacity_review?.territories||[]){
        if(a.assumptions)saved.set(territoryKey(a.team,a.region),a.assumptions);
      }
      const limit=9000000000000000;
      const fields=[
        ['staff','Số người bán',0,10000],
        ['monthly_opportunities','Cơ hội đủ điều kiện/người/tháng',0,10000],
        ['win_percent','Tỷ lệ thắng dự kiến (%)',0,100],
        ['average_vnd','Giá trị đơn trung bình (VND)',1,limit]
      ];
      function create(key){
        const group=add(host,'fieldset',null,'capacity-inputs');
        const legend=add(group,'legend'), values=saved.get(key);
        const controls=fields.map(([name,label,min,max])=>{
          const input=field(group,label,'number',values?.[name],false);
          input.defaultValue=input.value;
          input.min=min;input.max=max;input.step='1';
          return [name,input];
        });
        const result=add(group,'p',null,'capacity-result');result.setAttribute('role','status');
        return {group,legend,controls,result};
      }
      return lines=>{
        const areas=new Map(), capacity=[];
        for(const line of lines){
          const team=line.team.value.trim(), region=line.region.value.trim();
          if(!team || !region)continue;
          const key=territoryKey(team,region);
          if(!areas.has(key))areas.set(key,{team,region,target:0});
          const area=areas.get(key), amount=line.amount.valueAsNumber;
          area.target+=Number.isSafeInteger(amount) && amount>0?amount:NaN;
        }
        // Preserve a draft if a spelling edit is undone. Never transfer it to a new territory.
        for(const [key,row] of active){
          if(areas.has(key))continue;
          // The unsaved guard forgets detached controls, even if the old territory is restored.
          if(row.controls.some(([,i])=>i.value!==i.defaultValue || i.validity.badInput))form.dataset.studioDirty='true';
          if(row.controls.some(([,input])=>input.value))saved.set(key,Object.fromEntries(row.controls.map(([k,i])=>[k,i.value])));
          else saved.delete(key);
          row.group.remove();active.delete(key);
        }
        editor.hidden=!areas.size;
        let error='', total=0n, position=0;
        for(const [key,{team,region,target}] of areas){
          if(!active.has(key))active.set(key,create(key));
          const {group,legend,controls,result}=active.get(key);
          if(host.children[position]!==group)host.insertBefore(group,host.children[position]);
          position++;
          const name=team+' · '+region;
          const caption=name+(Number.isSafeInteger(target)?' · Chỉ tiêu '+vnd(target):'');
          if(legend.textContent!==caption)legend.textContent=caption;
          const started=controls.some(([,i])=>i.value!=='' || i.validity.badInput);
          let text='Chưa ước tính năng lực', short=false;
          if(started){
            if(controls.some(([,i])=>!i.validity.valid || !/^\d+$/.test(i.value) || !Number.isSafeInteger(i.valueAsNumber))){
              text='Nhập đủ 4 số nguyên hợp lệ. Tỷ lệ thắng từ 0 đến 100%, giá trị đơn từ 1 VND.';
              error ||= name+' · '+text;
            }else{
              const a=Object.fromEntries(controls.map(([k,i])=>[k,i.valueAsNumber]));
              capacity.push({team,region,...a});
              // Round once, after multiplication. Intermediate products may exceed Number precision.
              const estimate=3n*BigInt(a.staff)*BigInt(a.monthly_opportunities)*BigInt(a.win_percent)*BigInt(a.average_vnd)/100n;
              total+=estimate;
              if(total>BigInt(limit)){
                text='Tổng ước tính vượt '+vnd(limit)+'. Kiểm tra lại các giả định.';
                error ||= text;
              }else if(Number.isSafeInteger(target)){
                const n=Number(estimate);
                text=comparison(n,target-n,n-target);short=n<target;
              }else text='Nhập đủ chỉ tiêu để đối chiếu.';
            }
          }
          if(result.textContent!==text)result.textContent=text;
          result.classList.toggle('capacity-short',short);
        }
        const title='Ước tính năng lực bán hàng (tùy chọn) · '+capacity.length+'/'+areas.size+' địa bàn';
        if(heading.textContent!==title)heading.textContent=title;
        return {capacity,error};
      };
    }

    function draw(data){
      const newest=data.history[0], effective=data.current;
      const blocked=data.blocked || !data.profiles.length;
      box.dataset.state=blocked?'blocked':'ready';
      if(grantId)add(body,'p','Bạn được giao lập chỉ tiêu cho thương hiệu này. Đề xuất cần quản trị viên duyệt.','sales-holder');
      if(data.target_vnd!=null)add(body,'strong','Mục tiêu doanh thu · '+vnd(data.target_vnd),'sales-goal');
      if(data.more_profiles && !data.blocked)add(body,'small','Danh sách gồm hồ sơ đủ điều kiện trong 100 sản phẩm đầu và các hồ sơ đã phân bổ.');
      if(data.blocked)add(body,'p',data.blocked,'engine-error');
      else if(!data.profiles.length){
        add(body,'p','Chưa có doanh nghiệp đủ căn cứ. Kiểm tra nguồn trong chân dung khách hàng đã duyệt. '+
          'Phần xác định người mua cần dẫn quan sát có trích đoạn theo mẫu “Doanh nghiệp: Công ty Mẫu”.','engine-error');
      }
      function show(host,row,cls,label){
        const section=add(host,'section',null,cls);section.dataset.revision=row.revision;
        add(section,'h5',label+' · Bản '+row.revision);
        if(data.blocked || row.status==='blocked'){
          add(section,'p','Nguồn hoặc quyền lập chỉ tiêu đã thay đổi. Đã ẩn thông tin doanh nghiệp.');
          return;
        }
        const pending=row.status==='proposed';
        add(section,'p',(pending?'Dự kiến giao ':'Đã phân bổ ')+vnd(row.assigned_vnd)+' · Chưa giao '+vnd(row.unallocated_vnd));
        const profile=data.profiles.find(p=>p.id===row.profile_id);
        if(profile)add(section,'small',profile.name+' · '+profile.product);
        if(row.status==='approved'){
          const groups=add(section,'div',null,'sales-splits');
          for(const [title,totals] of [['Theo đội',row.by_team],['Theo khu vực',row.by_region]]){
            if(!totals)continue;
            const group=add(groups,'div');
            add(group,'strong',title);
            const counts=add(group,'dl');
            for(const [label,n] of Object.entries(totals)){
              const item=add(counts,'div');
              add(item,'dt',label);
              add(item,'dd',vnd(n));
            }
          }
        }
        const prior=new Map((pending && effective ? effective.allocations : []).map(a=>[a.observation_id,a]));
        const list=add(section,'ul');
        for(const line of row.allocations){
          const entry=add(list,'li');
          add(entry,'strong',line.account||'Chưa xác minh doanh nghiệp');
          add(entry,'span',line.team+' · '+line.region+' · '+vnd(line.amount_vnd));
          if(pending && effective){
            const old=prior.get(line.observation_id);
            if(!old)add(entry,'small','Thêm từ nguồn mới');
            else if(old.team!==line.team || old.region!==line.region || old.amount_vnd!==line.amount_vnd){
              add(entry,'small','Trước đó · '+old.team+' · '+old.region+' · '+vnd(old.amount_vnd),'sales-change');
            }
            prior.delete(line.observation_id);
          }
          const source=profile?.accounts.find(a=>a.observation_id===line.observation_id);
          if(source && line.account)add(entry,'small','Căn cứ · '+source.locator+' · '+line.observation_id.slice(0,8));
        }
        reviewCapacity(section,row.capacity_review);
        if(pending){
          for(const old of prior.values())add(section,'p','Bỏ khỏi bản mới · '+old.account+' · '+vnd(old.amount_vnd));
          if(!grantId && row.can_approve){
            const button=add(section,'button','Duyệt phân bổ bản '+row.revision);
            const payload={key:crypto.randomUUID(),expected_revision:row.revision,expected_digest:row.digest};
            button.type='button';
            button.onclick=async()=>{if(await mayLeave({within:box}))refresh(path+'/approval',payload);};
          }else if(!grantId)add(section,'small','Cần quản trị viên khác duyệt đúng bản này.');
        }
      }
      if(effective)show(body,effective,'sales-current','Đang áp dụng');
      else if(!blocked)add(body,'p','Chưa có phân bổ được duyệt.');
      if(newest?.status==='proposed')show(body,newest,'sales-proposed','Chờ duyệt');
      if(!blocked){
        const prior=newest?.status==='proposed'?newest:effective;
        edit(data,prior);
      }
      if(grantId)return;
      const older=data.history.filter(row=>row.revision!==effective?.revision && row.status!=='proposed');
      if(older.length){
        const history=add(body,'details',null,'sales-history');
        add(history,'summary','Lịch sử phân bổ · '+older.length+' bản');
        for(const row of older)show(history,row,'sales-previous',row.status==='blocked'?'Tạm dừng':'Đã thay thế');
      }
    }

    function edit(data,prior){
      const group=add(body,'details',null,'sales-edit');group.open=!prior;
      add(group,'summary',prior?'Lập bản phân bổ mới':'Giao chỉ tiêu theo doanh nghiệp');
      const form=add(group,'form');
      add(form,'small','Mỗi bản thay toàn bộ danh sách sau khi được duyệt. Chỉ dùng dữ liệu thử, không ghi thông tin liên hệ.');
      const profile=add(add(form,'label','Chân dung khách hàng đã duyệt'),'select');
      for(const p of data.profiles)profile.add(new Option(p.name+' · '+p.product,p.id));
      if(prior)profile.value=prior.profile_id;
      if(profile.selectedIndex<0)profile.selectedIndex=0;
      const selected=()=>data.profiles[profile.selectedIndex];
      const rows=add(form,'div',null,'sales-lines'), lines=[];
      const more=add(form,'button','Thêm chỉ tiêu','secondary');more.type='button';
      const estimates=capacityEditor(form,prior);
      const balance=add(form,'p',null,'sales-balance');balance.setAttribute('role','status');
      const save=add(form,'button','Lưu phân bổ để duyệt');save.type='submit';
      function choices(line,id){
        line.account.replaceChildren(new Option('Chọn doanh nghiệp',''));
        for(const a of selected().accounts)line.account.add(new Option(a.account+' · '+a.locator,a.observation_id));
        line.account.value=id||'';
        if(line.account.selectedIndex<0)line.account.selectedIndex=0;
      }
      function totals(){
        let sum=0, invalid=false;
        const accounts=new Set();
        for(const line of lines){
          if(line.account.value){
            const id=selected().accounts[line.account.selectedIndex-1].account.normalize('NFKC').trim().replace(/\s+/g,' ').toLocaleLowerCase('vi');
            accounts.add(id);
          }
          const n=line.amount.valueAsNumber;
          if(!line.amount.value)continue;
          if(!Number.isSafeInteger(n) || n<=0){invalid=true;break;}
          sum+=n;
        }
        const over=sum>data.target_vnd, duplicate=accounts.size<lines.filter(line=>line.account.value).length;
        const {error}=estimates(lines);
        save.disabled=invalid || over || duplicate || !!error;
        balance.classList.toggle('engine-error',save.disabled);
        balance.textContent=invalid?'Chỉ nhập số tiền nguyên dương.':over?'Vượt mục tiêu doanh thu. Giảm chỉ tiêu trước khi lưu.':
          duplicate?'Mỗi doanh nghiệp chỉ nhận một chỉ tiêu.':error || 'Dự kiến giao '+vnd(sum)+' · Còn lại '+vnd(data.target_vnd-sum);
      }
      function append(row){
        const item=add(rows,'fieldset',null,'sales-line');
        const legend=add(item,'legend');
        const team=field(item,'Đội Sales','text',row?.team), region=field(item,'Khu vực','text',row?.region);
        team.maxLength=region.maxLength=64;
        const account=add(add(item,'label','Doanh nghiệp'),'select');account.required=true;
        const amount=field(item,'Chỉ tiêu (VND)','number',row?.amount_vnd);
        amount.min='1';amount.max=data.target_vnd;amount.step='1';
        const remove=add(item,'button','Bỏ dòng','secondary');remove.type='button';
        const line={item,legend,team,region,account,amount,remove};
        lines.push(line);choices(line,row?.observation_id);
        remove.onclick=()=>{
          const i=lines.indexOf(line);lines.splice(i,1);item.remove();
          form.dataset.studioDirty='true';
          update();lines[Math.min(i,lines.length-1)].team.focus();
        };
      }
      function update(){
        lines.forEach((line,i)=>{
          line.legend.textContent='Chỉ tiêu '+(i+1);
          line.remove.hidden=lines.length===1;
          line.remove.setAttribute('aria-label','Bỏ dòng '+(i+1));
        });
        more.hidden=lines.length>=30;totals();
      }
      for(const row of prior?.allocations||[null])append(row);
      update();
      more.onclick=()=>{append();update();lines.at(-1).team.focus();};
      profile.onchange=()=>{for(const line of lines)choices(line);totals();};
      form.oninput=e=>{if(e.target!==profile)totals();};
      let signature, key;
      form.onsubmit=e=>{
        e.preventDefault();
        if(busy || save.disabled || !form.reportValidity())return;
        const p=selected();
        const payload={expected_revision:data.revision,strategy_digest:strategy.digest,profile_id:p.id,
          profile_digest:p.digest,basis_digest:p.basis_digest,allocations:lines.map(line=>({
            team:line.team.value.trim(),region:line.region.value.trim(),observation_id:line.account.value,amount_vnd:line.amount.valueAsNumber
          }))};
        const {capacity,error}=estimates(lines);
        if(error){totals();return;}
        if(capacity.length)payload.capacity=capacity;
        if(grantId)payload.grant_id=grantId;
        const next=JSON.stringify(payload);
        if(next!==signature){key=crypto.randomUUID();signature=next;}
        refresh(path,{...payload,key});
      };
    }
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
    if(row.approval && seen.can_approve){
      const host=add(box,'div');
      managedSheets.set(host,row);
      salesTargets(host,row);
    }else if(row.status==='approved' && seen.sales_grant_id){
      salesTargets(box,row,seen.sales_grant_id);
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
      if(seen.can_approve)salesPlanner(brand);
      else if(actor && ['viewer','editor'].includes(role))memberCode();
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
  function scope(nextTenant,nextRole,campaignRows,brandRows,user,manualRefresh=false) {
    const kept=nextTenant===tenant && nextRole===role && user===actor && brandRows.some(row=>row.id===chosen);
    if(!kept){clear();chosen='';planners.clear();}
    tenant=nextTenant;role=nextRole;actor=user;campaigns=campaignRows;brands=brandRows;
    panel.hidden=!tenant || role==='client_viewer' || !brands.length;
    picker.replaceChildren(new Option('Chọn thương hiệu',''),...brands.map(row=>new Option(row.name,row.id)));picker.value=chosen;
    if(panel.hidden)return;
    // An explicit workspace reload already checked unsaved edits. Recheck the grant even with an open form.
    if(kept){if(manualRefresh || !board.querySelector('details[open]>form'))load();}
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
