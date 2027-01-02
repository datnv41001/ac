/* The work that waits for the person who is signed in (D4): a block at the top of the overview and the count next to its name in the
   navigation. The server derives every row on read and sorts them; nothing is kept here, and a source it could not read is said, never
   shown as an empty list. Approving and accepting happen on the screen a row leads to. Every text is written with textContent. */
function createMyWork(api,openDesk) {
  const by=id=>document.getElementById(id);
  const section=by('my-work'), list=by('my-work-list'), notice=by('my-work-notice'), reload=by('my-work-reload');
  const badge=by('my-work-badge'), told=by('my-work-told');
  let tenant='', role='', user='', epoch=0, reading=null;
  const node=(parent,tag,text,className)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(className)n.className=className;parent.append(n);return n;};
  const day=value=>value.slice(8,10)+'/'+value.slice(5,7)+'/'+value.slice(0,4);
  const hour=new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'});
  const when=value=>value.length===10 ? day(value) : hour.format(new Date(value));
  const sources={handover:'bàn giao tuần',complaint:'khiếu nại',quote:'yêu cầu báo giá',approval:'việc chờ duyệt',returned:'tài liệu khách trả lại',post:'bài chờ đăng',meeting:'việc sau họp'};
  const names={
    handover:r=>'Nhận bàn giao '+r.packages.length+' việc trễ, tuần '+day(r.week),
    complaint:r=>(r.why==='named' ? 'Nhận ' : 'Giao người phụ trách cho ')+r.count+' khiếu nại trên trang «'+r.page+'»',
    quote:r=>'Trả lời yêu cầu báo giá '+(r.id.length>20 ? r.id.slice(0,8)+'…' : r.id),
    plan:r=>'Duyệt kế hoạch «'+r.subject+'»', spend_lock:()=>'Duyệt khóa chi', action:r=>'Cho phép chạy việc «'+r.subject+'»',
    optimization:r=>'Duyệt đề xuất cải thiện: '+r.subject, document:r=>'Duyệt tài liệu «'+r.subject+'»',
    returned:r=>'Sửa tài liệu «'+r.subject+'» theo yêu cầu của khách',
    post:r=>(r.overdue ? 'Chưa xác nhận đã đăng «' : 'Đăng bài «')+r.subject+'», hẹn '+when(r.publish_at),
    meeting:r=>'Việc sau họp: '+r.subject,
  };
  const reasons={
    receiver:'Bạn được giao việc này trong bàn giao tuần', named:'Bạn được chọn phụ trách và chưa nhận', unowned:'Chưa ai phụ trách, người quản trị chọn người',
    owner_left:'Người được chọn không còn nhận việc được', assignee:'Bạn phụ trách yêu cầu này', approver:'Bạn có quyền duyệt và không phải người lập',
    last_editor:'Bạn là người soạn hoặc sửa gần nhất', editor_left:'Người soạn không còn nhận việc được, cần giao người sửa',
    poster:'Bạn là người đăng. Đăng xong thì dán liên kết', no_poster:'Bài chưa giao ai đăng', poster_left:'Người đăng không còn nhận việc được',
    meeting:'Bạn được giao việc này sau họp',
  };

  function count(text,words) {
    badge.textContent=text;badge.hidden=!text;
    told.textContent=words;
  }
  function clear() {
    list.replaceChildren();notice.textContent='';count('','');
  }
  function draw(page) {
    clear();
    const unread=page.unread.map(name=>sources[name]), total=page.count;
    for(const row of page.items) {
      const item=node(list,'li',null,'item'), body=node(item,'div');
      const title=names[row.kind](row);
      if(row.source) {
        const query=new URLSearchParams();
        for(const key of ['brand','campaign','area','week','card'])if(row.source[key])query.set(key,row.source[key]);
        const link=node(body,'a',title);
        link.href='#/'+row.source.screen+'?'+query;
        if(row.kind==='quote')link.addEventListener('click',event=>{
          if(event.ctrlKey || event.metaKey || event.shiftKey || event.altKey)return;
          event.preventDefault();openDesk(query);
        });
      } else {
        node(body,'strong',title);
        node(body,'small','AMC chưa có màn để giao hoặc nhận khiếu nại này.');
      }
      node(body,'small',[row.campaign || row.brand,reasons[row.why]].filter(Boolean).join(' · '));
      const due=node(item,'span',row.deadline ? (row.overdue ? 'Quá hạn ' : 'Hạn ')+when(row.deadline) : 'Chưa đặt hạn','state-chip');
      if(row.overdue)due.dataset.tone='attention';
    }
    if(total>page.items.length)node(list,'li','Còn '+(total-page.items.length)+' việc nữa. Làm xong các việc trên, danh sách sẽ hiện tiếp.','empty');
    if(unread.length)notice.textContent='Chưa đọc được phần '+unread.join(', ')+'. Danh sách có thể còn thiếu.';
    else if(!total)node(list,'li','Không có việc nào chờ bạn.','empty');
    if(unread.length)count(total ? total+'+' : '?',(total ? 'Ít nhất '+total+' việc chờ bạn' : 'Chưa đọc được việc chờ bạn'));
    else if(total)count(String(total),total+' việc chờ bạn');
  }

  const load=()=>reading=read();
  async function read() {
    if(section.hidden)return;
    const ticket=++epoch;
    section.setAttribute('aria-busy','true');
    try {
      const page=await api('/api/tenants/'+encodeURIComponent(tenant)+'/my-work');
      if(ticket===epoch)draw(page);
    } catch {
      if(ticket!==epoch)return;
      clear();
      notice.textContent='Chưa đọc được việc chờ bạn. Bấm Đọc lại để thử lại.';
      count('?','Chưa đọc được việc chờ bạn');
    } finally {if(ticket===epoch)section.removeAttribute('aria-busy');}
  }
  reload.onclick=load;
  new MutationObserver(()=>{if(document.body.dataset.screen==='overview')load();}).observe(document.body,{attributes:true,attributeFilter:['data-screen']});
  // The overview opens with its rows in place, so nothing below them jumps; a slow answer does not keep the page closed.
  const first=()=>Promise.race([reading,new Promise(done=>setTimeout(done,1500))]);
  return {load,first,scope(t,r,u) {
    if(t!==tenant || r!==role || u!==user)clear();
    tenant=t || '';role=r || '';user=u || '';
    epoch++;
    section.hidden=!tenant || !Object.hasOwn(amcStaff.roles,role);
    section.removeAttribute('aria-busy');
    load();
  }};
}
