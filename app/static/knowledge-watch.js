/* Approved sources of the chosen brand that end soon or lost their validity, and the work that rests on them. Reads only: a person decides.
   The business profile owns the choice of the brand and empties it on every workspace switch or loss of access, so this section follows it. */
function createKnowledgeWatch(api, workspace) {
  const by=id=>document.getElementById(id);
  const root=by('knowledge-watch'), board=by('knowledge-watch-board'), notice=by('knowledge-watch-status'), again=by('knowledge-watch-reload');
  const kinds={offer:'Giá',claim:'Nhận định',binding:'Đối chiếu nguồn',source:'Nguồn',policy:'Điều khoản bán',availability:'Tình trạng hàng',
    qualification:'Quyền duyệt',product:'Sản phẩm',service:'Dịch vụ',variant:'Phiên bản sản phẩm',market:'Thị trường',icp:'Khách hàng mục tiêu',segment:'Phân khúc',
    objective:'Mục tiêu',kpi:'Chỉ số',guidelines:'Quy chuẩn thương hiệu',profile:'Hồ sơ'};
  const mandates={comparison:'Nội dung so sánh',regulated:'Nội dung có quy định chuyên ngành',performance:'Nội dung về hiệu năng',unclassified:'Nội dung cần chuyên môn'};
  const units={piece:'cái',box:'hộp',tonne:'tấn',service:'dịch vụ',machine:'máy',visit:'lượt',participant:'người',subscription_month:'tháng',subscription_year:'năm'};
  const lost={expired:'Hết hạn từ',withdrawn:'Đã thu hồi từ',disputed:'Có tranh chấp từ',superseded:'Đã thay thế từ'};
  const states={not_started:'Chưa bắt đầu',queued:'Đang chờ làm',running:'Đang làm',failed:'Bị lỗi khi làm',awaiting_qa:'Chờ duyệt nội bộ',editing:'Đang sửa',
    returned_by_qa:'Bị trả lại khi duyệt nội bộ',qa_approved:'Đã duyệt nội bộ',with_customer:'Khách đang xem',customer_deadline_passed:'Quá hạn khách trả lời',
    customer_approved:'Khách đã duyệt',returned_by_customer:'Khách trả lại để sửa',share_cancelled:'Đã rút bản gửi khách'};
  let turn=0, key='', loaded='', reading=null;
  const add=(parent,tag,text,cls)=>{const node=document.createElement(tag);if(text!=null)node.textContent=text;if(cls)node.className=cls;parent.append(node);return node;};
  const day=value=>new Date(value).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'});
  const place=()=>({...workspace(),client:by('knowledge-client')?.value||'',brand:by('knowledge-brand')?.value||''});
  function url(suffix) {
    const at=place();
    return '/api/tenants/'+encodeURIComponent(at.tenant)+'/clients/'+encodeURIComponent(at.client)+'/brands/'+encodeURIComponent(at.brand)+'/knowledge-watch'+suffix;
  }
  function clear() {turn++;reading?.abort();reading=null;loaded='';board.replaceChildren();board.removeAttribute('aria-busy');notice.textContent='';}
  const problem=error=>[401,403,404].includes(error.status) ? 'Bạn không còn quyền xem mục này, hoặc mục này không còn.' : 'Chưa tải được dữ liệu. Kiểm tra kết nối rồi thử lại.';
  function title(row) {
    const name=row.kind==='qualification' ? mandates[row.name] : row.name;
    if(!name)return 'Mã '+row.subject;
    if(!row.price)return name;
    const {amount_minor:amount,currency,unit,basis_quantity:basis}=row.price, digits=['VND','JPY'].includes(currency)?0:2;
    return name+' · '+(amount/10**digits).toLocaleString('vi-VN',{minimumFractionDigits:digits})+' '+currency+' / '+(basis==='1'?'':Number(basis).toLocaleString('vi-VN')+' ')+(units[unit]||unit);
  }
  function link(parent,text,screen,line) {
    add(parent,'a',text).href='#/'+screen+'?'+new URLSearchParams({brand:line.target.brand,campaign:line.campaign.id});
  }
  function showWork(host,answer) {
    host.replaceChildren();
    if(!answer.work.length)add(host,'p','Chưa có việc nào ghi liên kết tới mục này.');
    const list=add(host,'ul');
    for(const line of answer.work){
      const item=add(list,'li');
      add(item,'strong',line.document?.title||line.title);
      add(item,'p','Chiến dịch: '+line.campaign.name+' · '+(states[line.state]||line.state));
      add(item,'p',line.shared ? 'Đã gửi khách: bản '+line.shared.version+', '+day(line.shared.at) : 'Chưa gửi khách',line.shared?'state-chip':'');
      if(line.plan)add(item,'p','Có trong kế hoạch chiến dịch đã duyệt, bản '+line.plan.revision+'.');
      const doc=line.target.screen==='reviews';
      link(item,doc?'Mở mục Phê duyệt':'Mở mục Đội ngũ AI',line.target.screen,line);
      if(line.plan)link(item,'Mở kế hoạch','campaigns',line);
    }
    if(answer.more)add(host,'p','Đang hiện '+answer.work.length+' trong '+answer.total+' việc.');
  }
  function row(list,entry,when) {
    const box=add(add(list,'li'),'details'), head=add(box,'summary',title(entry));
    add(head,'span',(kinds[entry.kind]||entry.kind)+' · '+when+' '+day(entry.date));
    add(head,'small',entry.works ? entry.works+' việc dựa vào' : 'Chưa có việc nào dựa vào');
    if(entry.successor)add(box,'p','Bản thay thế đã duyệt: '+title({...entry,...entry.successor})+' · bản '+entry.successor.revision+(entry.successor.in_force?'':' (chưa tới ngày có hiệu lực)'));
    const host=add(box,'div');
    async function open() {
      const mine=turn;
      host.replaceChildren();add(host,'p','Đang tải danh sách việc…').setAttribute('role','status');
      try{
        const answer=await api(url('/revisions/'+encodeURIComponent(entry.id)+'/work'),'GET',null,false,reading.signal);
        if(mine===turn)showWork(host,answer);
      }catch(error){
        if(mine!==turn)return;
        host.replaceChildren();add(host,'p',problem(error)).setAttribute('role','alert');
        const retry=add(host,'button','Thử lại','secondary');retry.type='button';retry.onclick=()=>{head.focus();open();};
      }
    }
    box.addEventListener('toggle',()=>{if(box.open)open();});
  }
  function group(name,rows,empty,more,when) {
    const part=add(board,'section');add(part,'h3',name);
    if(!rows.length && !more)add(part,'p',empty);
    const list=rows.length && add(part,'ul');
    for(const entry of rows)row(list,entry,when(entry));
    if(more)add(part,'p','Danh sách dài hơn số mục đang hiện. Xử lý các mục này rồi tải lại để xem tiếp.');
  }
  async function load() {
    clear();loaded=key;reading=new AbortController();
    const mine=turn;
    board.setAttribute('aria-busy','true');notice.textContent='Đang tải các nguồn cần xem lại…';
    try{
      const seen=await api(url('?days=30'),'GET',null,false,reading.signal);
      if(mine!==turn)return;
      const ends=entry=>entry.state==='pending_effective'?'Chưa có hiệu lực, hết hạn':'Hết hạn';
      const week=seen.ending.filter(entry=>entry.within_7_days), month=seen.ending.filter(entry=>!entry.within_7_days);
      // The list is cut by date: when nothing later is left in it, the cut fell inside the first 7 days.
      group('Hết hạn trong 7 ngày',week,'Không có mục nào hết hạn trong 7 ngày tới.',seen.more.ending && !month.length,ends);
      group('Hết hạn trong 30 ngày',month,'Không có mục nào khác hết hạn trong 30 ngày tới.',seen.more.ending,ends);
      group('Đã mất hiệu lực nhưng còn việc dựa vào',seen.lost,'Không có mục nào.',seen.more.lost,entry=>lost[entry.state]);
      if(seen.restricted_may_exist)add(board,'p','Có thể còn nguồn hoặc việc hạn chế mà bạn không được xem. Hãy hỏi quản trị viên trước khi kết luận.');
      notice.textContent='Cập nhật lúc '+day(seen.as_of)+'.';
    }catch(error){
      if(mine!==turn)return;
      notice.textContent=problem(error);
    }
    board.removeAttribute('aria-busy');
  }
  function follow(changed) {
    const at=place();
    key=at.tenant && at.client && at.brand && at.role!=='client_viewer' ? [at.tenant,at.client,at.brand].join('/') : '';
    root.hidden=!key;
    if(!key || key!==loaded || changed)clear();
    if(key && key!==loaded && !root.classList.contains('screen-off'))load();
  }
  again.addEventListener('click',()=>{if(key)load();});
  new MutationObserver(()=>follow(true)).observe(by('knowledge-context'),{childList:true});
  new MutationObserver(()=>follow(false)).observe(root,{attributes:true,attributeFilter:['class']});
}
