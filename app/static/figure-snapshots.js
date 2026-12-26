/* Figures a person imports as CSV for the chosen brand: check the file, answer what it leaves open, save exactly the reading that was shown.
   Any change after the check takes the save button away. The business profile owns the choice of the brand; this section follows it. */
function createFigureSnapshots(api, workspace) {
  const by=id=>document.getElementById(id);
  const root=by('figures'), board=by('figures-board'), notice=by('figures-status');
  const fields={day:'Ngày',campaign:'Chiến dịch',ad_group:'Nhóm quảng cáo',ad:'Quảng cáo',page:'Trang',query:'Cụm từ tìm kiếm',country:'Quốc gia',device:'Thiết bị',
    channel:'Nguồn truy cập',event_id:'Mã sự kiện',label:'Tên phân loại khác',impressions:'Lượt hiển thị',clicks:'Lượt nhấp',sessions:'Phiên truy cập',
    citations:'Lượt AI trích dẫn',conversions:'Lượt chuyển đổi',cost:'Chi phí',revenue:'Doanh thu nền tảng ghi nhận',users:'Người dùng',reach:'Số người tiếp cận',
    position:'Vị trí trung bình',cited_pages:'Số trang được trích dẫn trung bình',currency:'Loại tiền'};
  const reasons={total_line:'dòng tổng, không cộng lần hai',cells:'số ô không khớp dòng tiêu đề',other_currency:'khác loại tiền đã khai',damaged_id:'mã đã bị phần mềm bảng tính làm tròn',
    no_name:'thiếu tên',bad_day:'ngày không đọc được',outside_period:'ngày nằm ngoài kỳ đã khai',repeats_line:'trùng ngày và tên với một dòng ở trên; nếu là số liệu khác, hãy chọn thêm cột phân biệt hai dòng',bad_number:'số không đọc được',
    negative:'số âm',too_large:'số quá lớn',fraction:'số lẻ ở mục phải là số nguyên'};
  const stated={from_day:'Ngày đầu',to_day:'Ngày cuối',time_zone:'Múi giờ',currency:'Loại tiền',retrieved_at:'Lúc tải tệp',breakdown:'Cách chia dòng',left_out:'Số dòng bỏ ra'};
  const kinds={missing_in_file:'Có sự kiện, tệp không có dòng',missing_in_events:'Có dòng trong tệp, không có sự kiện',amount:'Số tiền khác nhau',currency:'Loại tiền khác nhau',
    time_zone:'Lệch ngày do múi giờ (tệp ghi theo giờ UTC)',day:'Khác ngày',campaign:'Khác chiến dịch'};
  const refusals=[['larger than','Tệp quá lớn (tối đa 1 MB). Hãy xuất kỳ ngắn hơn và nhập từng phần.'],['more than','Tệp có quá nhiều dòng hoặc cột (tối đa 5.000 dòng, 60 cột). Hãy xuất kỳ ngắn hơn và nhập từng phần.'],
    ['ZIP or Excel','Đây là tệp ZIP hoặc Excel. Hãy giải nén, hoặc lưu bảng tính thành CSV rồi chọn lại.'],['not UTF-8','Không đọc được chữ trong tệp. Hãy lưu lại dưới dạng «CSV UTF-8».'],
    ['names people','Tệp có cột thông tin cá nhân (email, điện thoại hoặc họ tên). Hãy xoá cột đó trước khi nhập.'],['quotation','Tệp có dấu ngoặc kép chưa đóng. Hãy xuất lại tệp.'],
    ['in the future','Lúc tải tệp không thể ở tương lai.'],['before its period','Lúc tải tệp phải sau ngày đầu của kỳ.'],['one column','Mỗi mục chỉ gắn với một cột.'],
    ['another snapshot','Một bản số liệu khác đã tính các số này.'],['as a correction','Kỳ này đã có số liệu. Hãy kiểm tra lại tệp để lưu thành bản sửa.'],
    ['newer revision','Số liệu vừa có bản mới hơn. Hãy tải lại.'],['reading you checked','Cách đọc tệp đã đổi. Hãy kiểm tra lại.'],['no column with event','Tệp này không có cột mã sự kiện nên không đối chiếu được.'],
    ['withdrawn','Bản số liệu này đã được rút.'],['line of headings','Không tìm thấy dòng tiêu đề cột.']];
  const zones=[['Asia/Ho_Chi_Minh','Việt Nam'],['America/Los_Angeles','Giờ Thái Bình Dương (Google Search Console)'],['UTC','Giờ quốc tế (UTC)'],['Asia/Singapore','Singapore']], zone=id=>zones.find(([known])=>known===id)?.[1]||id;
  let turn=0, key='', formKey='', seen=null, form=null, preview=null, list=null, sources=[];
  const add=(parent,tag,text,cls)=>{const node=document.createElement(tag);if(text!=null)node.textContent=text;if(cls)node.className=cls;parent.append(node);return node;};
  const press=(parent,text,action,cls)=>{const node=add(parent,'button',text,cls);node.type='button';node.onclick=action;return node;};
  const time=value=>new Date(value).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'});
  const day=value=>value ? value.split('-').reverse().join('/') : '';
  const name=id=>sources.find(source=>source.id===id)?.id==='other' ? 'Nguồn khác' : sources.find(source=>source.id===id)?.name||id;
  function shown(field,value,currency) {
    if(value==null)return 'chưa đo';
    if(field==='cost'||field==='revenue')return currency==='USD' ? (value/1e6).toLocaleString('vi-VN',{maximumFractionDigits:6})+' USD' : value.toLocaleString('vi-VN')+' ₫';
    return Number(value).toLocaleString('vi-VN',{maximumFractionDigits:6});
  }
  const sums=(totals,currency)=>Object.entries(totals).map(([field,value])=>fields[field]+': '+shown(field,value,currency)).join(' · ')||'Không có số nào cộng được';
  function url(suffix='') {
    const [tenant,client,brand]=key.split('/').map(encodeURIComponent);
    return '/api/tenants/'+tenant+'/clients/'+client+'/brands/'+brand+'/figures'+suffix;
  }
  function problem(error) {
    if([401,403,404].includes(error.status))return 'Bạn không có quyền làm việc này, hoặc mục này không còn.';
    if(error.status===429)return error.message;
    const text=String(error.message||'');
    return refusals.find(([part])=>text.includes(part))?.[1] || (error.status===422 ? 'Có mục chưa đúng. Kiểm tra lại các ô đã điền.' : 'Chưa làm được. Kiểm tra kết nối rồi thử lại.');
  }
  function field(parent,text,control) {const label=add(parent,'label',text);label.append(control);return control;}
  function choice(options,value='') {
    const node=document.createElement('select');
    for(const [id,text] of options){const option=add(node,'option',text);option.value=id;}
    node.value=value;return node;
  }
  function input(type,value='') {const node=document.createElement('input');node.type=type;node.value=value;return node;}
  async function base64(file) {
    const bytes=new Uint8Array(await file.arrayBuffer());let text='';
    for(let n=0;n<bytes.length;n+=8192)text+=String.fromCharCode(...bytes.subarray(n,n+8192));
    return btoa(text);
  }
  async function save(suffix,button) {
    button.disabled=true;
    try{
      const file=await api(url(suffix),'GET');
      const link=document.createElement('a');
      link.href=URL.createObjectURL(new Blob([Uint8Array.from(atob(file.base64),c=>c.charCodeAt(0))],{type:'text/csv'}));
      link.download=file.name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
    }catch(error){notice.textContent=problem(error);}
    button.disabled=false;
  }

  function drawForm() {
    form.replaceChildren();preview.replaceChildren();seen=null;
    add(form,'h3','Nhập một tệp');
    const grid=add(form,'div',null,'figures-grid'), now=new Date();
    const parts={
      file:field(grid,'Tệp CSV',input('file')), source:field(grid,'Tệp này lấy từ đâu',choice([['','Chọn nơi lấy'],...sources.map(source=>[source.id,name(source.id)])])),
      account:field(grid,'Tài khoản hoặc trang web',input('text')), currency:field(grid,'Loại tiền trong tệp',choice([['','Tệp không có tiền'],['VND','Đồng (VND)'],['USD','Đô la Mỹ (USD)']])),
      from_day:field(grid,'Số liệu từ ngày',input('date')), to_day:field(grid,'Đến hết ngày',input('date')),
      time_zone:field(grid,'Múi giờ của báo cáo',choice(zones,'Asia/Ho_Chi_Minh')),
      retrieved_at:field(grid,'Lúc tải tệp về',input('datetime-local',new Date(now-now.getTimezoneOffset()*6e4).toISOString().slice(0,16)))};
    parts.file.accept='.csv,.tsv,.txt,text/csv';parts.account.maxLength=160;
    for(const part of ['file','source','account','from_day','to_day','retrieved_at'])parts[part].required=true;
    const hint=add(form,'p','','knowledge-source');
    parts.source.addEventListener('change',()=>{
      const source=sources.find(item=>item.id===parts.source.value);
      if(source?.zone)parts.time_zone.value=source.zone;
      hint.textContent=!source ? '' : (source.fields.length ? 'Cột thường có: '+source.fields.map(id=>fields[id]).join(', ')+'. ' : '')
        +(source.documented ? '' : 'Nơi xuất tệp có thể đổi tên cột, hãy xem kỹ phần đọc cột. ')
        +(source.zero_may_be_unknown ? 'Số 0 trong tệp này có thể nghĩa là Google chưa có số liệu.' : '');
    });
    const go=add(form,'button','Kiểm tra tệp');go.type='submit';
    const stale=()=>{turn++;seen=null;go.disabled=false;preview.replaceChildren();};
    form.oninput=stale;form.onchange=stale;
    form.onsubmit=async event=>{
      event.preventDefault();
      const file=parts.file.files[0];
      if(file.size>1e6){notice.textContent=refusals[0][1];return;}
      go.disabled=true;
      const mine=++turn;
      try{
        const body={name:file.name,content:await base64(file),source:parts.source.value,account:parts.account.value,currency:parts.currency.value||null,time_zone:parts.time_zone.value,
          from_day:parts.from_day.value,to_day:parts.to_day.value,retrieved_at:new Date(parts.retrieved_at.value).toISOString()};
        if(mine===turn)await check(body);
      }catch(error){if(mine===turn)notice.textContent=problem(error);}
      go.disabled=false;
    };
  }

  async function check(body) {
    const mine=++turn;
    notice.textContent='Đang đọc tệp…';
    try{
      const answer=await api(url('/check'),'POST',body);
      if(mine!==turn)return;
      seen={body,answer};notice.textContent='';drawPreview();
    }catch(error){if(mine===turn){notice.textContent=problem(error);}}
  }
  function rowText(row,currency) {
    return [day(row.day),...Object.values(row.of),...Object.entries(row.v).map(([id,value])=>fields[id]+' '+shown(id,value,currency))].filter(Boolean).join(' · ');
  }
  function drawChanges(host,changes,currency) {
    add(host,'p','So với bản đang dùng: '+changes.counts.changed+' dòng đổi số, '+changes.counts.added+' dòng thêm, '+changes.counts.removed+' dòng mất.');
    const items=add(host,'ul');
    for(const [id,[before,after]] of Object.entries(changes.totals))if(before!==after)add(items,'li','Tổng '+fields[id].toLowerCase()+': '+shown(id,before,currency)+' → '+shown(id,after,currency));
    for(const [id,[before,after]] of Object.entries(changes.stated)){
      const say=value=>id==='retrieved_at' ? time(value) : id==='time_zone' ? zone(value) : id.endsWith('_day') ? day(value) : id==='breakdown' ? value.map(part=>fields[part]).join(', ') : String(value??'không có');
      add(items,'li',stated[id]+': '+say(before)+' → '+say(after));
    }
    for(const row of changes.changed)add(items,'li',[day(row.day),...Object.values(row.of)].filter(Boolean).join(' · ')+': '
      +Object.entries(row.values).map(([id,[before,after]])=>fields[id].toLowerCase()+' '+shown(id,before,currency)+' → '+shown(id,after,currency)).join(', '));
    for(const row of changes.added)add(items,'li','Thêm: '+rowText(row,currency));
    for(const row of changes.removed)add(items,'li','Mất: '+rowText(row,currency));
    if(changes.counts.changed>changes.changed.length || changes.counts.added>changes.added.length || changes.counts.removed>changes.removed.length)add(host,'p','Danh sách chỉ hiện 100 dòng đầu mỗi loại.');
  }
  function drawPreview() {
    const {body,answer}=seen, meta=answer.meta, open=new Map(answer.questions.map(item=>[item.about,item.examples||[]]));
    preview.replaceChildren();
    const title=add(preview,'h3','Hệ thống đọc tệp này như sau');title.tabIndex=-1;
    add(preview,'p','Thương hiệu: '+(by('knowledge-brand').selectedOptions[0]?.textContent||'')+' · '+name(meta.source)+' · '+meta.account+' · '+day(meta.from_day)+' đến '+day(meta.to_day)+' · múi giờ: '+zone(meta.time_zone));
    const again=change=>check({...body,...change});
    if(open.size){
      const ask=add(preview,'div',null,'figures-ask');ask.setAttribute('role','group');ask.setAttribute('aria-label','Cần bạn trả lời');
      if(open.has('columns'))add(ask,'p','Chưa biết cột nào là số liệu. Chọn mục cho từng cột bên dưới rồi bấm «Đọc lại theo các cột này».');
      if(open.has('rows'))add(ask,'p','Không có dòng nào tính được. Xem lý do bên dưới, sửa thông tin hoặc xuất lại tệp.');
      if(open.has('currency'))add(ask,'p',meta.currency||!open.get('currency').length ? 'Tệp có cột tiền'+(open.get('currency').length ? ' ghi '+open.get('currency').join(', ') : '')+'. Hãy chọn đúng loại tiền ở trên rồi kiểm tra lại.' : 'Tiêu đề cột ghi '+open.get('currency').join(', ')+'. Hãy chọn loại tiền đó ở trên rồi kiểm tra lại.');
      if(open.has('numbers')){
        add(ask,'p','Số «'+open.get('numbers').join('», «')+'» có thể đọc theo hai cách. Dấu nào ngăn phần lẻ?');
        press(ask,'Dấu phẩy, như 1.234,5',()=>again({numbers:'comma'}),'secondary');press(ask,'Dấu chấm, như 1,234.5',()=>again({numbers:'dot'}),'secondary');
      }
      if(open.has('dates')){
        add(ask,'p','Ngày «'+open.get('dates').join('», «')+'» có thể đọc theo hai cách. Tệp ghi gì trước?');
        press(ask,'Ngày trước, tháng sau',()=>again({dates:'dmy'}),'secondary');press(ask,'Tháng trước, ngày sau',()=>again({dates:'mdy'}),'secondary');
      }
    }
    const map=add(preview,'details'), picks=[];
    map.open=open.has('columns');
    add(map,'summary','Cột nào là gì ('+answer.reading.columns.length+' trong '+answer.headings.length+' cột được dùng)');
    const grid=add(map,'div',null,'figures-grid');
    for(const item of answer.headings){
      const pick=choice([['','Không dùng cột này'],...Object.entries(fields)],item.field||'');
      field(grid,'Cột '+(item.column+1)+': '+(item.heading||'(không có tên)')+(item.example ? ' (ví dụ: '+item.example.slice(0,60)+')' : ''),pick);
      picks.push([item.column,pick]);
    }
    const reread=press(map,'Đọc lại theo các cột này',()=>again({columns:picks.filter(([,pick])=>pick.value).map(([column,pick])=>({column,field:pick.value}))}),'secondary');
    // Another choice of columns is not the reading on the screen: only a new reading can be saved.
    grid.oninput=()=>{preview.querySelector('.figures-save')?.remove();reread.className='';};
    if(answer.left_out.length){
      const box=add(preview,'details');
      add(box,'summary',(meta.left_out)+' dòng không tính được, sẽ bị bỏ ra');
      const items=add(box,'ul');
      for(const item of answer.left_out)add(items,'li','Dòng '+item.line+': '+reasons[item.reason]+(item.reason==='repeats_line' ? ' (dòng '+item.at+')' : fields[item.at] ? ' ('+fields[item.at].toLowerCase()+')' : '')+' · '+item.text);
      if(meta.left_out>answer.left_out.length)add(box,'p','Đang hiện '+answer.left_out.length+' dòng đầu.');
    }
    if(!open.size){
      add(preview,'p',meta.rows+' dòng tính được. '+sums(meta.totals,meta.currency));
      const sample=add(preview,'ul');
      for(const row of answer.rows.slice(0,5))add(sample,'li','Dòng '+row.line+': '+rowText(row,meta.currency));
      if(meta.provisional)add(preview,'p','Tệp được tải trước khi kỳ kết thúc nên số liệu còn có thể đổi. Hãy nhập bản sửa khi kỳ đã xong.');
      if(answer.older_than_current)add(preview,'p','Lưu ý: tệp này được tải về trước tệp đang dùng.');
      if(answer.changes)drawChanges(preview,answer.changes,meta.currency);
      if(answer.state==='already_recorded')add(preview,'p','Tệp này đã được lưu (bản '+answer.current.revision+'). Không cần lưu lại, số liệu chỉ tính một lần.');
      else if(answer.state==='overlaps')add(preview,'p','Không lưu được: số liệu này đã được tính trong '+name(answer.current.source)+' · '+answer.current.account+' · '+day(answer.current.from_day)+' đến '+day(answer.current.to_day)+'. Hãy xuất tệp cho cả kỳ đó để lưu thành bản sửa, hoặc chọn kỳ không trùng ngày.');
      else{
        const fix=answer.current && {id:answer.current.id,revision:answer.current.revision,digest:answer.current.digest};
        const id=crypto.randomUUID();
        const button=press(preview,fix ? 'Lưu thành bản sửa số '+(fix.revision+1) : 'Lưu số liệu',async()=>{
          const mine=turn;button.disabled=true;notice.textContent='Đang lưu…';
          try{
            // The first check met an existing snapshot by itself; naming it changes nothing in the reading, so the digest still holds.
            const kept=await api(url(),'POST',{...body,corrects:fix||null,key:id,digest:answer.digest});
            if(mine!==turn)return;
            drawForm();form.dispatchEvent(new CustomEvent('amc-saved',{bubbles:true}));
            await load(kept.already_recorded ? 'Tệp này đã có từ trước, số liệu không cộng thêm.' : 'Đã lưu bản '+kept.revision+'.');
          }catch(error){if(mine===turn){notice.textContent=problem(error);button.disabled=false;}}
        },'figures-save');
      }
    }
    title.focus();
  }

  function drawItem(items,item,answer) {
    const box=add(add(items,'li'),'details'), head=add(box,'summary',name(item.source)+' · '+item.account);
    add(head,'span',day(item.from_day)+' đến '+day(item.to_day)+' · bản '+item.revision+(item.provisional && !item.withdrawn ? ' · còn có thể đổi' : ''));
    add(head,'span',item.withdrawn ? 'Đã rút: '+item.withdrawn.reason : sums(item.totals,item.currency));
    add(box,'p','Tải từ nguồn lúc '+time(item.retrieved_at)+' · nhập lúc '+time(item.recorded_at)+' · múi giờ: '+zone(item.time_zone)+' · '+item.rows+' dòng tính được, '+item.left_out+' dòng bỏ ra.');
    add(box,'p','Tệp gốc: '+item.file.name+' · mã kiểm tra SHA-256 '+item.file.sha256,'knowledge-source');
    const at='/'+encodeURIComponent(item.id), rev=at+'/revisions/'+item.revision, bar=add(box,'div',null,'figures-bar'), more=add(box,'div');
    const original=press(bar,'Tải tệp gốc',()=>save(rev+'/file?kind=original',original),'secondary');
    const table=press(bar,'Tải bảng đã đọc',()=>save(rev+'/file?kind=rows',table),'secondary');
    if(item.revision>1)press(bar,'Xem thay đổi của bản '+item.revision,async()=>{
      try{const seen=await api(url(rev),'GET');more.replaceChildren();drawChanges(more,seen.changes,item.currency);}catch(error){notice.textContent=problem(error);}
    },'secondary');
    if(!item.withdrawn && item.breakdown.includes('event_id'))press(bar,'Đối chiếu với sự kiện',()=>compare(more,item,at),'secondary');
    if(!item.withdrawn && answer.may_withdraw)press(bar,'Rút số liệu này',()=>{
      more.replaceChildren();
      const why=field(more,'Vì sao rút? Bản này sẽ không còn trong báo cáo.',input('text')), id=crypto.randomUUID();why.maxLength=300;why.focus();
      const sure=press(more,'Xác nhận rút',async()=>{
        if(!why.value.trim()){notice.textContent='Hãy ghi lý do rút.';why.focus();return;}
        sure.disabled=true;
        try{await api(url(at+'/withdrawal'),'POST',{key:id,revision:item.revision,digest:item.digest,reason:why.value});await load('Đã rút số liệu.');}
        catch(error){notice.textContent=problem(error);sure.disabled=false;}
      });
    },'secondary');
  }
  async function compare(host,item,at) {
    const mine=key;
    try{
      const ends=await api('/api/tenants/'+encodeURIComponent(key.split('/')[0])+'/webhooks/endpoints','GET');
      if(mine!==key)return;
      host.replaceChildren();
      if(!ends.length){add(host,'p','Chưa có điểm nhận sự kiện nào trong không gian làm việc này.');return;}
      const pick=field(host,'Đối chiếu với điểm nhận',choice(ends.map(end=>[end.id,end.provider+' · tạo '+time(end.created_at)+(end.revoked_at ? ' · đã thu hồi' : '')]),ends[0].id)), result=document.createElement('div');
      press(host,'So từng mã sự kiện',async()=>{
        try{
          const seen=await api(url(at+'/reconciliation?'+new URLSearchParams({endpoint_id:pick.value,revision:item.revision,digest:item.digest})),'GET');
          result.replaceChildren();
          add(result,'p','Bản '+seen.snapshot.revision+', múi giờ '+zone(seen.time_zone)+': '+seen.agreed+' trong '+seen.rows+' dòng khớp, '+Object.values(seen.counts).reduce((a,b)=>a+b,0)+' chỗ khác nhau.');
          const items=add(result,'ul'), say=value=>value==null ? 'không có' : typeof value==='object' ? [day(value.day),value.amount==null ? '' : value.amount.toLocaleString('vi-VN')].filter(Boolean).join(' · ') : typeof value==='number' ? value.toLocaleString('vi-VN') : /^\d{4}-\d\d-\d\d$/.test(value) ? day(value) : value;
          for(const gap of seen.differences)add(items,'li',kinds[gap.kind]+' · mã '+gap.event_id+(gap.line ? ' · dòng '+gap.line : '')+' · tệp: '+say(gap.file)+' · sự kiện: '+say(gap.event));
          if(seen.more)add(result,'p','Danh sách chỉ hiện 200 chỗ khác nhau đầu tiên.');
          if(seen.amounts_not_compared)add(result,'p',seen.amounts_not_compared+' số tiền ngoại tệ chưa so được.');
          if(seen.events_of_other_campaigns)add(result,'p',seen.events_of_other_campaigns+' sự kiện khác trong kỳ không mang tên chiến dịch nào có trong tệp này, nên chỉ được đếm.');
          add(result,'p','Ngày của sự kiện là ngày hệ thống nhận được, có thể khác ngày nền tảng tính.');
        }catch(error){notice.textContent=problem(error);}
      });
      host.append(result);
    }catch(error){notice.textContent=problem(error);}
  }
  async function load(said='') {
    const mine=key;
    board.setAttribute('aria-busy','true');if(!said)notice.textContent='Đang tải số liệu…';
    try{
      const answer=await api(url(),'GET');
      if(mine!==key)return;
      sources=answer.sources;
      if(formKey!==key){
        board.replaceChildren();turn++;seen=null;
        form=document.createElement('form');preview=document.createElement('div');
        if(answer.may_import){board.append(form,preview);drawForm();}
        list=add(board,'section');formKey=key;
      }
      list.replaceChildren();add(list,'h3','Các tệp đã nhập');
      if(!answer.items.length)add(list,'p','Chưa có tệp nào.');
      const items=add(list,'ul');
      for(const item of answer.items)drawItem(items,item,answer);
      notice.textContent=said;
    }catch(error){if(mine===key)notice.textContent=problem(error);}
    board.removeAttribute('aria-busy');
  }
  let loaded='';
  function follow() {
    const at={...workspace(),client:by('knowledge-client')?.value||'',brand:by('knowledge-brand')?.value||''};
    key=at.tenant && at.client && at.brand && at.role!=='client_viewer' ? [at.tenant,at.client,at.brand].join('/') : '';
    root.hidden=!key;
    // The profile draws its choices again on every refresh: what was typed for this brand stays, another brand starts empty.
    if(key && key!==formKey){board.replaceChildren();formKey='';}
    if(!at.tenant){board.replaceChildren();formKey='';}
    if(!key){loaded='';return;}
    if(key!==loaded && !root.classList.contains('screen-off')){loaded=key;load();}
  }
  by('figures-reload').addEventListener('click',()=>{if(key)load();});
  new MutationObserver(follow).observe(by('knowledge-context'),{childList:true});
  new MutationObserver(follow).observe(root,{attributes:true,attributeFilter:['class']});
}
