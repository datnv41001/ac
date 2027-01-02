/* «Bài đã đăng» (C2): what a person says went out, beside the plan of the week. Nothing is read from a channel and no link is opened by AMC.
   Times are written and read in the offset of Vietnam, from their characters. Every text is written with textContent. */
function createPostedLog(api) {
  const by=id=>document.getElementById(id);
  const root=by('posted-log'), picker=by('posted-brand'), late=by('posted-late'), notice=by('posted-notice'), view=by('posted-view'),
    fresh=by('posted-new'), form=by('posted-form'), files=by('posted-files'), importer=by('posted-import');
  const CHANNELS={facebook:'Facebook',instagram:'Instagram',tiktok:'TikTok',youtube:'YouTube',zalo:'Zalo',linkedin:'LinkedIn',website:'Trang web'};
  const KINDS=[['missing','Thiếu'],['late','Đăng trễ'],['unplanned','Ngoài kế hoạch'],['unknown','Chưa biết'],['on_time','Đúng kế hoạch'],['upcoming','Chưa tới giờ']];
  const LEFT={repeated:'liên kết đã có',no_hour:'không có giờ đăng',other_channel:'liên kết không thuộc kênh đã ghi',unknown_channel:'không nhận ra tên kênh',
    bad_link:'không phải địa chỉ của một bài',future:'giờ đăng ở tương lai',bad_day:'không đọc được ngày'};
  const said=[['has this link already','Liên kết này đã có trong sổ nên không tính thêm.'],['of the future','Giờ đăng ở tương lai. Chỉ ghi bài đã lên.'],
    ['no address of a post','Liên kết không phải địa chỉ của một bài trên kênh này. Hãy chép lại từ trình duyệt.'],['another channel','Thẻ này của kênh khác.'],
    ['already joined','Thẻ này đã có bài khác.'],['changed since','Người khác vừa đổi mục này. Danh sách đã được đọc lại.'],['closed already','Tuần này đã được xác nhận trước đó.'],
    ['not begun','Tuần này chưa bắt đầu.'],['taken out already','Mục này đã được gỡ trước đó.'],['lacks these columns','Tệp thiếu cột: '],
    ['names people','Tệp có cột tên người, số điện thoại hoặc thư. Hãy xóa cột đó rồi chọn lại.']];
  let tenant='', role='', user='', brands=[], week='', data=null, turn=0, loaded='';
  const add=(parent,tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;parent.append(n);return n;};
  const button=(parent,text,cls,act)=>{const b=add(parent,'button',text,cls);b.type=act ? 'button' : 'submit';if(act)b.onclick=()=>act(b);return b;};
  const field=(parent,label,tag,extra)=>Object.assign(add(add(parent,'label',label),tag),extra || {});
  const url=rest=>'/api/tenants/'+encodeURIComponent(tenant)+'/clients/'+encodeURIComponent(brands.find(b=>b.id===picker.value).client_id)+'/brands/'+encodeURIComponent(picker.value)+'/posted-log'+rest;
  const writes=()=>['editor','admin','owner'].includes(role);
  const problem=e=>{
    const found=said.find(([part])=>e.message.includes(part));
    if(found)return found[1].endsWith(': ') ? found[1]+e.message.split(': ').pop()+'.' : found[1];
    return [401,403,404].includes(e.status) ? 'Không làm được: mục này không còn, hoặc bạn không còn quyền. Hãy đọc lại.' : 'Không làm được: '+e.message;
  };
  const at=value=>value.slice(11,16)+' '+value.slice(8,10)+'/'+value.slice(5,7), day=value=>value.slice(8,10)+'/'+value.slice(5,7)+'/'+value.slice(0,4);
  const later=(date,days)=>new Date(Date.parse(date+'T00:00:00Z')+days*864e5).toISOString().slice(0,10);
  const spread=n=>n===0 ? 'đúng giờ' : (Math.abs(n)<120 ? Math.abs(n)+' phút' : Math.round(Math.abs(n)/60)+' giờ')+(n>0 ? ' sau giờ hẹn' : ' trước giờ hẹn');

  /* One thing is sent once: the key stays until the answer came or a value changed. */
  async function send(control,rest,body,done) {
    const mine=turn;
    control.dataset.key ||= crypto.randomUUID();control.disabled=true;notice.textContent='Đang lưu…';
    try{
      const made=await api(url(rest),'POST',{key:control.dataset.key,...body});
      delete control.dataset.key;
      if(mine===turn)await load(typeof done==='function' ? done(made) : done);
      return true;
    }catch(error){
      if(error.status)delete control.dataset.key;
      if(mine!==turn)return false;
      if(error.message.includes('changed since'))await load(problem(error));else notice.textContent=problem(error);
      return false;
    }finally{control.disabled=false;}
  }
  function buildForm() {
    form.replaceChildren();
    const channel=field(form,'Kênh đã đăng','select');for(const [id,name] of Object.entries(CHANNELS))channel.add(new Option(name,id));
    const when=field(form,'Giờ đăng (giờ Việt Nam)','input',{type:'datetime-local',required:true});
    const link=field(form,'Liên kết của bài','input',{required:true,maxLength:2000,inputMode:'url',autocomplete:'off',placeholder:'https://'});
    const title=field(form,'Tên bài (không bắt buộc)','input',{maxLength:160}), save=button(form,'Ghi vào sổ');
    form.oninput=()=>{delete save.dataset.key;};
    form.onsubmit=async event=>{
      event.preventDefault();
      if(!form.reportValidity())return;
      if(await send(save,'',{entries:[{channel:channel.value,posted_at:when.value+':00+07:00',link:link.value.trim(),title:title.value.trim() || null}]},'Đã ghi vào sổ.')){
        const kept=channel.value;form.reset();channel.value=kept;link.focus(); // nothing half-typed stays, so leaving the page asks nothing
      }
    };
  }
  async function read(picked,dates) {
    const mine=turn;
    importer.replaceChildren();notice.textContent='Đang đọc tệp…';
    try{
      const bytes=new Uint8Array(await picked.arrayBuffer());let text='';
      if(bytes.length>2e6)throw Error('tệp lớn hơn 2 MB');
      for(let n=0;n<bytes.length;n+=8192)text+=String.fromCharCode(...bytes.subarray(n,n+8192));
      const seen=await api(url('/file'),'POST',{content:btoa(text),...(dates ? {dates} : {})});
      if(mine!==turn)return;
      notice.textContent='';
      if(seen.ask_dates){
        add(importer,'p','Ngày trong tệp đọc được theo hai cách. 03/04 là ngày nào?');
        const row=add(importer,'div',null,'posted-actions');
        button(row,'Ngày 3 tháng 4','secondary',()=>read(picked,'dmy'));button(row,'Ngày 4 tháng 3','secondary',()=>read(picked,'mdy'));return;
      }
      add(importer,'p','Đọc được '+seen.lines.length+' bài. Chưa lưu gì.'+(seen.left_out.length ? ' Bỏ '+seen.left_out.length+' dòng: '+
        seen.left_out.map(x=>'dòng '+x.line+' '+(LEFT[x.reason] || x.reason)).join('; ')+'.' : ''));
      if(!seen.lines.length)return;
      const list=add(importer,'ul',null,'posted-list'), rows=seen.lines.map(line=>{
        const item=add(list,'li',null,'item'), label=add(item,'label',null,'posted-check'), keep=Object.assign(add(label,'input'),{type:'checkbox',checked:true});
        add(label,'span',CHANNELS[line.channel]+' · '+at(line.posted_at)+' · '+(line.title || line.link));
        return {line,keep,card:line.fits.length ? cardOf(item,line.fits) : null};
      });
      const save=button(importer,'Lưu các bài đã chọn','',async control=>{
        const kept=rows.filter(r=>r.keep.checked);
        if(!kept.length){notice.textContent='Chưa chọn bài nào.';return;}
        if(await send(control,'',{entries:kept.map(({line,card})=>({channel:line.channel,posted_at:line.posted_at,link:line.link,title:line.title,card_id:card?.value || null}))},
          made=>'Đã lưu '+made.entries.length+' bài'+(made.skipped.length ? ', bỏ '+made.skipped.length+' liên kết đã có.' : '.'))){importer.replaceChildren();files.value='';}
      });
      importer.onchange=()=>{delete save.dataset.key;};
    }catch(error){if(mine===turn)notice.textContent=problem(error);}
  }
  /* The machine only names the cards; nothing is chosen until the person chooses. */
  function cardOf(parent,fits) {
    const el=field(parent,'Thẻ trong lịch','select');el.add(new Option('Chưa gắn thẻ',''));
    for(const card of fits)el.add(new Option(card.title+' · hẹn '+at(card.publish_at),card.card_id));
    return el;
  }

  function draw() {
    view.replaceChildren();
    const nav=add(view,'div',null,'posted-actions');
    button(nav,'Lùi một tuần','secondary',()=>go(later(data.week,-7)));add(nav,'strong','Tuần '+day(data.week)+' đến '+day(later(data.week,6)));
    button(nav,'Tới một tuần','secondary',()=>go(later(data.week,7)));
    const c=data.counts;
    add(view,'p',KINDS.map(([kind,name])=>name+': '+c[kind]).join(' · ')+(data.without_approval ? ' · Lên mà không có thẻ đã duyệt: '+data.without_approval : ''),'posted-total');
    for(const {channel,closed} of data.channels){
      const row=add(view,'div',null,'posted-actions');
      add(row,'span',CHANNELS[channel]+': '+(closed ? 'đã xác nhận nhập đủ, tính đến '+new Date(closed.through).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'})
        : 'chưa xác nhận nhập đủ, nên bài không thấy trong sổ ghi là «Chưa biết»'));
      if(writes() && data.week<=data.today && !(closed && data.today>later(data.week,7)))button(row,'Xác nhận đã nhập đủ '+CHANNELS[channel],'secondary',
        control=>send(control,'/weeks',{channel,week:data.week},'Đã xác nhận '+CHANNELS[channel]+' nhập đủ tuần này.'));
    }
    if(data.maybe_twice.length){
      const name=id=>{const e=data.rows.find(r=>r.entry?.entry_id===id).entry;return (e.title || e.link)+' ('+at(e.posted_at)+')';};
      const box=add(view,'div',null,'posted-alert');add(box,'strong','Có thể là cùng một bài, hãy xem lại:');
      for(const [a,b] of data.maybe_twice)add(box,'p',name(a)+' và '+name(b));
    }
    if(!data.rows.length)add(view,'p','Chưa có bài nào trong sổ. Lập ở Ghi bài đã đăng.','empty');
    for(const [kind,name] of KINDS){
      const rows=data.rows.filter(r=>r.kind===kind);
      if(!rows.length)continue;
      add(view,'h3',name+': '+rows.length);
      const list=add(view,'ul',null,'posted-list');
      for(const r of rows)one(add(list,'li',null,'item'),r);
    }
    if(data.removed.length){
      const more=add(view,'details');add(more,'summary','Đã gỡ khỏi sổ: '+data.removed.length);
      const list=add(more,'ul',null,'posted-list');
      for(const e of data.removed)add(list,'li',(e.title || e.link)+' · '+at(e.posted_at)+' · lý do: '+e.end.reason);
    }
  }
  function one(item,r) {
    const e=r.entry;
    add(item,'strong',r.card?.title || e.title || e.link);
    add(item,'p',[CHANNELS[(r.card || e).channel],r.planned_at && 'hẹn '+at(r.planned_at),e && 'đăng '+at(e.posted_at)+(r.minutes===null ? '' : ', '+spread(r.minutes))].filter(Boolean).join(' · '));
    if(!e)return;
    if(!r.card)add(item,'p','Chưa gắn với thẻ nào trong lịch.');else if(!r.card.approved)add(item,'p','Thẻ này hiện chưa được duyệt.');
    const link=Object.assign(add(item,'a',e.link),{href:e.link,target:'_blank',rel:'noopener noreferrer'});
    link.setAttribute('aria-label','Mở bài trong thẻ mới: '+e.link);
    if(!writes())return;
    const change=rest=>'/'+encodeURIComponent(e.entry_id)+rest;
    if(r.fits.length){
      const box=add(item,'form',null,'posted-actions'), card=cardOf(box,r.fits);card.required=true;button(box,'Gắn thẻ','secondary');
      box.onsubmit=event=>{event.preventDefault();send(box.querySelector('button'),change('/card'),{card_id:card.value,expected_card_id:null},'Đã gắn bài với thẻ.');};
    }
    if(r.card)button(item,'Bỏ gắn thẻ','secondary',control=>send(control,change('/card'),{card_id:null,expected_card_id:e.card_id},'Đã bỏ gắn thẻ.'));
    const more=add(item,'details');add(more,'summary','Gỡ bài ghi nhầm');
    const box=add(more,'form',null,'posted-actions'), why=field(box,'Lý do gỡ','input',{required:true,maxLength:400});button(box,'Gỡ khỏi sổ','secondary');
    box.onsubmit=event=>{event.preventDefault();send(box.querySelector('button'),change('/end'),{reason:why.value},'Đã gỡ khỏi sổ.');};
  }
  function go(to) {week=to;load();}
  async function load(message) {
    if(!picker.value)return;
    const mine=++turn;loaded=[tenant,user,role,picker.value].join('|');
    if(!message)notice.textContent='Đang đọc sổ bài đã đăng…';
    const minutes=late.checkValidity() && late.value!=='' ? late.value : '60';
    try{
      const got=await api(url('?late_after='+minutes+(week ? '&week='+week : '')));
      if(mine!==turn)return;
      data=got;week=got.week;draw();notice.textContent=message || '';
    }catch(error){if(mine===turn){clear();notice.textContent=problem(error);}}
  }
  function clear() {turn++;data=null;week='';loaded='';view.replaceChildren();importer.replaceChildren();files.value='';notice.textContent='';form.reset();}
  const shown=()=>!root.hidden && !root.classList.contains('screen-off');
  function show() {if(shown() && loaded!==[tenant,user,role,picker.value].join('|'))load();}
  function scope(t,r,b,u) {
    if(t!==tenant || r!==role || u!==user)clear();
    tenant=t || '';role=r || '';user=u || '';brands=b || [];
    root.hidden=!tenant || role==='client_viewer' || !brands.length;
    if(root.hidden){clear();picker.replaceChildren();return;}
    const before=picker.value;
    picker.replaceChildren(...brands.map(x=>new Option(x.name,x.id)));
    if(brands.some(x=>x.id===before))picker.value=before;
    if(picker.value!==before)clear();
    fresh.hidden=by('posted-load').hidden=!writes();
    loaded='';show();
  }
  buildForm();
  picker.addEventListener('change',()=>{clear();show();});
  late.addEventListener('change',()=>load());
  files.addEventListener('change',()=>{if(files.files[0])read(files.files[0]);});
  by('posted-reload').addEventListener('click',()=>load('Đã đọc lại.'));
  new MutationObserver(show).observe(root,{attributes:true,attributeFilter:['class']});
  return {scope};
}
