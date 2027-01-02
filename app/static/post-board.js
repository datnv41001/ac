/* The post board of one brand (C1): what goes out, where, by whom and at what hour, as a board of states and as a week.
   «Đã duyệt» is never a place to move a card to: it follows from another person approving the text. «Đã đăng» belongs to the log of posts
   that really went out (C2), which adds its state to STATES and its column with it.
   A planned time carries the offset of Vietnam, and the day and the hour are read from its characters, never through the clock of the browser.
   Every text is written with textContent. What somebody typed outlives a refresh and a colleague who was faster. */
function createPostBoard(api, mayLeave) {
  const by=id=>document.getElementById(id);
  const root=by('post-board'), picker=by('post-board-brand'), channel=by('post-board-channel'), person=by('post-board-person'), fresh=by('post-board-new'),
    form=by('post-board-form'), notice=by('post-board-notice'), panel=by('post-board-card'), view=by('post-board-view'), tablist=by('post-board-tabs');
  const tabs=[...tablist.querySelectorAll('[role=tab]')], check=createPostCheck(api), manual=createManualPost(api);
  const STATES={idea:'Ý tưởng',writing:'Đang viết',waiting:'Chờ duyệt',approved:'Đã duyệt',scheduled:'Đã lên giờ',dropped:'Bỏ'};
  const CHANNELS={facebook:'Facebook',instagram:'Instagram',tiktok:'TikTok',youtube:'YouTube',zalo:'Zalo',linkedin:'LinkedIn',website:'Trang web'};
  const WAITS={due:'Tới giờ đăng',unconfirmed:'Chưa xác nhận'}; // a scheduled post without a link (D5)
  const WEEKDAYS=['Chủ nhật','Thứ hai','Thứ ba','Thứ tư','Thứ năm','Thứ sáu','Thứ bảy'];
  const said=[['changed since','Người khác vừa đổi bài này. Danh sách đã được đọc lại, hãy xem rồi làm lại.'],['another person','Bạn viết bản này, nên một người khác phải duyệt.'],
    ['not waiting','Bài này không còn chờ duyệt.'],['without a text','Bài chưa có chữ nên chưa gửi duyệt được.'],['Only an approved','Chỉ bài đã được duyệt mới lên giờ được.'],
    ['needs a time','Thêm giờ đăng trước khi chuyển sang «Đã lên giờ».'],['in the future','Bài đã lên giờ cần giờ đăng ở phía trước. Hãy chọn giờ khác.'],
    ['taken up again','Bài đã bỏ. Chuyển về «Ý tưởng» hoặc «Đang viết» trước khi sửa.'],['already there','Bài đã ở ô này.'],
    ['held by the checks','Bài đang bị giữ nên chưa lên giờ được. Mở bài và xem «Kiểm trước khi đăng» để biết chỗ cần sửa.']];
  let tenant='', role='', user='', brands=[], cards=[], today='', week='', tab='board', opened=null, edit=null, dragged=null, turn=0, asked=0, loaded='', built='';
  const add=(parent,tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;parent.append(n);return n;};
  const button=(parent,text,cls,act)=>{const b=add(parent,'button',text,cls);b.type=act ? 'button' : 'submit';if(act)b.onclick=act;return b;};
  const field=(parent,label,tag,extra)=>Object.assign(add(add(parent,'label',label),tag),extra || {});
  const url=rest=>'/api/tenants/'+encodeURIComponent(tenant)+'/clients/'+encodeURIComponent(brands.find(b=>b.id===picker.value).client_id)+'/brands/'+encodeURIComponent(picker.value)+'/post-board'+rest;
  const writes=()=>['editor','admin','owner'].includes(role);
  const problem=e=>said.find(([part])=>e.message.includes(part))?.[1] || ([401,403,404].includes(e.status)
    ? 'Không làm được: bài hoặc người làm không còn, hoặc bạn không còn quyền. Hãy đọc lại.' : 'Không làm được: '+e.message);

  /* Days are texts such as 2027-01-31; the arithmetic runs in UTC and never meets the zone of the browser. */
  const day=c=>c.publish_at?.slice(0,10) || '', hour=c=>c.publish_at?.slice(11,16) || '', vietnam=value=>value+':00+07:00';
  const later=(date,days)=>new Date(Date.parse(date+'T00:00:00Z')+days*864e5).toISOString().slice(0,10);
  const weekday=date=>new Date(date+'T00:00:00Z').getUTCDay(), monday=date=>later(date,-(weekday(date)+6)%7);
  const short=date=>date.slice(8,10)+'/'+date.slice(5,7), named=date=>WEEKDAYS[weekday(date)]+' '+short(date);
  const stamp=value=>new Date(value).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'});
  const late=c=>!c.posted_at && !['scheduled','dropped'].includes(c.state) && [c.due,day(c)].some(date=>date && date<today);
  const facts=c=>CHANNELS[c.channel]+(c.publish_at ? ' · đăng '+hour(c)+' '+named(day(c)) : ' · chưa có giờ đăng')+(c.due ? ' · hạn '+short(c.due) : '');

  function targets(c) {
    return Object.keys(STATES).filter(s=>s!==c.state && s!=='approved' && (s!=='waiting' || (c.has_text ?? c.text)) && (s!=='scheduled' || c.state==='approved' && c.publish_at));
  }
  function refusal(c,state) {
    if(state==='approved')return 'Không kéo vào «Đã duyệt» được. Một người khác mở bài và duyệt đúng bản chữ.';
    if(state==='waiting')return said[3][1];
    return c.state==='approved' ? said[5][1] : said[4][1];
  }
  async function move(c,body,done) {
    const mine=turn;
    try {
      await api(url('/'+encodeURIComponent(c.card_id)+'/steps'),'POST',{key:crypto.randomUUID(),expected_revision:c.revision,...body});
      if(mine===turn)await load(done,c.card_id);
    } catch(e) {
      if(mine!==turn)return;
      if(e.status===409)await load(problem(e),c.card_id);else notice.textContent=problem(e);
    }
  }
  const toState=(c,state)=>move(c,{to:state},'Đã chuyển «'+c.title+'» sang «'+STATES[state]+'».');
  const toTime=(c,value,extra='')=>move(c,{publish_at:vietnam(value)},'Đã xếp «'+c.title+'» vào '+value.slice(11)+' '+named(value.slice(0,10))+'.'+extra);

  /* The keyboard's way to do what dragging does. */
  function mover(parent,c) {
    const box=add(parent,'details',null,'post-move'), head=add(box,'summary','Chuyển sang…');
    head.setAttribute('aria-label','Chuyển sang… '+c.title);
    box.dataset.unsaved='never';
    box.ontoggle=()=>{
      if(!box.open || box.querySelector('form'))return;
      const state=add(box,'form'), to=field(state,'Trạng thái mới','select');
      for(const s of targets(c))to.add(new Option(STATES[s],s));
      button(state,'Chuyển','secondary');
      state.onsubmit=event=>{event.preventDefault();toState(c,to.value);};
      if(c.state==='approved' && !c.publish_at)add(box,'p',said[5][1]);
      if(c.state==='dropped')return;
      const time=add(box,'form'), at=field(time,'Ngày giờ đăng mới','input',{type:'datetime-local',required:true,min:'2000-01-01T00:00',max:'2099-12-31T23:59',value:c.publish_at?.slice(0,16) || ''});
      button(time,'Đổi giờ','secondary');
      time.onsubmit=event=>{event.preventDefault();toTime(c,at.value);};
    };
  }
  function droppable(box,act) {
    if(!writes())return;
    box.ondragover=event=>{if(dragged){event.preventDefault();box.classList.add('post-over');}};
    box.ondragleave=event=>{if(!box.contains(event.relatedTarget))box.classList.remove('post-over');};
    box.ondrop=event=>{event.preventDefault();box.classList.remove('post-over');const c=dragged;dragged=null;if(c)act(c);};
  }
  function tile(parent,c,inWeek) {
    const box=add(parent,'article',null,'post-tile');box.dataset.id=c.card_id;
    button(add(box,'h4'),c.title,'post-open',()=>openCard(c.card_id)).classList.add('secondary');
    add(box,'p',inWeek && c.publish_at ? hour(c)+' · '+CHANNELS[c.channel] : facts(c));
    add(box,'p',amcStaff.name(c.person_id,'Chưa giao'));
    if(inWeek)add(box,'span',STATES[c.state],'state-chip');
    if(c.posted_at)add(box,'span','Đã đăng '+c.posted_at.slice(11,16)+' '+short(c.posted_at)+', theo lời khai','state-chip'); // said in the log of posts (C2)
    if(WAITS[c.standing])add(box,'span',WAITS[c.standing],'state-chip').dataset.tone='attention';
    if(late(c))add(box,'span','Quá hạn','state-chip').dataset.tone='attention';
    if(!writes())return;
    mover(box,c);
    box.draggable=true;
    box.ondragstart=event=>{dragged=c;event.dataTransfer.setData('text/plain',c.title);event.dataTransfer.effectAllowed='move';};
    box.ondragend=()=>{dragged=null;};
  }

  function draw() {
    const shown=cards.filter(c=>(!channel.value || c.channel===channel.value) && (!person.value || (c.person_id || 'none')===person.value));
    view.replaceChildren();view.dataset.view=tab;
    view.setAttribute('aria-labelledby','post-board-tab-'+tab);
    for(const t of tabs){const on=t.dataset.tab===tab;t.setAttribute('aria-selected',String(on));t.tabIndex=on ? 0 : -1;}
    if(!shown.length){
      add(view,'p',cards.length ? 'Không có bài nào khớp bộ lọc.' : writes() ? 'Chưa có bài nào. Lập ở Thêm bài.' : 'Chưa có bài nào.','empty');
      if(!cards.length)return;
    }
    if(tab==='week')drawWeek(shown);
    else if(shown.length)for(const [state,title] of Object.entries(STATES)){
      const mine=shown.filter(c=>c.state===state), box=column(view,title+' ('+mine.length+')',mine);
      box.dataset.state=state;
      if(state==='approved')box.querySelector('h3').after(Object.assign(document.createElement('p'),{textContent:'Chỉ có khi một người khác duyệt đúng bản chữ.'}));
      droppable(box,c=>{if(c.state===state)return;if(targets(c).includes(state))toState(c,state);else notice.textContent=refusal(c,state);});
    }
  }
  function column(parent,title,mine,inWeek=false) {
    const box=add(parent,'section',null,'post-column');
    box.setAttribute('aria-label',title);add(box,'h3',title);
    for(const c of mine)tile(box,c,inWeek);
    return box;
  }
  function drawWeek(shown) {
    const bar=add(view,'div',null,'post-week'), go=(text,to)=>{button(bar,text,'secondary',()=>{week=to();draw();[...view.querySelectorAll('.post-week button')].find(b=>b.textContent===text).focus();});};
    go('Tuần trước',()=>later(week,-7));go('Tuần này',()=>monday(today));go('Tuần sau',()=>later(week,7));
    add(bar,'strong','Từ '+short(week)+' đến '+short(later(week,6))+'/'+later(week,6).slice(0,4)).setAttribute('aria-live','polite');
    const planned=shown.filter(c=>c.state!=='dropped'), days=add(view,'div',null,'post-days');
    for(let n=0;n<7;n++){
      const date=later(week,n), box=column(days,named(date),planned.filter(c=>day(c)===date),true);
      box.dataset.day=date;if(date===today)box.dataset.today='';
      droppable(box,c=>{if(day(c)!==date)toTime(c,date+'T'+(hour(c) || '09:00'),hour(c) ? '' : ' Bài chưa có giờ nên tạm để 09:00.');});
    }
    const open=planned.filter(c=>!c.publish_at);
    if(open.length)column(view,'Chưa có giờ đăng ('+open.length+')',open,true).classList.add('post-open-ended');
  }

  /* The fields of a card, for a new one and for one being edited. */
  function fields(box,c={}) {
    const el={title:field(box,'Tiêu đề','input',{required:true,maxLength:160,value:c.title || ''}), channel:field(box,'Kênh','select')};
    for(const [id,name] of Object.entries(CHANNELS))el.channel.add(new Option(name,id));
    el.channel.value=c.channel || 'facebook';
    el.person_id=amcStaff.pick(box,'Người làm',{first:'Chưa giao'});el.person_id.required=false;el.person_id.value=c.person_id || '';
    el.due=field(box,'Hạn viết xong','input',{type:'date',min:'2000-01-01',max:'2099-12-31',value:c.due || ''});
    el.publish_at=field(box,'Giờ đăng dự kiến (giờ Việt Nam)','input',{type:'datetime-local',min:'2000-01-01T00:00',max:'2099-12-31T23:59',value:c.publish_at?.slice(0,16) || ''});
    el.text=field(box,'Chữ bài','textarea',{rows:8,maxLength:10000,value:c.text || ''});
    return el;
  }
  const plain=(name,c)=>name==='publish_at' ? c.publish_at?.slice(0,16) || '' : c[name] || '';
  const values=el=>({title:el.title.value,channel:el.channel.value,text:el.text.value,person_id:el.person_id.value || null,due:el.due.value || null,publish_at:el.publish_at.value ? vietnam(el.publish_at.value) : null});
  function buildForm() {
    const key=[tenant,user,role].join('|');
    if(built===key)return;
    built=key;form.replaceChildren();
    if(!writes())return;
    const el=fields(form), save=button(form,'Thêm bài');
    let request='';
    form.oninput=()=>{request='';};
    form.onsubmit=async event=>{
      event.preventDefault();
      const mine=turn;
      request=request || crypto.randomUUID();save.disabled=picker.disabled=true;
      try {
        const made=await api(url(''),'POST',{key:request,...values(el)});
        if(mine!==turn)return;
        request='';form.reset();fresh.open=false;
        await load('Đã thêm «'+made.title+'» vào «'+STATES[made.state]+'».',made.card_id);
      } catch(e){if(mine===turn)notice.textContent=problem(e);}
      finally {save.disabled=picker.disabled=false;}
    };
  }

  /* The checks are worked out again whenever the card is read, for a record can change while the post does not (C5). */
  function recheck() {
    const place=url('/'+encodeURIComponent(opened.card_id));
    check.show(panel.querySelector('.post-check'),place,role);
    manual.show(panel.querySelector('.post-manual'),place,load);
  }
  function closeCard() {opened=edit=null;panel.replaceChildren();panel.hidden=true;}
  async function openCard(id) {
    if(opened && !await mayLeave({within:panel}))return;
    const mine=turn;
    try {
      const [c]=await Promise.all([api(url('/'+encodeURIComponent(id))),amcStaff.ready()]);
      if(mine!==turn)return;
      closeCard();panel.hidden=false;
      add(panel,'div',null,'post-head');add(panel,'div',null,'post-manual').hidden=true;add(panel,'div',null,'post-review');add(panel,'div',null,'post-check');
      if(writes())drawEdit(c);
      adopt(c);recheck();
      panel.querySelector('h3').focus();
    } catch(e){if(mine===turn)notice.textContent=problem(e);}
  }
  function drawEdit(c) {
    const more=add(panel,'details',null,'post-edit');
    more.open=c.state!=='waiting' || c.text_by===user;
    add(more,'summary','Sửa bài');
    const box=add(more,'form'), el=fields(box,c), gone=add(box,'p',null,'post-alert'), save=button(box,'Lưu bài'), answer=add(box,'p');
    gone.hidden=true;
    let request='';
    box.oninput=()=>{request='';answer.textContent='';};
    edit={more,el,save,gone};
    box.onsubmit=async event=>{
      event.preventDefault();
      const mine=turn, before=opened, sent=values(el);
      if(el.publish_at.value===plain('publish_at',before))sent.publish_at=before.publish_at;
      request=request || crypto.randomUUID();save.disabled=true;
      try {
        const made=await api(url('/'+encodeURIComponent(before.card_id)),'POST',{key:request,expected_revision:before.revision,...sent});
        if(mine!==turn || opened?.card_id!==before.card_id)return;
        gone.hidden=true;save.textContent='Lưu bài';
        adopt({...before,...made},sent);
        answer.textContent=made.state==='writing' && ['waiting','approved','scheduled'].includes(before.state)
          ? 'Đã lưu. Bản chữ đã đổi nên bài về «Đang viết» và cần duyệt lại.' : 'Đã lưu «'+made.title+'».';
        await load(answer.textContent);
      } catch(e) {
        if(mine!==turn || opened?.card_id!==before.card_id)return;
        if(e.status===409 && e.message.includes('changed since'))await overtaken(before);
        else notice.textContent=answer.textContent=problem(e);
      }
      request='';save.disabled=false;
    };
  }
  /* A colleague saved first. Fields nobody touched here take the new values, typed ones stay, and the person decides with both texts in view. */
  async function overtaken(before) {
    const mine=turn;
    try {
      const now=await api(url('/'+encodeURIComponent(before.card_id)));
      if(mine!==turn || opened?.card_id!==before.card_id)return;
      const {gone,save,el}=edit, clash=now.text!==before.text && el.text.value!==before.text && el.text.value!==now.text;
      adopt(now);
      gone.replaceChildren();gone.hidden=false;
      add(gone,'strong',amcStaff.author(now.by)+' vừa đổi bài này. Chữ bạn gõ vẫn còn nguyên, chưa được lưu.');
      if(clash){add(gone,'span','Bản mới của người kia:');add(gone,'q',now.text || '(không có chữ)','post-text');}
      save.textContent='Lưu thay bản mới';
      await load('Chưa lưu: người khác vừa đổi bài này. Xem khung dưới ô «Chữ bài» rồi lưu lại.');
      save.focus();
    } catch(e){if(mine===turn)notice.textContent=problem(e);}
  }
  /* Takes the newest state of the open card. `saved` are values that were just sent, so they count as untouched. */
  function adopt(c,saved=null) {
    const before=opened || c;
    opened=c;
    if(edit){
      edit.more.hidden=c.state==='dropped';
      for(const [name,el] of Object.entries(edit.el))if(el.value===plain(name,before) || saved && el.value===plain(name,saved))el.value=plain(name,c);
      if(saved)edit.more.dispatchEvent(new CustomEvent('amc-saved',{bubbles:true}));
    }
    const head=panel.querySelector('.post-head'), title=document.createElement('h3');
    head.replaceChildren(title);title.textContent=c.title;title.tabIndex=-1;
    add(head,'span',STATES[c.state],'state-chip');
    button(head,'Đóng','secondary',async()=>{
      if(!await mayLeave({within:panel}))return;
      const id=c.card_id;closeCard();focusCard(id);
    });
    add(head,'p',facts(c)+' · '+amcStaff.name(c.person_id,'chưa giao'));
    if(writes())mover(head,c);
    drawReview(c);
  }
  function drawReview(c) {
    const box=panel.querySelector('.post-review'), r=c.review, current=r && r.digest===c.digest;
    box.replaceChildren();
    if(current && ['approved','scheduled'].includes(c.state))add(box,'p',amcStaff.author(r.by)+' đã duyệt đúng bản chữ này lúc '+stamp(r.at)+'.');
    if(current && r.decision==='return' && c.state!=='waiting')add(box,'p',amcStaff.author(r.by)+' trả lại: '+r.note,'post-alert');
    if(c.state==='waiting')add(box,'p','Bản chờ duyệt, chữ do '+amcStaff.author(c.text_by)+' viết:');
    if(c.text && (c.state==='waiting' || c.state==='dropped' || !writes()))add(box,'blockquote',c.text,'post-text');
    if(c.state!=='waiting' || !writes())return;
    if(c.text_by===user){add(box,'p','Bạn viết bản này, nên một người khác duyệt.');return;}
    const form=add(box,'form'), note=field(form,'Điều cần sửa (ghi khi trả lại)','textarea',{rows:2,maxLength:400});
    const decide=async decision=>{
      const mine=turn;
      note.required=decision==='return';
      if(!form.reportValidity())return;
      for(const b of form.querySelectorAll('button'))b.disabled=true;
      try {
        await api(url('/'+encodeURIComponent(c.card_id)+'/reviews'),'POST',{key:crypto.randomUUID(),expected_revision:c.revision,digest:c.digest,decision,note:note.value});
        if(mine===turn)await load(decision==='approve' ? 'Đã duyệt «'+c.title+'».' : 'Đã trả lại «'+c.title+'».');
      } catch(e) {
        if(mine!==turn)return;
        if(e.status===409)await load(problem(e));else notice.textContent=problem(e);
      }
      if(mine===turn){for(const b of form.querySelectorAll('button'))b.disabled=false;panel.querySelector('h3')?.focus();}
    };
    form.onsubmit=event=>{event.preventDefault();decide('approve');};
    button(form,'Duyệt đúng bản này');button(form,'Trả lại','secondary',()=>decide('return'));
  }

  function focusCard(id) {(view.querySelector('[data-id="'+CSS.escape(id)+'"] .post-open') || tabs.find(t=>t.dataset.tab===tab)).focus();}
  /* Reads the board again and, when a card is open, that card too: what is typed in it stays. */
  async function load(message='',focus='') {
    const mine=turn, ask=++asked, id=opened?.card_id, inPanel=panel.contains(document.activeElement);
    loaded=[tenant,user,role,picker.value].join('|');
    if(!picker.value)return;
    view.setAttribute('aria-busy','true');
    try {
      const [page,now]=await Promise.all([api(url('')),id ? api(url('/'+encodeURIComponent(id))) : null,amcStaff.ready()]);
      if(mine!==turn || ask!==asked)return;  // a newer reading is on its way
      const held=view.contains(document.activeElement) && document.activeElement.closest('[data-id]')?.dataset.id;
      const order=c=>[c.publish_at || c.due || '9999',c.title].join(' ');
      cards=page.cards.sort((a,b)=>order(a)<order(b) ? -1 : 1);today=page.today;week=week || monday(today);
      const chosen=person.value, people=[...new Set(cards.map(c=>c.person_id))];
      person.replaceChildren(new Option('Mọi người',''),...people.map(p=>new Option(amcStaff.name(p,'Chưa giao'),p || 'none')));
      person.value=[...person.options].some(o=>o.value===chosen) ? chosen : '';
      draw();
      if(now && opened?.card_id===id){if(now.revision>opened.revision)adopt(now);recheck();}
      notice.textContent=message;
      if((focus || held) && !inPanel)focusCard(focus || held);
      else if(focus && !panel.contains(document.activeElement))panel.querySelector('h3')?.focus();
    } catch(e){if(mine===turn && ask===asked){loaded='';notice.textContent=problem(e);}}
    if(mine===turn && ask===asked)view.removeAttribute('aria-busy');
  }
  function clear() {turn++;loaded='';cards=[];dragged=null;week='';closeCard();view.replaceChildren();view.removeAttribute('aria-busy');notice.textContent='';}
  const shown=()=>!root.hidden && !root.classList.contains('screen-off');
  function show() {if(shown() && loaded!==[tenant,user,role,picker.value].join('|'))load();}

  function scope(t,r,b,u) {
    const same=t===tenant && r===role && u===user;
    if(!same)clear();
    tenant=t || '';role=r || '';user=u || '';brands=b || [];
    root.hidden=!tenant || role==='client_viewer';
    if(root.hidden){clear();built='';form.replaceChildren();picker.replaceChildren();return;}
    const before=picker.value;
    picker.replaceChildren(...brands.map(x=>new Option(x.name,x.id)));
    if(brands.some(x=>x.id===before))picker.value=before;
    if(picker.value!==before)clear();
    picker.dataset.kept=picker.value;
    by('post-board-empty').hidden=brands.length>0;
    fresh.hidden=!writes() || !brands.length;tablist.hidden=!brands.length;
    buildForm();
    loaded='';show();
  }
  async function pick(brand) {
    if(opened && !await mayLeave({within:panel}))return false;
    picker.value=picker.dataset.kept=brand;
    clear();show();
    return true;
  }
  /* A link names a brand, `area=post` and a card, and opens that card. */
  async function follow(params) {
    const brand=params.get('brand'), card=params.get('card');
    if(root.hidden || params.get('area')!=='post' || !card || !brands.some(b=>b.id===brand))return;
    if(picker.value===brand || await pick(brand))await openCard(card);
  }
  picker.addEventListener('change',async()=>{
    const chosen=picker.value;
    picker.value=picker.dataset.kept;
    await pick(chosen);
  });
  for(const [id,name] of Object.entries(CHANNELS))channel.add(new Option(name,id));
  for(const filter of [channel,person])filter.addEventListener('change',draw);
  for(const t of tabs)t.addEventListener('click',()=>{tab=t.dataset.tab;draw();});
  tablist.addEventListener('keydown',event=>{
    const at=tabs.indexOf(event.target), next={ArrowLeft:at-1,ArrowRight:at+1,Home:0,End:tabs.length-1}[event.key];
    if(next===undefined)return;
    event.preventDefault();
    const t=tabs[(next+tabs.length)%tabs.length];
    t.click();t.focus();
  });
  by('post-board-reload').addEventListener('click',()=>load('Đã đọc lại.'));
  new MutationObserver(show).observe(root,{attributes:true,attributeFilter:['class']});
  return {scope,follow};
}
