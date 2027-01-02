/* One sheet of paper on its own: a copy of the page is all that is printed. The claim sheets for Sales print this way too. */
function printSheet(page) {
  document.getElementById('weekly-print')?.remove();
  const copy=document.createElement('div');copy.id='weekly-print';copy.append(page.cloneNode(true));document.body.append(copy);
  document.body.dataset.weeklyPrint='true';
  addEventListener('afterprint',()=>{copy.remove();delete document.body.dataset.weeklyPrint;},{once:true});
  window.print();
}
/* The weekly report of one campaign (WF-18). An approver reads the figures of an ended week, names the next actions and saves a revision;
   the customer opens the shared text. Both see the same sheet, laid out from the text that was approved, and print it on its own.
   Every text is written with textContent. A reload never touches what is being typed. */
function createWeeklyReport(section, reader, api) {
  const node=(parent,tag,text,name)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(name)n.className=name;parent.append(n);return n;};
  const button=(parent,label,run,name)=>{const b=node(parent,'button',label,name);b.type='button';b.onclick=run;return b;};
  const ROLES={owner:'Chủ doanh nghiệp',admin:'Quản trị viên',editor:'Biên tập viên',client_viewer:'Phía khách hàng'};
  const STATES={editing:'chưa gửi duyệt',awaiting_qa:'chờ người khác duyệt',returned_by_qa:'người duyệt trả lại',qa_approved:'đã duyệt, chưa gửi khách',
    with_customer:'đã gửi, chờ khách trả lời',customer_deadline_passed:'đã gửi, quá hạn khách chưa trả lời',customer_approved:'khách đã duyệt',
    returned_by_customer:'khách trả lại',share_cancelled:'đã hủy bản gửi khách'};
  const REFUSED={'A weekly report is saved once its week has ended':'Tuần này chưa kết thúc nên chưa lưu được báo cáo.',
    'The report or its figures changed; read them again':'Số liệu hoặc số bản vừa thay đổi, số mới đã hiện ở trên. Hãy đọc lại rồi lưu.',
    'The owner of an action is a member of staff who may write or a reader of this customer':'Có người nhận việc không còn quyền trong khách hàng này. Hãy chọn người khác.',
    'The day of an action cannot lie in the past':'Hạn xong của một việc đã qua. Hãy chọn từ hôm nay trở đi.',
    'Nothing changed since the last revision':'Số liệu và việc làm tiếp giống hệt bản đang dùng nên không cần bản mới.'};
  const why=error=>REFUSED[error.message]||error.message;
  let tenant='', user='', campaigns=[], campaign='', week='', data=null, view=null, epoch=0;
  const url=path=>'/api/tenants/'+encodeURIComponent(tenant)+'/'+path;
  const day=value=>value.slice(8)+'/'+value.slice(5,7)+'/'+value.slice(0,4);

  function sheet(host,title,text) {
    host.replaceChildren();
    const page=node(host,'article',null,'weekly-sheet');
    node(page,'h4',title);
    let list=null;
    for(const line of text.split('\n')) {
      if(!line){list=null;continue;}
      if(line.startsWith('- ')) {
        list ||= node(page,'ul');
        const item=node(list,'li'), cut=line.lastIndexOf(' Nguồn: '), colon=line.indexOf(': ');
        if(colon<0 || cut<colon){item.textContent=line.slice(2);continue;}
        node(item,'span',line.slice(2,colon+1)+' ');node(item,'strong',line.slice(colon+2,cut).replace(/\.$/,''));node(item,'small',line.slice(cut+1));
      } else if(line===line.toLocaleUpperCase('vi')) {list=null;node(page,'h5',line);}
      else {list=null;node(page,'p',line);}
    }
    return page;
  }

  function weeks() {  // the server counts weeks in Viet Nam time
    const now=new Date(Date.now()+7*3600e3), back=(now.getUTCDay()+6)%7;
    return Array.from({length:12},(_,n)=>new Date(Date.UTC(now.getUTCFullYear(),now.getUTCMonth(),now.getUTCDate()-back-7*(n+1))).toISOString().slice(0,10));
  }
  function build() {
    section.replaceChildren();data=null;
    const head=node(section,'h3','Báo cáo tuần cho khách');head.id='weekly-report-title';
    node(section,'p','Số liệu lấy từ sổ của chiến dịch. Bạn ghi việc làm tiếp, lưu bản báo cáo, rồi một người khác duyệt trước khi gửi khách.');
    const bar=node(section,'div',null,'weekly-bar');
    const pick=(label,options,value,change)=>{const s=node(node(bar,'label',label),'select');s.setAttribute('aria-label',label);
      s.append(...options.map(([id,name])=>new Option(name,id)));if(value)s.value=value;s.onchange=()=>change(s.value);return s;};
    const choice=pick('Chiến dịch báo cáo',campaigns.map(c=>[c.id,c.name]),campaign,value=>{campaign=value;restart();});
    const list=weeks();if(!list.includes(week))week=list[0];
    const period=pick('Kỳ báo cáo',list.map(w=>[w,'Tuần từ thứ Hai '+day(w)]),week,value=>{week=value;restart();});
    const shown=pick('Lịch sử bản',[],'',()=>draw());
    const status=node(section,'p','','weekly-status');status.setAttribute('role','status');
    const again=button(section,'Tải lại',()=>load(),'secondary');again.hidden=true;
    const page=node(section,'div',null,'weekly-page'), tools=node(section,'div',null,'weekly-tools'), form=node(section,'form');
    form.hidden=tools.hidden=true;
    button(tools,'In báo cáo',()=>printSheet(page.firstChild),'secondary');
    const link=node(tools,'a','Mở phần phê duyệt');link.href='#/reviews';
    view={choice,period,shown,status,again,page,tools,form,rows:null};
  }
  function restart() {view.form.hidden=view.tools.hidden=true;view.form.replaceChildren();view.rows=null;view.page.replaceChildren();view.shown.replaceChildren();data=null;void load();}
  function draw() {
    const saved=data.revisions.find(r=>r.id===view.shown.value);
    sheet(view.page,saved?saved.title:'Báo cáo tuần từ '+day(data.week)+' (chưa lưu)',saved?saved.text:data.text);
    view.tools.hidden=false;
  }
  function tell() {
    const parts=[], n=data.revision;
    if(!n)parts.push('Tuần này chưa có bản báo cáo nào được lưu.');
    else {
      parts.push('Bản '+n+': '+(STATES[data.state]||data.state)+'.');
      if(data.decision?.note)parts.push('Ý kiến của khách: '+data.decision.note);
      if(data.stale)parts.push('Số liệu của tuần đã đổi sau bản '+n+': '+data.changes.map(c=>c.label+' ('+(c.before_said||'chưa có')+' → '+(c.after_said||'không còn')+')').join('; ')+'. Hãy lưu bản mới.');
      if(data.edited)parts.push('Nội dung bản '+n+' đã bị sửa tay nên không duyệt được. Hãy lưu bản mới từ sổ.');
    }
    view.status.textContent=parts.join(' ');
  }

  function row(action={}) {
    const box=node(view.rows,'fieldset',null,'weekly-action'), put=(label,tag)=>{const c=node(node(box,'label',label),tag);c.required=true;return c;};
    node(box,'legend','Việc làm tiếp');
    const what=put('Việc cần làm','textarea'), owner=put('Người chịu trách nhiệm','select'), name=put('Tên ghi trên báo cáo','input'), due=put('Hạn xong','input');
    what.minLength=3;what.maxLength=300;what.rows=2;name.minLength=2;name.maxLength=80;due.type='date';
    what.value=action.what||'';name.value=action.owner_name||'';due.value=action.due||'';
    owner.append(new Option('Chọn người',''),...Object.entries(data.people).map(([id,p])=>new Option((p.email?p.email+' · ':'')+(ROLES[p.role]||p.role),id)));
    owner.value=action.owner_id||'';
    button(box,'Bỏ việc này',()=>{if(view.rows.children.length>1){box.remove();view.rows.querySelector('textarea').focus();}},'secondary');
    return what;
  }
  function compose() {
    const form=view.form, keys=new Map();
    form.replaceChildren();
    node(form,'h4','Việc làm tiếp và lưu báo cáo');
    view.rows=node(form,'div');
    const last=data.revisions[0]?.actions;
    if(last)last.forEach(row);else row({what:data.suggestion||''});
    button(form,'Thêm việc',()=>{if(view.rows.children.length<10)row().focus();},'secondary');
    view.reasonBox=node(form,'label','Vì sao cần bản mới (khách đọc được lý do này)');
    view.reason=node(view.reasonBox,'textarea');view.reason.maxLength=400;view.reason.rows=2;
    view.save=node(form,'button','');view.save.type='submit';
    const note=node(form,'p','','weekly-note');note.setAttribute('role','status');
    form.onsubmit=async event=>{
      event.preventDefault();
      const mine=view, rows=view.rows, body={week:data.week,expected_revision:data.revision,expected_digest:data.digest,reason:data.revision?view.reason.value:'',
        actions:[...view.rows.children].map(box=>{const [what,owner,name,due]=box.querySelectorAll('textarea,select,input');
          return {what:what.value,owner_id:owner.value,owner_name:name.value,due:due.value};})};
      const gone=()=>mine!==view || rows!==mine.rows;  // another week, campaign or account; a refresh of the figures is not
      const same=JSON.stringify(body);if(!keys.has(same))keys.set(same,crypto.randomUUID());
      view.save.disabled=true;note.textContent='Đang lưu…';
      let made;
      try {made=await api(url('campaigns/'+encodeURIComponent(campaign)+'/weekly-reports'),'POST',{key:keys.get(same),...body});}
      catch(error) {
        if(gone())return;
        note.textContent='Chưa lưu được: '+why(error)+' Nội dung bạn đã nhập vẫn còn.';view.save.disabled=false;
        if(error.status===409)await load();
        return;
      }
      let sent=true;
      try {await api(url('deliverables/'+encodeURIComponent(made.deliverable_id)+'/submit'),'POST');} catch {sent=false;}
      if(gone())return;
      form.replaceChildren();view.rows=null;view.shown.replaceChildren();
      await load();
      view.status.textContent+=sent?' Đã lưu và gửi người khác duyệt.':' Đã lưu nhưng chưa gửi duyệt được. Hãy gửi ở phần phê duyệt.';
    };
  }

  async function load() {
    if(!view || !campaign || document.body.dataset.screen!=='campaigns')return;
    const ticket=++epoch, mine=view;
    section.setAttribute('aria-busy','true');mine.again.hidden=true;
    if(!data)mine.status.textContent='Đang tải số liệu của tuần…';
    try {
      const found=await api(url('campaigns/'+encodeURIComponent(campaign)+'/weekly-reports/'+week));
      if(ticket!==epoch || mine!==view)return;
      data=found;
      const before=mine.shown.value;
      mine.shown.replaceChildren(new Option('Số liệu lúc này',''),...data.revisions.map(r=>new Option('Bản '+r.revision+' đã lưu',r.id)));
      mine.shown.value=before||(data.revisions.length && !data.stale && !data.edited?data.revisions[0].id:'');
      if(mine.shown.selectedIndex<0)mine.shown.value='';
      draw();tell();
      if(!mine.rows)compose();
      mine.save.textContent='Lưu bản '+(data.revision+1)+' và gửi duyệt';
      mine.reasonBox.hidden=!data.revision;mine.reason.required=!!data.revision;mine.form.hidden=false;
    } catch(error) {
      if(ticket!==epoch || mine!==view)return;
      mine.status.textContent='Chưa tải được số liệu của tuần: '+error.message;mine.again.hidden=false;
    } finally {if(ticket===epoch)section.removeAttribute('aria-busy');}
  }

  async function shared() {
    const ticket=++epoch;
    reader.hidden=false;reader.replaceChildren();
    const title=node(reader,'h3','Báo cáo tuần');title.id=reader.id+'-title';
    const status=node(reader,'p','Đang tải báo cáo…');status.setAttribute('role','status');
    try {
      const rows=(await api(url('reviews?limit=100'))).filter(r=>r.title.startsWith('Báo cáo tuần '));
      if(ticket!==epoch)return;
      status.textContent=rows.length?'Mở một bản để đọc hoặc in. Bạn trả lời ở phần duyệt nội dung trên trang này.':'Chưa có báo cáo tuần nào được gửi cho bạn.';
      const list=node(reader,'ul',null,'weekly-list'), page=node(reader,'div',null,'weekly-page'), tools=node(reader,'div',null,'weekly-tools');
      tools.hidden=true;button(tools,'In báo cáo',()=>printSheet(page.firstChild),'secondary');
      let asked=0;
      const old=r=>rows.some(o=>o.deliverable_id===r.deliverable_id && o.version>r.version)?' (đã có bản mới)':r.status==='cancelled'?' (đã rút lại, chờ bản mới)':'';
      for(const r of rows)button(node(list,'li'),r.title+' · phiên bản '+r.version+old(r),async()=>{
        const mine=++asked;
        try {
          const item=await api(url('reviews/'+encodeURIComponent(r.id)));
          if(ticket!==epoch || mine!==asked)return;
          const paper=sheet(page,item.title,item.preview);tools.hidden=false;
          paper.tabIndex=-1;paper.focus();
        } catch(error) {if(ticket===epoch && mine===asked)status.textContent='Chưa mở được báo cáo: '+error.message;}
      },'secondary');
    } catch(error) {
      if(ticket!==epoch)return;
      status.textContent='Chưa tải được báo cáo: '+error.message;button(reader,'Thử lại',shared);
    }
  }

  function reset() {epoch++;tenant=user=campaign=week='';campaigns=[];data=view=null;for(const host of [section,reader]){host.replaceChildren();host.hidden=true;}}
  async function show(t,role,list,who) {
    if(role==='client_viewer'){section.hidden=true;tenant=t;await shared();return;}
    reader.hidden=true;
    if(role!=='owner' && role!=='admin'){reset();return;}
    const names=JSON.stringify(list.map(c=>[c.id,c.name])), same=view && t===tenant && who===user && names===JSON.stringify(campaigns.map(c=>[c.id,c.name]));
    tenant=t;user=who;campaigns=list;section.hidden=false;
    if(!same) {
      const asked=new URLSearchParams(location.hash.split('?')[1]).get('campaign');
      if(!list.some(c=>c.id===campaign))campaign=(list.find(c=>c.id===asked)||list[0])?.id||'';
      epoch++;build();
      if(!campaign)view.status.textContent='Chưa có chiến dịch nào.';
    }
    await load();
  }
  addEventListener('hashchange',()=>queueMicrotask(()=>{if(view && !data)void load();}));
  return {show,reset};
}
