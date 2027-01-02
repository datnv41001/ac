/* The weekly handover of one campaign (WF-23). An approver reads the late, returned or reworked units of this week or the one before
   and names for each open unit a colleague, a new day and a note; the person named accepts their own part. The list comes from the
   server, so no unit can be left out. The day first promised stays beside every new day.
   A reload keeps each row somebody typed in. When the read fails nothing is said about late work. Every text is written with textContent. */
function createWeeklyHandover(api, mayLeave) {
  const by=id=>document.getElementById(id);
  const section=by('weekly-handover'), campaignPick=by('handover-campaign'), weekPick=by('handover-week');
  const notice=by('handover-notice'), workBox=by('handover-work'), listBox=by('handover-list');
  const PACKAGES={strategy:'Chiến lược',measurement:'Đo lường',landing:'Trang đích',seo:'SEO',social:'Nội dung mạng xã hội',
    ad:'Quảng cáo',creative_brief:'Brief thiết kế',calendar:'Lịch nội dung'};
  const MOVED='Danh sách việc hoặc số bản vừa đổi sau khi bạn mở. ';
  const REFUSED=[
    ['The work of the week changed',MOVED],
    ['Name every open unit',MOVED],
    ['The receiver is a member of staff','Có người không còn nhận việc được. '],
    ['The new day cannot lie in the past','Có ngày mới đã qua. '],
    ['A handover is made for this week','Chỉ giao được việc của tuần này hoặc tuần trước. '],
    ['The handover changed','Bản bàn giao này đã được thay thế. Hãy đọc bản mới rồi nhận lại. '],
    ['This work was handed over again','Việc này đã được giao lại ở tuần mới hơn. Hãy chọn tuần đó. '],
    ['You already accepted','Bạn đã nhận phần này rồi. '],
  ];
  let tenant='', role='', user='', campaigns=[], cid='', week='', list=null, work=null, form=null, rows=new Map(), planned=false, sending=false, epoch=0, place=0;

  const node=(parent,tag,text,name)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(name)n.className=name;parent?.append(n);return n;};
  const why=error=>REFUSED.find(([start])=>String(error.message).startsWith(start))?.[1] || campaignOperationMessage(error.message)+' ';
  const unit=id=>PACKAGES[id] || id;
  const day=value=>value.split('-').reverse().join('/');
  const moment=value=>new Date(value).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'});
  // The server counts days and weeks in Viet Nam time.
  const local=at=>new Date(at+7*3600e3).toISOString().slice(0,10), today=()=>local(Date.now());
  const shift=(value,days)=>new Date(Date.parse(value)+days*864e5).toISOString().slice(0,10);
  const apart=(from,to)=>(Date.parse(to)-Date.parse(from))/864e5;
  const weeks=()=>{const now=today(), monday=shift(now,-((new Date(now).getUTCDay()+6)%7));return [monday,shift(monday,-7)];};
  const approver=()=>role==='owner' || role==='admin';
  const campaign=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/campaigns/'+encodeURIComponent(cid), root=()=>campaign()+'/weekly-handovers';
  const pending=handover=>handover.state==='current' ? handover.lines.filter(line=>line.receiver_id===user && !line.accepted_at && !line.moved_to) : [];
  const typed=()=>[...rows.values()].some(row=>row.typed());
  const tell=text=>{notice.textContent=text.trim();notice.focus();};

  function clear() {
    epoch++;place++;list=work=form=null;rows=new Map();planned=sending=false;
    notice.textContent='';workBox.replaceChildren();listBox.replaceChildren();
  }
  // One logical request keeps its key across a lost answer; other inputs are a new request.
  const keys=new Map();
  function post(path,body) {
    const same=JSON.stringify([root()+path,body]);
    if(!keys.has(same))keys.set(same,crypto.randomUUID());
    return api(root()+path,'POST',{key:keys.get(same),...body});
  }

  /* Why a unit is on the list, as it stood on that day. */
  function facts(host,item,on) {
    const promise=node(host,'p','Ngày hứa ban đầu: ');
    node(promise,'strong',day(item.planned_due));
    if(item.due!==item.planned_due)promise.append('. Đã dời đến '+day(item.due));
    promise.append('.');
    const words=[], others=item.delayed_by.filter(id=>id!==item.package_id);
    if(item.status==='rejected')words.push('Khách trả lại.');
    if(item.open && item.due<on)words.push('Quá hạn '+apart(item.due,on)+' ngày.');
    if(others.length)words.push('Phải chờ việc trễ: '+others.map(unit).join(', ')+'.');
    if(item.reasons.length)words.push('Lý do: '+item.reasons.join('; ')+'.');
    if(item.rework.entries)words.push('Phải làm lại '+item.rework.entries+' lần, '+Math.ceil(item.rework.seconds/60)+' phút.');
    if(words.length)node(host,'p',words.join(' '));
  }

  /* One open unit: who takes it, the new day and a note. `given` is the line of the handover in force. */
  function line(id,given) {
    const box=document.createElement('fieldset'), now=today();
    box.className='handover-line';
    node(box,'legend',unit(id));
    const said=node(box,'div',null,'handover-facts');
    let who=amcStaff.pick(box,'Người nhận');
    const field=(text,tag)=>{const el=node(node(box,'label',text),tag);el.required=true;return el;};
    const due=field('Ngày mới','input'), note=field('Ghi chú','textarea');
    due.type='date';due.min=now;note.maxLength=400;note.rows=2;
    const missing=node(box,'p',null,'engine-error');
    missing.id='handover-missing-'+id;missing.hidden=true;
    const choose=value=>{who.value=value;if(who.selectedIndex<0)who.value='';};
    if(given){choose(given.receiver_id);due.value=given.new_due>=now ? given.new_due : '';note.value=given.note;}
    const value=()=>({package_id:id,receiver_id:who.value,new_due:due.value,note:note.value.trim()}), before=JSON.stringify(value());
    return {id,box,value,
      typed:()=>JSON.stringify(value())!==before,
      describe(item) {said.replaceChildren();facts(said,item,today());},
      // The colleagues were read again: the same person stays chosen while they may still take work.
      renew() {const old=who.closest('label'), kept=who.value;who=amcStaff.pick(box,'Người nhận');old.replaceWith(who.closest('label'));choose(kept);},
      /* Marks what this row misses and returns the first such control. */
      check() {
        const lacks=[[who,!who.value && 'người nhận'],[due,!due.value ? 'ngày mới' : due.value<today() && 'ngày mới từ hôm nay trở đi'],[note,!note.value.trim() && 'ghi chú']];
        for(const [el,text] of lacks) {
          if(text){el.setAttribute('aria-invalid','true');el.setAttribute('aria-describedby',missing.id);}
          else {el.removeAttribute('aria-invalid');el.removeAttribute('aria-describedby');}
        }
        const texts=lacks.map(([,text])=>text).filter(Boolean);
        missing.textContent=texts.length ? 'Còn thiếu: '+texts.join(', ')+'.' : '';
        missing.hidden=!texts.length;
        return lacks.find(([,text])=>text)?.[0];
      },
      recheck() {if(!missing.hidden)this.check();}};
  }
  /* True when a row misses something: the words beside the button name the rows, the focus goes to the first empty control. */
  function incomplete() {
    const open=[...rows.values()].map(row=>[row.id,row.check()]).filter(([,control])=>control);
    form.said.textContent=open.length ? 'Chưa gửi. Còn thiếu ở '+open.length+' trong '+rows.size+' việc: '+open.map(([id])=>unit(id)).join(', ')+'.' : '';
    open[0]?.[1].focus();
    return open.length>0;
  }
  function compose() {
    const panel=node(null,'details'), element=(node(panel,'summary','Giao lại việc còn mở'),node(panel,'form'));
    panel.id='handover-new';element.noValidate=true;
    form={panel,lines:node(element,'div'),send:node(element,'button'),said:node(element,'p')};
    form.send.type='submit';
    form.said.id='handover-form-notice';form.said.setAttribute('role','status');
    element.addEventListener('input',event=>[...rows.values()].find(row=>row.box.contains(event.target))?.recheck());
    element.onsubmit=event=>{event.preventDefault();if(!sending && !incomplete())void send();};
  }
  async function send() {
    const mine=place, hold=on=>{sending=on;if(form){form.send.disabled=on;for(const row of rows.values())row.box.disabled=on;}};
    const body={week:work.week,expected_revision:work.revision,expected_digest:work.digest,lines:[...rows.values()].map(row=>row.value())};
    hold(true);form.said.textContent='Đang gửi…';
    try {
      const made=await post('',body);
      if(mine!==place)return;
      clear();
      const then=place, shown=await load(), people=new Set(made.lines.map(row=>row.receiver_id)).size;
      if(then===place)tell('Đã giao bản '+made.revision+'. '+(shown ? 'Chờ '+people+' người bấm «Tôi nhận».' : notice.textContent));
    } catch(error) {
      if(mine!==place)return;
      if(error.status!==409) {
        hold(false);
        if(!form){tell('Chưa giao được. '+error.message+' '+notice.textContent);return;}  // a refresh meanwhile left nothing to hand over
        form.said.textContent='Chưa giao được. '+error.message+' Phần bạn nhập vẫn còn, hãy gửi lại.';form.send.focus();
        return;
      }
      await amcStaff.ready(true);
      if(mine!==place)return;
      for(const row of rows.values())row.renew();
      const shown=await load();
      if(mine!==place)return;
      hold(false);if(form)form.said.textContent='';
      tell('Chưa giao được. '+why(error)+(shown ? 'Danh sách mới đã hiện, phần bạn nhập vẫn còn. Hãy đọc lại rồi gửi. ' : '')+notice.textContent);
      for(const row of rows.values())if(row.typed())row.check();
    }
  }

  function drawWork() {
    const current=list.find(h=>h.week===week && h.state==='current'), open=work.items.filter(item=>item.open), closed=work.items.filter(item=>!item.open);
    const kept=rows, fresh=!form;
    rows=new Map();
    for(const item of open) {
      const old=kept.get(item.package_id), row=old?.typed() ? old : line(item.package_id,current?.lines.find(l=>l.package_id===item.package_id));
      row.describe(item);rows.set(row.id,row);
    }
    const gone=[...kept.values()].filter(row=>row.typed() && !rows.has(row.id)).map(row=>unit(row.id)+(row.value().note ? ' (ghi chú: «'+row.value().note+'»)' : ''));
    if(gone.length)notice.textContent='Không còn phải giao: '+gone.join(', ')+'.';
    if(open.length) {
      if(fresh)compose();
      form.lines.replaceChildren(...[...rows.values()].map(row=>row.box));
      form.send.textContent=work.revision ? 'Giao bản '+(work.revision+1)+', thay bản '+work.revision : 'Giao việc';
      const due=!current || current.work_digest!==work.digest;
      if(fresh || due)form.panel.open=due;
      workBox.replaceChildren(node(null,'p',!current ? open.length+' việc còn mở, chưa giao lại cho ai.' :
        due ? 'Việc của tuần đã đổi sau bản '+current.revision+'. Hãy giao bản mới.' : 'Mọi việc còn mở đã có trong bản '+current.revision+'. Giao bản mới thì mọi người phải nhận lại.'),form.panel);
    } else {
      form=null;
      workBox.replaceChildren(node(null,'p',closed.length ? 'Không còn việc mở cần giao lại.' : week===weeks()[0] ? 'Tuần này không có việc trễ.' : 'Tuần trước không có việc trễ.','empty'));
    }
    if(closed.length) {
      const done=node(workBox,'details');
      node(done,'summary','Đã xong sau khi làm lại: '+closed.length+' việc');
      for(const item of closed){const box=node(done,'div',null,'handover-row');node(box,'h4',unit(item.package_id));facts(box,item,today());}
    }
  }
  function sheet(host,handover) {
    const box=node(host,'article',null,'handover-sheet'), head=node(box,'div',null,'handover-head'), current=handover.state==='current', waiting=pending(handover);
    box.dataset.id=handover.id;
    node(head,'h4','Bàn giao bản '+handover.revision);
    node(head,'span',current ? 'đang dùng' : 'đã thay thế','state-chip');
    node(box,'p',amcStaff.author(handover.handed_by)+' giao lúc '+moment(handover.handed_at)+'.');
    for(const given of handover.lines) {
      const row=node(box,'div',null,'handover-row'), top=node(row,'div',null,'handover-head');
      node(top,'h5',unit(given.package_id));
      const chip=node(top,'span',given.accepted_at ? 'Đã nhận '+moment(given.accepted_at) : given.moved_to ? 'Đã giao lại ở tuần từ '+day(given.moved_to) : 'Chưa nhận','state-chip');
      if(current && !given.accepted_at && !given.moved_to)chip.dataset.tone='attention';
      const what=node(row,'p','Người nhận: ');
      node(what,'strong',amcStaff.name(given.receiver_id));what.append('. Ngày mới: ');node(what,'strong',day(given.new_due));what.append('.');
      facts(row,handover.items.find(item=>item.package_id===given.package_id),local(Date.parse(handover.handed_at)));
      node(row,'p','Ghi chú: '+given.note);
    }
    if(!waiting.length || role==='viewer')return;
    const mine=node(box,'div',null,'handover-mine'), words=node(mine,'p','Phần của bạn: '+waiting.map(given=>unit(given.package_id)).join(', ')+'.');
    words.id='handover-mine';
    const button=node(mine,'button','Tôi nhận');
    button.type='button';button.setAttribute('aria-describedby',words.id);
    button.onclick=async()=>{
      const turn=place;
      button.disabled=true;
      let said='Bạn đã nhận phần việc của mình. ';
      try {await post('/'+encodeURIComponent(handover.id)+'/accept',{digest:handover.digest});}
      catch(error) {
        if(turn!==place)return;
        said='Chưa nhận được. '+(error.status===409 ? why(error) : error.message+' ');
        if(error.status!==409){button.disabled=false;tell(said);return;}
      }
      if(turn!==place)return;
      await load();
      if(turn===place)tell(said+notice.textContent);
    };
  }
  function drawList() {
    const mine=list.filter(h=>h.week===week), old=mine.filter(h=>h.state!=='current');
    listBox.replaceChildren();
    if(!mine.length){if(!approver())node(listBox,'p',(week===weeks()[0] ? 'Tuần này' : 'Tuần trước')+' chưa có bàn giao nào.','empty');return;}
    for(const handover of mine)if(handover.state==='current')sheet(listBox,handover);
    if(!old.length)return;
    const box=node(listBox,'details');
    node(box,'summary','Bản đã thay thế: '+old.length);
    for(const handover of old)sheet(box,handover);
  }
  /* A week stays as chosen; before a choice it is the one where this person still has to accept, else this week. */
  function drawWeeks() {
    const all=weeks(), waits=w=>list?.some(h=>h.week===w && pending(h).length);
    if(!all.includes(week))week=all.find(waits) || all[0];
    weekPick.replaceChildren(...all.map((w,n)=>new Option((n ? 'Tuần trước' : 'Tuần này')+', từ '+day(w)+(waits(w) ? ' · chờ nhận' : ''),w)));
    weekPick.value=week;
  }

  /* Reads the handovers, and for an approver the work of the week. True when both are on the screen. */
  async function load() {
    if(!cid || document.body.dataset.screen!=='campaigns')return false;
    const turn=++epoch;
    section.setAttribute('aria-busy','true');
    notice.textContent=list ? '' : 'Đang đọc việc của tuần…';
    try {
      const [found]=await Promise.all([api(root()),amcStaff.ready()]);
      if(turn!==epoch)return false;
      list=found;drawWeeks();
      // Without an approved plan there is no work to read, and the server would refuse the question.
      const plan=planned || found.length>0 || !approver() || Boolean((await api(campaign()+'/engine/planner')).active);
      if(turn!==epoch)return false;
      planned=plan;
      const read=approver() && plan ? await api(root()+'/'+week+'/work') : null;
      if(turn!==epoch)return false;
      // Somebody handed over between the two reads: «replaces number N» must never name a number this page does not show.
      if(read && read.revision!==list.reduce((top,h)=>h.week===week ? Math.max(top,h.revision) : top,0))return load();
      work=read;notice.textContent='';
      if(work)drawWork();
      else if(!plan)workBox.replaceChildren(node(null,'p','Chiến dịch chưa có kế hoạch được duyệt nên chưa có việc để giao lại.','empty'));
      drawList();
      return true;
    } catch(error) {
      if(turn!==epoch)return false;
      // What was typed stays; nothing else of an older read does.
      listBox.replaceChildren();
      if(!typed()){rows=new Map();form=null;workBox.replaceChildren();}
      notice.textContent='Chưa đọc được việc của tuần. '+error.message+' Bấm «Tải lại» để thử lại.';
      return false;
    } finally {if(turn===epoch)section.removeAttribute('aria-busy');}
  }

  async function go(nextCampaign,nextWeek) {
    if(nextCampaign===cid && nextWeek===week)return load();
    if(!await mayLeave({within:section})){campaignPick.value=cid;weekPick.value=week;return false;}
    clear();cid=nextCampaign;week=nextWeek;
    campaignPick.value=cid;if(week)drawWeeks();
    return load();
  }
  campaignPick.onchange=()=>go(campaignPick.value,week);
  weekPick.onchange=()=>go(cid,weekPick.value);
  by('handover-reload').onclick=load;

  /* A link names a campaign, `area=handover` and a week. Opened by such a link the panel takes the focus, on «Tôi nhận» when that waits.
     Any other way to this screen follows the campaign only while nothing is typed here. */
  async function follow(params) {
    if(section.hidden)return;
    const here=params.get('area')==='handover', asked=params.get('week'), id=params.get('campaign');
    const next=campaigns.some(c=>c.id===id) && (here || !typed()) ? id : cid;
    const ready=await go(next,here && weeks().includes(asked) ? asked : next===cid ? week : '');
    if(!here || !ready)return;
    if(asked && !weeks().includes(asked))notice.textContent='Chỉ xem được tuần này và tuần trước. Tuần từ '+day(asked)+' đã qua.';
    section.scrollIntoView({block:'start'});
    (listBox.querySelector('.handover-mine button') || section).focus({preventScroll:true});
  }
  function scope(t,r,rowsOfCampaigns,u) {
    if(t!==tenant || r!==role || u!==user || !rowsOfCampaigns.some(c=>c.id===cid)){clear();keys.clear();cid=week='';}
    tenant=t;role=r;user=u;campaigns=rowsOfCampaigns;
    section.hidden=!tenant || !Object.hasOwn(amcStaff.roles,role) || !campaigns.length;
    if(section.hidden){campaignPick.replaceChildren();weekPick.replaceChildren();return;}  // no name stays behind a lost right
    campaignPick.replaceChildren(...campaigns.map(c=>new Option(c.name,c.id)));
    if(!cid) {
      const link=new URLSearchParams(location.hash.split('?')[1]), asked=link.get('week');
      cid=(campaigns.find(c=>c.id===link.get('campaign')) || campaigns[0]).id;
      week=weeks().includes(asked) ? asked : '';
    }
    campaignPick.value=cid;
    void load();
  }
  return {scope,follow};
}
