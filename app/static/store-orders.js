/* Orders of a shop for the chosen brand, for the owner and the admins: check the CSV, answer what it leaves open, compare what it changes,
   save exactly what was shown, then decide about what stands apart. The business profile owns the choice of the brand. Whatever was read
   leaves the page as soon as the right, the brand or the workspace is gone. */
function createStoreOrders(api, workspace) {
  const by=id=>document.getElementById(id);
  const root=by('store-orders'), board=by('store-orders-board'), notice=by('store-orders-notice');
  const fields={code:'Mã đơn',event:'Mã sự kiện (mã từng lần hoàn)',day:'Ngày đơn',state:'Trạng thái',total:'Tổng tiền',refunded:'Tiền hoàn',refund_day:'Ngày hoàn',
    place:'Mã nơi',source:'Mã nguồn',currency:'Loại tiền'};
  const states={pending:'chờ',confirmed:'xác nhận',cancelled:'hủy',refund:'hoàn'};
  const standings={counted:'được tính',in_amc:'đã có trong AMC',pending:'đang chờ',cancelled:'đã hủy',apart:'để riêng'};
  const left={total_line:'dòng tổng, không cộng lần hai',cells:'số ô không khớp dòng tiêu đề',no_code:'thiếu mã',bad_code:'mã có ký tự lạ',damaged_id:'mã đã bị phần mềm bảng tính làm tròn',
    bad_day:'ngày không đọc được',after_export:'ngày sau lúc xuất tệp',no_total:'thiếu tổng tiền',bad_number:'số không đọc được',negative:'số âm',too_large:'số quá lớn',fraction:'số lẻ',
    other_currency:'không phải tiền đồng'};
  const why={changed:'đổi nội dung, chờ đối chiếu',two_lines:'hai dòng cùng mã nhưng khác nội dung',no_event_code:'hoàn thiếu mã sự kiện, chưa rõ hoàn mấy lần',
    no_order:'có dòng hoàn nhưng chưa có đơn gốc',order_not_counted:'hoàn của đơn đang chờ hoặc đã hủy',refund_too_large:'tiền hoàn lớn hơn số còn lại',
    refund_without_amount:'ghi hoàn nhưng thiếu số tiền',stated_twice:'tiền hoàn đã nằm trong dòng đơn',suspected_duplicate:'nghi trùng với đơn trong AMC'};
  const unknown={unknown_place:'mã nơi chưa có trong AMC',unknown_source:'mã nguồn chưa có trong AMC',source_revoked:'mã nguồn đã thu hồi',source_without_place:'mã nguồn không gắn với nơi nào',
    place_ended:'nơi này đã ngừng nhận',outside_dates:'ngày đơn nằm ngoài thời gian mở của nơi này',not_named:'tệp không ghi nơi'};
  const outcomes={new:'tính lần đầu',changed:'đổi theo tệp này',repeated:'giống bản đang có',older:'tệp cũ hơn, chỉ lưu lịch sử',held:'chờ đối chiếu',decided:'người đã chọn'};
  const refusals=[['larger than','Tệp quá lớn (tối đa 1 MB). Hãy xuất kỳ ngắn hơn.'],['ZIP or Excel','Đây là tệp ZIP hoặc Excel. Hãy lưu bảng tính thành CSV rồi chọn lại.'],
    ['not UTF-8','Không đọc được chữ trong tệp. Hãy lưu lại dưới dạng «CSV UTF-8».'],['quotation','Tệp có dấu ngoặc kép chưa đóng. Hãy xuất lại tệp.'],
    ['in dong','Chỉ nhận tiền đồng. Hãy xuất đơn bằng VND.'],['in the future','Lúc xuất tệp không thể ở tương lai.'],['one column','Mỗi mục chỉ gắn với một cột.'],
    ['different values','Cột trạng thái có quá nhiều giá trị khác nhau. Hãy chọn lại cột trạng thái.'],['more than','Tệp có quá nhiều dòng hoặc cột (tối đa 5.000 dòng, 60 cột). Hãy xuất kỳ ngắn hơn.'],
    ['line of headings','Không tìm thấy dòng tiêu đề cột.'],['Another brand','Tệp này đã nhập cho thương hiệu khác của khách hàng này.'],['you checked','Đơn vừa có thay đổi. Hãy kiểm tra lại tệp.'],
    ['since you read it','Mục này vừa đổi. Hãy tải lại.'],['joined to another','Một trong hai đơn đã ghép với đơn khác.'],['leave telephone','Bỏ số điện thoại và địa chỉ khỏi lý do.']];
  const PAGE=100;
  let turn=0, key='', formKey='', form=null, preview=null, list=null;
  const add=(parent,tag,text,cls)=>{const node=document.createElement(tag);if(text!=null)node.textContent=text;if(cls)node.className=cls;parent.append(node);return node;};
  const press=(parent,text,action,cls)=>{const node=add(parent,'button',text,cls);node.type='button';node.onclick=action;return node;};
  const day=value=>value.split('-').reverse().join('/'), time=value=>new Date(value).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'});
  const dong=value=>value==null ? 'chưa tính' : value.toLocaleString('vi-VN')+' ₫';
  const month=value=>value ? 'tháng '+value.split('-').reverse().join('/') : 'chưa rõ kỳ';
  const back=part=>'hoàn '+(part.amount_vnd ? dong(part.amount_vnd) : 'thiếu số tiền')+(part.day ? ' ngày '+day(part.day) : ', chưa rõ kỳ');
  const url=(suffix='')=>{
    const [tenant,client,brand]=key.split('/').map(encodeURIComponent);
    return '/api/tenants/'+tenant+'/clients/'+client+'/brands/'+brand+'/store-orders'+suffix;
  };
  function say(content) {
    if(content.refunds)return content.refunds.map(back).join(' và ');
    return [day(content.day),states[content.state],'tổng '+dong(content.total_vnd),content.refunded_vnd ? back({amount_vnd:content.refunded_vnd,day:content.refund_day}) : '',
      content.place_code ? 'nơi '+content.place_code : '',content.source_code ? 'nguồn '+content.source_code : ''].filter(Boolean).join(' · ');
  }
  function wipe() {turn++;formKey='';form=preview=list=null;board.replaceChildren();notice.textContent='';}
  function problem(error) {
    if([401,403,404].includes(error.status)){wipe();return 'Bạn không có quyền xem đơn cửa hàng, hoặc mục này không còn. Bấm «Tải lại» để đọc lại.';}
    if(error.status===429)return error.message;
    const text=String(error.message||''), columns=text.split('Delete these columns before importing: ')[1];
    if(columns)return 'Tệp có cột thông tin cá nhân nên chưa nhận. Hãy xóa các cột này rồi chọn lại tệp: '+columns+'.';
    return refusals.find(([part])=>text.includes(part))?.[1] || (error.status===422 ? 'Có mục chưa đúng. Kiểm tra lại các ô đã điền.' : 'Chưa làm được. Kiểm tra kết nối rồi thử lại.');
  }
  function field(parent,text,control) {const label=add(parent,'label',text);label.append(control);return control;}
  function choice(options,value='') {
    const node=document.createElement('select');
    for(const [id,text] of options){const option=add(node,'option',text);option.value=id;}
    node.value=value;return node;
  }
  function input(type) {const node=document.createElement('input');node.type=type;return node;}
  function bullets(parent,title,lines,open=false) {
    const box=add(parent,'details');box.open=open;add(box,'summary',title);
    const items=add(box,'ul');for(const line of lines)add(items,'li',line);
    return box;
  }
  async function base64(file) {
    const bytes=new Uint8Array(await file.arrayBuffer());let text='';
    for(let n=0;n<bytes.length;n+=8192)text+=String.fromCharCode(...bytes.subarray(n,n+8192));
    return btoa(text);
  }
  async function send(suffix,body,button,said) {
    const mine=key;button.disabled=true;notice.textContent='Đang lưu…';
    try{await api(url(suffix),'POST',{key:crypto.randomUUID(),...body});if(mine===key)await load(said);}
    catch(error){if(mine===key){notice.textContent=problem(error);button.disabled=false;}}
  }

  function drawForm() {
    form.replaceChildren();preview.replaceChildren();
    add(form,'h3','Nhập một tệp đơn');
    const grid=add(form,'div',null,'store-grid'), file=field(grid,'Tệp CSV của cửa hàng',input('file')), taken=field(grid,'Lúc xuất tệp khỏi phần mềm bán hàng',input('datetime-local'));
    file.accept='.csv,.tsv,.txt,text/csv';file.required=taken.required=true;
    add(form,'p','Tệp cần có mã đơn, ngày, trạng thái và tổng tiền. Xóa cột tên, điện thoại, thư và địa chỉ trước. Lúc xuất tệp cho biết tệp nào mới hơn.','knowledge-source');
    const go=add(form,'button','Kiểm tra tệp');go.type='submit';
    const stale=()=>{turn++;go.disabled=false;preview.replaceChildren();};
    form.oninput=stale;form.onchange=stale;
    form.onsubmit=async event=>{
      event.preventDefault();
      if(file.files[0].size>1e6){notice.textContent=refusals[0][1];return;}
      const mine=++turn;go.disabled=true;
      try{
        const body={name:file.files[0].name,content:await base64(file.files[0]),taken_at:new Date(taken.value).toISOString()};
        if(mine===turn)await check(body);
      }catch(error){if(mine===turn)notice.textContent=problem(error);}
      go.disabled=false;
    };
  }
  async function check(body) {
    const mine=++turn;notice.textContent='Đang đọc tệp…';
    try{
      const answer=await api(url('/check'),'POST',body);
      if(mine!==turn)return;
      notice.textContent='';drawPreview(body,answer);
    }catch(error){if(mine===turn){preview.replaceChildren();notice.textContent=problem(error);}}
  }
  function drawPreview(body,answer) {
    const open=new Map(answer.questions.map(item=>[item.about,item.examples||[]])), again=change=>check({...body,reconciled:false,...change}); // another reading has other changes, nobody compared those yet
    preview.replaceChildren();
    const title=add(preview,'h3','Hệ thống đọc tệp này như sau');title.tabIndex=-1;
    // Another choice is not the reading on the screen: only a new reading can be saved.
    const edited=(box,button)=>{box.oninput=()=>{preview.querySelector('.store-save')?.remove();button.className='';};};
    if(open.size){
      const ask=add(preview,'div',null,'store-ask');ask.setAttribute('role','group');ask.setAttribute('aria-label','Cần bạn trả lời');
      if(open.has('columns'))add(ask,'p','Chưa biết cột nào là: '+open.get('columns').map(id=>fields[id].toLowerCase()).join(', ')+'. Chọn bên dưới rồi bấm «Đọc lại theo các cột này».');
      if(open.has('statuses'))add(ask,'p','Có trạng thái chưa rõ nghĩa. Chọn nghĩa cho từng trạng thái bên dưới. Tệp chưa được lưu.');
      if(open.has('rows'))add(ask,'p','Không có dòng nào đọc được. Xem lý do bên dưới.');
      if(open.has('numbers')){
        add(ask,'p','Số «'+open.get('numbers').join('», «')+'» đọc theo hai cách. Dấu nào ngăn phần lẻ?');
        press(ask,'Dấu phẩy, như 1.234,5',()=>again({numbers:'comma'}),'secondary');press(ask,'Dấu chấm, như 1,234.5',()=>again({numbers:'dot'}),'secondary');
      }
      if(open.has('dates')){
        add(ask,'p','Ngày «'+open.get('dates').join('», «')+'» đọc theo hai cách. Tệp ghi gì trước?');
        press(ask,'Ngày trước, tháng sau',()=>again({dates:'dmy'}),'secondary');press(ask,'Tháng trước, ngày sau',()=>again({dates:'mdy'}),'secondary');
      }
    }
    const map=add(preview,'details'), picks=[];map.open=open.has('columns');
    add(map,'summary','Cột nào là gì ('+answer.reading.columns.length+' trong '+answer.headings.length+' cột được dùng)');
    const columns=add(map,'div',null,'store-grid');
    for(const item of answer.headings){
      const pick=choice([['','Không dùng cột này'],...Object.entries(fields)],item.field||'');
      field(columns,'Cột '+(item.column+1)+': '+(item.heading||'(không có tên)')+(item.example ? ' (ví dụ: '+item.example.slice(0,60)+')' : ''),pick);picks.push([item.column,pick]);
    }
    edited(columns,press(map,'Đọc lại theo các cột này',()=>again({columns:picks.filter(([,pick])=>pick.value).map(([column,pick])=>({column,field:pick.value}))}),'secondary'));
    if(answer.statuses.length){
      const box=add(preview,'details'), meant=[];box.open=open.has('statuses');
      add(box,'summary','Trạng thái trong tệp nghĩa là gì ('+answer.statuses.length+')');
      const grid=add(box,'div',null,'store-grid');
      for(const item of answer.statuses){
        const pick=choice([['','Chọn nghĩa'],...Object.entries(states)],item.state||'');
        field(grid,(item.label ? '«'+item.label+'»' : 'Ô trạng thái để trống')+' ('+item.lines+' dòng)',pick);meant.push([item.label,pick]);
      }
      edited(grid,press(box,'Đọc lại theo các nghĩa này',()=>again({statuses:meant.filter(([,pick])=>pick.value).map(([label,pick])=>({label,state:pick.value}))}),'secondary'));
    }
    if(answer.left_out.length)bullets(preview,answer.counts.left_out+' dòng không đọc được, sẽ bị bỏ ra',answer.left_out.map(item=>'Dòng '+item.line+': '+left[item.reason]+(fields[item.at] ? ' ('+fields[item.at].toLowerCase()+')' : '')));
    if(!open.size)drawOutcome(body,answer,again);
    title.focus();
  }
  function drawOutcome(body,answer,again) {
    if(answer.state==='already_recorded'){
      add(preview,'p','Tệp này đã nhập, xuất lúc '+time(answer.current.taken_at)+'. Không cần lưu lại, tổng không đổi.');
      if(new Date(body.taken_at).getTime()!==new Date(answer.current.taken_at).getTime())
        press(preview,'Sửa lúc xuất tệp thành '+time(body.taken_at),()=>again({replaces:answer.current.id}),'secondary');
      return;
    }
    const n=answer.counts;
    add(preview,'p',n.rows+' dòng đọc được: '+n.new+' mục mới, '+n.repeated+' mục lặp lại đã bỏ, '+n.changed+' mục đổi theo tệp này, '+n.held+' mục chờ đối chiếu, '+n.older+' mục cũ hơn bản đang dùng.');
    add(preview,'p','Tiền ròng được tính: '+dong(answer.before.net_vnd)+' → '+dong(answer.after.net_vnd)+'. Để riêng: '+answer.before.apart+' → '+answer.after.apart+' đơn.');
    if(answer.changes.length){
      const total=answer.changes.length, lines=from=>answer.changes.slice(from,from+PAGE).map(item=>item.code+(item.event ? ' · '+item.event : '')+': '+say(item.before)+' → '+item.after.map(say).join(' hoặc '));
      bullets(preview,total+' đơn đổi nội dung, hãy đối chiếu',lines(0),true);
      const list=preview.lastElementChild.querySelector('ul'), tick=input('checkbox'), label=document.createElement('label');
      let shown=PAGE;tick.checked=Boolean(body.reconciled);
      // Every change stands on the screen before somebody says that they compared the file.
      if(total>PAGE){
        const rest=add(preview,'p',null), more=press(preview,'Xem tiếp',()=>{
          const first=shown;for(const line of lines(first))add(list,'li',line);shown+=PAGE;count();
          list.children[first].tabIndex=-1;list.children[first].focus();
        },'secondary');
        const count=()=>{rest.textContent='Đang hiện '+Math.min(shown,total)+' trên '+total+' đơn.'+(shown<total&&!tick.checked ? ' Xem hết rồi mới xác nhận đối chiếu được.' : '');more.hidden=shown>=total;tick.disabled=shown<total&&!tick.checked;};
        count();
      }
      label.className='store-tick';preview.append(label);
      label.append(tick,'Tôi đã đối chiếu, tính theo tệp mới. Nếu không chọn, các đơn này giữ số cũ và chờ bạn quyết sau.');
      tick.onchange=()=>{preview.querySelector('.store-save')?.remove();again({reconciled:tick.checked});};
    }
    if(answer.unknown_places.length)bullets(preview,answer.unknown_places.length+' mã chưa rõ nơi, đơn vẫn được nhận',answer.unknown_places.map(item=>(item.code==='?' ? 'Mã không hợp lệ' : item.code)+': '+item.lines+' dòng'));
    if(answer.apart.length)bullets(preview,answer.apart.length+' đơn trong tệp có phần để riêng',answer.apart.map(item=>item.code+': '+reasons(item)));
    if(answer.state==='other_brand'){add(preview,'p','Không lưu được: tệp này đã nhập cho thương hiệu khác của khách hàng này.');return;}
    if(answer.state==='same_file'){
      add(preview,'p','Tệp này đã nhập với cách đọc khác. Cách đọc mới sẽ thay cách đọc cũ.');
      press(preview,'Thay cách đọc cũ',()=>again({replaces:answer.current.id}),'secondary');return;
    }
    const id=crypto.randomUUID();
    const button=press(preview,'Lưu đơn',async()=>{
      const mine=turn;button.disabled=true;notice.textContent='Đang lưu…';
      try{
        await api(url(),'POST',{...body,key:id,digest:answer.digest});
        if(mine!==turn)return;
        drawForm();form.dispatchEvent(new CustomEvent('amc-saved',{bubbles:true}));await load('Đã lưu tệp đơn.');
      }catch(error){if(mine===turn){notice.textContent=problem(error);button.disabled=false;}}
    },'store-save');
  }

  const reasons=item=>[...new Set(item.apart.map(part=>why[part.reason]))].join('; ');
  function drawOrder(items,item) {
    const box=add(add(items,'li'),'details'), head=add(box,'summary',item.code+' ');
    const chip=add(head,'span',standings[item.standing],'state-chip');if(item.apart.length)chip.dataset.tone='attention';
    add(head,'span',(item.day ? day(item.day)+' · ' : '')+(item.net_vnd==null ? 'tổng '+(item.total_vnd==null ? 'chưa rõ' : dong(item.total_vnd)) : 'ròng '+dong(item.net_vnd)),'store-line');
    if(item.apart.length)add(box,'p',(item.standing==='apart' ? 'Để riêng vì: ' : 'Cần xem: ')+reasons(item)+'.');
    for(const part of item.refunds)add(box,'p','Trừ '+dong(part.amount_vnd)+' tiền hoàn, '+month(part.month)+'.');
    for(const part of item.apart)if(part.amount_vnd)add(box,'p','Chưa trừ: '+back(part)+(part.event ? ' · '+part.event : '')+'.');
    add(box,'p',item.place_reason ? 'Nơi: chưa rõ, '+unknown[item.place_reason]+'.' : 'Nơi: '+(item.place_code||'theo mã nguồn '+item.source_code)+'.');
    for(const asked of item.questions){
      const ask=add(box,'div',null,'store-ask');ask.setAttribute('role','group');ask.setAttribute('aria-label','Chọn nội dung đúng của '+item.code);
      add(ask,'p',(asked.event===null ? 'Đơn' : asked.event ? 'Lần hoàn '+asked.event : 'Tiền hoàn')+' '+why[asked.reason]+'. Nội dung nào đúng?');
      for(const option of asked.options){const button=press(ask,say(option.content)+(option.now ? ' (đang dùng)' : ''),()=>send('/choices',{code:item.code,event:asked.event,seen:asked.seen,pick:option.pick},button,'Đã ghi lựa chọn.'),'secondary');}
    }
    const decide=(host,order,same,text)=>{const button=press(host,text,()=>send('/matches',{code:item.code,campaign_id:order.campaign_id,rfq_id:order.rfq_id,same},button,'Đã ghi quyết định.'),'secondary');};
    for(const order of item.suspects){
      const ask=add(box,'div',null,'store-ask');ask.setAttribute('role','group');ask.setAttribute('aria-label','Nghi trùng với '+order.rfq_id);
      add(ask,'p','Đơn AMC '+order.rfq_id+' ngày '+day(order.day)+', '+dong(order.total_vnd)+'. Có phải cùng một đơn không?');
      decide(ask,order,true,'Cùng một đơn');decide(ask,order,false,'Hai đơn khác nhau');
    }
    if(item.amc){
      add(box,'p','Đã có trong AMC: '+item.amc.rfq_id+(item.amc.by==='code' ? ', khớp theo mã' : ', người đã ghép')+'. AMC ghi ròng '+dong(item.amc.net_vnd)+'.');
      decide(box,item.amc,false,'Không phải cùng một đơn');
    }
    const more=add(box,'div'), past=press(box,'Xem lịch sử',async()=>{
      const mine=key;past.disabled=true;
      try{
        const answer=await api(url('/history?'+new URLSearchParams({code:item.code})),'GET');
        if(mine!==key)return;
        more.replaceChildren();const log=add(more,'ul');
        for(const line of answer.lines)for(const entry of line.log)add(log,'li',(line.event ? line.event+' · ' : '')+time(entry.at)+' · '+(entry.file ? entry.file+' · ' : '')+outcomes[entry.outcome]+': '+entry.contents.map(say).join(' hoặc '));
      }catch(error){if(mine===key)notice.textContent=problem(error);}
      past.disabled=false;
    },'secondary');
  }
  function drawFile(items,item) {
    const box=add(add(items,'li'),'details'), head=add(box,'summary',item.name);
    add(head,'span',item.withdrawn ? 'Đã rút: '+item.withdrawn.reason : 'Xuất lúc '+time(item.taken_at)+' · '+item.rows+' dòng','store-line');
    add(box,'p','Nhập lúc '+time(item.recorded_at)+' · bỏ ra '+item.left_out+' dòng · mã kiểm tra SHA-256 '+item.sha256,'knowledge-source');
    if(item.withdrawn)return;
    const more=add(box,'div');
    press(box,'Rút tệp này',()=>{
      more.replaceChildren();
      const reason=field(more,'Vì sao rút? Các đơn chỉ có trong tệp này sẽ không còn được tính.',input('text'));reason.maxLength=200;reason.focus();
      const sure=press(more,'Xác nhận rút',()=>{
        if(!reason.value.trim()){notice.textContent='Hãy ghi lý do rút.';reason.focus();return;}
        void send('/files/'+encodeURIComponent(item.id)+'/withdrawal',{revision:item.revision,reason:reason.value},sure,'Đã rút tệp.');
      });
    },'secondary');
  }
  function drawOrders(host,title,answer,query) {
    add(host,'h3',title);
    const items=add(host,'ul');let at=0;
    const show=page=>{for(const item of page.items)drawOrder(items,item);at+=page.items.length;next.hidden=!page.more;};
    const next=press(host,'Xem thêm đơn',async()=>{
      const mine=list;next.disabled=true;
      try{const page=await api(url('?'+new URLSearchParams({...query,offset:at})),'GET');if(mine===list)show(page);}catch(error){if(mine===list)notice.textContent=problem(error);}
      next.disabled=false;
    },'secondary');
    show(answer);
  }
  async function load(said='') {
    const mine=key;
    board.setAttribute('aria-busy','true');if(!said)notice.textContent='Đang tải đơn…';
    try{
      const [answer,waiting]=await Promise.all([api(url(),'GET'),api(url('?waiting=true'),'GET')]);
      if(mine!==key)return;
      if(formKey!==key){
        board.replaceChildren();turn++;form=add(board,'form');preview=add(board,'div');list=add(board,'div');formKey=key;drawForm();
      }
      const fresh=document.createElement('div');list.replaceWith(fresh);list=fresh;
      if(!answer.files.length)add(list,'p','Chưa nhập đơn nào.','empty');
      else{
        const sums=add(list,'div',null,'store-grid store-sums'), t=answer.totals;
        for(const [name,value] of [['Tiền ròng được tính',dong(t.net_vnd)],['Đơn được tính',t.orders],['Đơn đã có trong AMC',t.in_amc],['Đơn để riêng, chưa tính',t.apart]]){
          const cell=add(sums,'div',null,'metric');add(cell,'span',name);add(cell,'strong',String(value));
        }
        if(t.months.length)bullets(list,'Tiền theo tháng',t.months.map(item=>month(item.month)+': bán '+dong(item.gross_vnd)+', hoàn '+dong(item.refunded_vnd)));
        if(waiting.found)drawOrders(list,'Cần bạn xem ('+waiting.found+')',waiting,{waiting:true});
        drawOrders(list,'Mọi đơn ('+answer.found+')',answer,{});
        add(list,'h3','Các tệp đã nhập');const items=add(list,'ul');for(const item of answer.files)drawFile(items,item);
      }
      notice.textContent=said;
    }catch(error){if(mine===key)notice.textContent=problem(error);}
    finally{if(mine===key)board.removeAttribute('aria-busy');}
  }
  let loaded='';
  function follow() {
    const at={...workspace(),client:by('knowledge-client')?.value||'',brand:by('knowledge-brand')?.value||''};
    key=at.tenant && at.client && at.brand && ['owner','admin'].includes(at.role) ? [at.tenant,at.client,at.brand].join('/') : '';
    root.hidden=!key;
    if(formKey && key!==formKey)wipe();
    if(!key){loaded='';notice.textContent='';return;}
    if(key!==loaded && !root.classList.contains('screen-off')){loaded=key;void load();}
  }
  by('store-orders-reload').addEventListener('click',()=>{if(key)void load();});
  new MutationObserver(follow).observe(by('knowledge-context'),{childList:true});
  new MutationObserver(follow).observe(root,{attributes:true,attributeFilter:['class']});
}
