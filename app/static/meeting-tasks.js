/* Work that comes out of a meeting (C9). The notes stay in this page: the server reads them, forgets them, and keeps only the sentence of a
   task somebody accepted. Each proposal is decided on its own; there is no button for all of them. A person or a day the words leave open
   stays empty until somebody chooses it or says that it is still open. Every text is written with textContent. */
function createMeetingTasks(api, mayLeave, cardMade) {
  const by=id=>document.getElementById(id);
  const root=by('meeting-tasks'), picker=by('meeting-tasks-brand'), fresh=by('meeting-tasks-new'), form=by('meeting-tasks-form'), told=by('meeting-tasks-read-notice'),
    result=by('meeting-tasks-result'), notice=by('meeting-tasks-notice'), list=by('meeting-tasks-list'), press=form.querySelector('button'), {day:met,text:box}=form.elements;
  const REASONS={question:'Câu hỏi',undecided:'Chưa chốt',negated:'Có ý không làm',condition:'Còn điều kiện',suggestion:'Mới là gợi ý',done:'Đã làm rồi',later:'Câu sau nói lại ý này'};
  const CHANNELS={facebook:'Facebook',instagram:'Instagram',tiktok:'TikTok',youtube:'YouTube',zalo:'Zalo',linkedin:'LinkedIn',website:'Trang web'};
  const CARDS={idea:'Ý tưởng',writing:'Đang viết',waiting:'Chờ duyệt',approved:'Đã duyệt',scheduled:'Đã lên giờ',dropped:'Bỏ'};
  const WEEKDAYS=['Chủ nhật','Thứ hai','Thứ ba','Thứ tư','Thứ năm','Thứ sáu','Thứ bảy'];
  const said=[['changed since','Người khác vừa đổi việc này. Danh sách đã được đọc lại.'],['already a task','Câu này đã là một việc trong danh sách.'],['lies ahead','Ngày họp chưa tới. Hãy xem lại ngày họp.'],
    ['before the meeting','Hạn phải từ ngày họp trở đi.'],['do not hold','Tên đồng nghiệp hoặc ghi chép vừa đổi. Hãy bấm «Tìm việc» để đọc lại.'],['is closed','Việc đã đóng. Mở lại trước khi sửa.'],
    ['hands the task','Chỉ người làm hoặc người quản trị giao việc này cho người khác được.'],['in charge or','Chỉ người làm hoặc người quản trị đóng và mở lại được việc này.'],['post board','Việc này là một thẻ bài. Hãy làm ở Lịch biên tập.'],['already there','Việc đã ở trạng thái này.']];
  let tenant='', role='', user='', brands=[], turn=0, asked=0, loaded='', left=0, today='';
  const add=(parent,tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;parent.append(n);return n;};
  const button=(parent,text,cls,act)=>{const b=add(parent,'button',text,cls);b.type=act ? 'button' : 'submit';if(act)b.onclick=act;return b;};
  const url=rest=>'/api/tenants/'+encodeURIComponent(tenant)+'/clients/'+encodeURIComponent(brands.find(b=>b.id===picker.value).client_id)+'/brands/'+encodeURIComponent(picker.value)+'/meeting-tasks'+rest;
  const writes=()=>['editor','admin','owner'].includes(role), approves=()=>['admin','owner'].includes(role);
  const date=value=>value.slice(8,10)+'/'+value.slice(5,7)+'/'+value.slice(0,4);
  const named=value=>WEEKDAYS[new Date(value+'T00:00:00Z').getUTCDay()]+' '+date(value);
  const problem=e=>said.find(([part])=>e.message.includes(part))?.[1] || (e.status===404 ? 'Không làm được: người này không còn nhận việc được, hoặc bạn không còn quyền.'
    : e.status===422 ? 'Có ô chưa đúng. Tên việc dài tối đa 160 ký tự, trên một dòng.' : 'Không làm được: '+e.message);
  const calendar=()=>new Date(Date.now()+7*36e5).toISOString().slice(0,10);  // the day in Vietnam, in a browser of any zone

  /* The three things a task needs. What is missing is asked for; «điền sau» is a choice of its own, never a silence. */
  function fields(parent,item,first) {
    const grid=add(parent,'div',null,'meeting-fields'), el={};
    const cell=(wide='')=>add(grid,'div',null,wide);
    const label=(box,text,tag,extra)=>Object.assign(add(add(box,'label',text),tag),extra);
    const note=(box,text,control)=>{if(!text)return;const p=add(box,'p',text);p.id='meeting-help-'+crypto.randomUUID();control.setAttribute('aria-describedby',p.id);};
    el.title=label(cell('meeting-wide'),'Việc','input',{type:'text',required:true,maxLength:160,value:item.title});
    const who=cell(), when=cell();
    el.person=amcStaff.pick(who,'Người làm',{first:'Chưa chọn người'});el.person.required=false;el.person.value=item.person_id || '';
    note(who,[item.person_note,item.people?.length ? 'Có thể là: '+item.people.map(id=>amcStaff.name(id)).join('; ')+'.' : ''].filter(Boolean).join(' ')
      || (first && !item.person_id ? 'Ghi chép chưa nói rõ ai làm.' : ''),el.person);
    el.due=label(when,'Hạn','input',{type:'date',min:item.meeting_day,max:'2099-12-31',value:item.due || ''});
    note(when,item.due_note || (first && !item.due ? 'Ghi chép chưa nói hạn.' : ''),el.due);
    if(item.dues?.length) {
      const days=add(when,'div',null,'meeting-days');days.setAttribute('role','group');days.setAttribute('aria-label','Chọn hạn');
      const mark=()=>{for(const b of days.children)b.setAttribute('aria-pressed',String(b.dataset.day===el.due.value));};
      for(const value of item.dues)button(days,named(value),'secondary',()=>{el.due.value=value;el.due.dispatchEvent(new Event('input',{bubbles:true}));}).dataset.day=value;
      el.due.addEventListener('input',mark);mark();
    }
    return {...el,grid,cell,label};
  }
  /* Sends the form once; with a person or a day missing it asks first and offers to leave it open. */
  function decides(box,el,go,text,send) {
    const answer=add(box,'p');answer.setAttribute('role','status');
    const save=button(go,text), later=button(go,text+', điền sau','secondary',()=>submit(true));
    let key='', busy=false;
    later.hidden=true;
    box.addEventListener('input',()=>{key='';later.hidden=true;answer.textContent='';});
    async function submit(open) {
      if(busy || !box.reportValidity())return;
      const missing=[['person','người làm'],['due','hạn']].filter(([name])=>!el[name].value);
      if(missing.length && !open) {
        answer.textContent='Chưa có '+missing.map(([,words])=>words).join(' và ')+'. Hãy điền, hoặc bấm «'+later.textContent+'».';
        later.hidden=false;el[missing[0][0]].focus();return;
      }
      const mine=turn;
      busy=save.disabled=later.disabled=true;key=key || crypto.randomUUID();
      try {
        await send({key,title:el.title.value,person_id:el.person.value || null,due:el.due.value || null,unanswered:missing.map(([name])=>name)},mine);
      } catch(e) {
        if(mine!==turn)return;
        answer.textContent=problem(e);save.disabled=later.disabled=false;save.focus();
        if(e.message.includes('changed since'))await load(problem(e));
      }
      busy=save.disabled=later.disabled=false;
    }
    box.onsubmit=event=>{event.preventDefault();submit(false);};
  }

  /* --- the proposals of one reading --- */
  function settled() {
    if(--left>0)return;
    form.dispatchEvent(new CustomEvent('amc-saved',{bubbles:true}));  // every proposal is decided, so these words hold nothing that could be lost
    told.textContent='Đã xem hết các đề xuất.';
  }
  function shut(slot,chip,words) {
    slot.replaceChildren();
    const row=add(slot,'div',null,'meeting-head');
    add(row,'span',chip,'state-chip');add(row,'p',words,'meeting-words').tabIndex=-1;
    return row;
  }
  function next(slot) {
    const open=[...result.querySelectorAll('.meeting-proposal form')].find(f=>slot.compareDocumentPosition(f) & Node.DOCUMENT_POSITION_FOLLOWING);
    (open ? open.closest('.meeting-proposal').querySelector('h4') : slot.querySelector('.meeting-words'))?.focus();
  }
  function proposal(slot,item,notes,name) {
    slot.replaceChildren();
    const head=add(slot,'div',null,'meeting-head'), title=add(head,'h4',name);title.tabIndex=-1;
    if(item.reason){const chip=add(head,'span',REASONS[item.reason],'state-chip');chip.dataset.tone='attention';}
    add(slot,'blockquote','«'+item.quote+'»','meeting-quote');
    const box=add(slot,'form'), el=fields(box,{...item,meeting_day:notes.meeting_day},true);
    const into=el.label(el.cell(),'Đưa vào','select',{}), at=el.cell(), channel=el.label(at,'Kênh của bài','select',{});
    into.add(new Option('Việc sau họp','list'));into.add(new Option('Thẻ ở Lịch biên tập','post'));into.value=item.post ? 'post' : 'list';
    channel.add(new Option('Chọn kênh',''));
    for(const [id,text] of Object.entries(CHANNELS))channel.add(new Option(text,id));
    channel.value=item.channel || '';
    const place=()=>{at.hidden=into.value!=='post';channel.required=!at.hidden;};
    into.onchange=place;place();
    const go=add(box,'div',null,'meeting-go');
    decides(box,el,go,'Nhận việc này',async(body,mine)=>{
      const made=await api(url(''),'POST',{...body,...notes,quote:item.quote,despite:item.reason,into:into.value,channel:at.hidden ? null : channel.value});
      if(mine!==turn)return;
      shut(slot,'Đã nhận',made.title);settled();next(slot);
      if(made.card_id)cardMade();
      await load('Đã nhận «'+made.title+'».'+(made.card_id ? ' Thẻ bài nằm ở Lịch biên tập.' : ''));
    });
    button(go,'Bỏ','secondary',()=>{
      const kept=[...slot.childNodes];
      const row=shut(slot,'Đã bỏ','Không lưu gì từ câu này.');settled();
      button(row,'Lấy lại','secondary',()=>{left++;slot.replaceChildren(...kept);title.focus();});
      next(slot);
    });
  }
  function draw(page,notes) {
    result.replaceChildren();
    const work=page.items.filter(i=>!i.reason), apart=page.items.filter(i=>i.reason);
    left=work.filter(i=>!i.task_id).length;
    told.textContent=(work.length ? 'Tìm thấy '+work.length+' câu giống việc. Hãy xem từng việc.' : 'Không thấy câu nào giống việc.')
      +(page.others ? ' '+page.others+' câu khác không giống việc.' : '')+(page.too_long ? ' '+page.too_long+' câu quá dài nên chưa đọc. Hãy xuống dòng từng ý rồi tìm lại.' : '');
    if(page.items.length) {
      const look=add(result,'details');add(look,'summary','Xem ghi chép, câu giống việc được tô');
      const words=add(look,'p',null,'meeting-notes'), text=Array.from(page.text), part=(from,to)=>text.slice(from,to).join('');
      let at=0;
      for(const item of work){words.append(part(at,item.start));add(words,'mark',part(item.start,item.end));at=item.end;}  // the server says where, counted in characters
      words.append(part(at));
    }
    work.forEach((item,n)=>{
      const slot=add(result,'section',null,'meeting-proposal'), name='Đề xuất '+(n+1)+' trên '+work.length;slot.setAttribute('aria-label',name);
      if(item.task_id)shut(slot,'Đã nhận trước đây','«'+item.quote+'»');else proposal(slot,item,notes,name);
    });
    if(!apart.length)return;
    add(result,'h3','Câu không tự thành việc');
    add(result,'p','Các câu này hỏi, gợi ý, còn bỏ ngỏ hoặc nói không làm. Chỉ lập việc khi bạn chắc.');
    for(const item of apart) {
      const slot=add(result,'section',null,'meeting-proposal');slot.setAttribute('aria-label',REASONS[item.reason]);
      if(item.task_id){shut(slot,'Đã nhận trước đây','«'+item.quote+'»');continue;}
      const row=shut(slot,REASONS[item.reason],'«'+item.quote+'»');
      button(row,'Vẫn lập việc','secondary',()=>{left++;proposal(slot,item,notes,'Lập việc từ câu này');slot.querySelector('h4').focus();})
        .setAttribute('aria-label','Vẫn lập việc từ câu: '+item.quote.slice(0,80));
    }
    if(!left)form.dispatchEvent(new CustomEvent('amc-saved',{bubbles:true}));
  }
  form.onsubmit=async event=>{
    event.preventDefault();
    if(press.disabled || result.hasChildNodes() && !await mayLeave({within:result}))return;
    const mine=turn, notes={text:box.value,meeting_day:met.value};
    press.disabled=picker.disabled=true;told.textContent='Đang đọc…';
    try {
      const [page]=await Promise.all([api(url('/readings'),'POST',notes),amcStaff.ready()]);
      if(mine!==turn)return;
      draw(page,notes);told.focus();
    } catch(e){if(mine===turn)told.textContent=(e.status===422 ? 'Ghi chép cần từ 10 đến 20.000 ký tự và một ngày họp đúng.' : problem(e))+' Ghi chép vẫn còn ở ô trên.';}
    finally {press.disabled=picker.disabled=false;}
  };
  form.addEventListener('input',()=>{if(result.hasChildNodes())told.textContent='Bạn đã sửa ghi chép hoặc ngày họp. Bấm «Tìm việc» để đọc lại.';});

  /* --- the list after the meeting --- */
  function row(parent,task) {
    const card=Boolean(task.card_id), open=task.state==='open', mine=approves() || task.person_id===user;
    const box=add(parent,'article',null,'meeting-task'), head=add(box,'div',null,'meeting-head'), title=add(head,'h4',task.title);
    box.dataset.id=task.task_id;title.tabIndex=-1;
    if(card)add(head,'span','Lịch biên tập: '+CARDS[task.card_state],'state-chip');
    else if(!open)add(head,'span',task.state==='done' ? 'Đã xong' : 'Đã bỏ','state-chip');
    if(open || task.due) {
      const late=open && task.due && task.due<today, due=add(head,'span',task.due ? (late ? 'Quá hạn ' : 'Hạn ')+date(task.due) : 'Chưa có hạn','state-chip');
      if(late || open && !task.due)due.dataset.tone='attention';
    }
    const person=add(head,'span',amcStaff.name(task.person_id,'Chưa có người làm'),'state-chip');
    if(open && !task.person_id)person.dataset.tone='attention';
    add(box,'blockquote','«'+task.quote+'»','meeting-quote');
    add(box,'p','Họp ngày '+date(task.meeting_day)+' · '+amcStaff.author(task.accepted_by)+' nhận'+(task.despite ? ' · câu gốc: '+REASONS[task.despite].toLowerCase() : ''));
    if(card){if(open)add(box,'p','Sửa và làm tiếp ở Lịch biên tập, trên màn này.');return;}
    if(!writes())return;
    const go=add(box,'div',null,'meeting-go');
    const step=(text,to,cls,done)=>{const b=button(go,text,cls,async()=>{
      const now=turn;
      for(const other of go.querySelectorAll('button'))other.disabled=true;
      try {
        await api(url('/'+encodeURIComponent(task.task_id)+'/steps'),'POST',{key:crypto.randomUUID(),expected_revision:task.revision,to});
        if(now===turn)await load(done,true);
      } catch(e){if(now===turn)await load(problem(e),true);}
    });b.setAttribute('aria-label',text+': '+task.title);};
    if(!open){if(mine || task.state==='dropped' && task.by===user)step('Mở lại','open','secondary','Đã mở lại «'+task.title+'».');return;}
    if(mine)step('Đã xong','done','','Đã xong «'+task.title+'».');
    if(mine || task.accepted_by===user)step('Bỏ việc','dropped','secondary','Đã bỏ «'+task.title+'».');
    const more=add(box,'details'), summary=add(more,'summary','Sửa việc');summary.setAttribute('aria-label','Sửa việc: '+task.title);
    more.ontoggle=()=>{
      if(!more.open || more.querySelector('form'))return;
      const fixed=Boolean(task.person_id) && !mine, edit=add(more,'form'), el=fields(edit,{...task,person_note:fixed ? 'Chỉ người làm hoặc người quản trị giao việc này cho người khác được.' : ''},false), bar=add(edit,'div',null,'meeting-go');
      el.person.disabled=fixed;
      decides(edit,el,bar,'Lưu việc',async(body,now)=>{
        const made=await api(url('/'+encodeURIComponent(task.task_id)),'POST',{...body,expected_revision:task.revision});
        if(now!==turn)return;
        edit.dispatchEvent(new CustomEvent('amc-saved',{bubbles:true}));
        await load('Đã lưu «'+made.title+'».',true);
      });
    };
  }
  /* Reads the list again. What somebody is typing in it stays until they let it go. */
  async function load(message='',focus=false) {
    const mine=turn, ask=++asked;
    loaded=[tenant,user,role,picker.value].join('|');
    if(!picker.value)return;
    try {
      const [page]=await Promise.all([api(url('')),amcStaff.ready()]);
      if(mine!==turn || ask!==asked)return;
      if(list.querySelector('details[open] form') && !await mayLeave({within:list}))return;
      if(mine!==turn || ask!==asked)return;
      today=page.today;
      const order=t=>(t.due || '9999')+t.title, sorted=page.tasks.sort((a,b)=>order(a)<order(b) ? -1 : 1), open=sorted.filter(t=>t.state==='open'), closed=sorted.filter(t=>t.state!=='open');
      const shown=list.querySelector('.meeting-closed')?.open;
      list.replaceChildren();
      if(!sorted.length)add(list,'p',writes() ? 'Chưa có việc sau họp. Lập ở Dán ghi chép.' : 'Chưa có việc sau họp.','empty');
      else if(!open.length)add(list,'p','Không còn việc nào đang mở.','empty');
      for(const task of open)row(list,task);
      if(closed.length){const past=add(list,'details',null,'meeting-closed');past.open=Boolean(shown);add(past,'summary','Đã xong hoặc đã bỏ ('+closed.length+')');for(const task of closed)row(past,task);}
      notice.textContent=message;
      if(focus)notice.focus();
    } catch(e){if(mine===turn && ask===asked){loaded='';notice.textContent='Chưa đọc được việc sau họp. Bấm Đọc lại để thử lại.';}}
  }
  function clear() {turn++;loaded='';left=0;form.reset();result.replaceChildren();list.replaceChildren();told.textContent=notice.textContent='';press.disabled=picker.disabled=false;met.max=met.value=calendar();}
  const shown=()=>!root.hidden && !root.classList.contains('screen-off');
  function show() {if(shown() && loaded!==[tenant,user,role,picker.value].join('|'))load();}
  function scope(t,r,b,u) {
    if(t!==tenant || r!==role || u!==user)clear();
    tenant=t || '';role=r || '';user=u || '';brands=b || [];
    root.hidden=!tenant || !Object.hasOwn(amcStaff.roles,role);
    if(root.hidden){clear();picker.replaceChildren();return;}
    const before=picker.value;
    picker.replaceChildren(...brands.map(x=>new Option(x.name,x.id)));
    if(brands.some(x=>x.id===before))picker.value=before;
    if(picker.value!==before)clear();
    picker.dataset.kept=picker.value;
    by('meeting-tasks-none').hidden=brands.length>0;
    fresh.hidden=!writes() || !brands.length;
    loaded='';show();
  }
  async function change(brand) {
    picker.value=picker.dataset.kept;
    if(brand===picker.value)return true;
    if(!await mayLeave({within:root}))return false;
    picker.value=picker.dataset.kept=brand;
    clear();await load();
    return true;
  }
  picker.addEventListener('change',()=>change(picker.value));
  by('meeting-tasks-reload').addEventListener('click',()=>load('Đã đọc lại.'));
  new MutationObserver(show).observe(root,{attributes:true,attributeFilter:['class']});
  return {scope,
    /* A row of «Việc chờ bạn» leads here. */
    async follow(params) {
      if(root.hidden || params.get('area')!=='meeting' || !brands.some(b=>b.id===params.get('brand')) || !await change(params.get('brand')))return;
      root.scrollIntoView({block:'start'});
      root.tabIndex=-1;root.focus({preventScroll:true});
    }};
}
