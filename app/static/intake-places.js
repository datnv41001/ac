/* Places and source codes (B1), inside the lead desk: where each form and quote request came in, and what every place brought.
   A place, a channel, a partner and a post are separate facts. What nobody knows has a row of its own, so the rows add up to the whole.
   Every text is written with textContent. */
const INTAKE_UNKNOWN={not_named:'không ai ghi nơi',unknown_source:'mã trên liên kết không có trong danh sách',source_revoked:'mã đã bị thu hồi',
  source_without_place:'mã không gắn nơi nào',unknown_place:'mã nơi không có trong danh sách',place_ended:'nơi đã ngừng',outside_dates:'ngoài thời gian mở của nơi',
  set_by_person:'quản trị viên đặt lại là chưa rõ'};
/* The places a person may still choose, for a list of choices. A place that closed today still takes a form of yesterday; the server decides. */
const intakeChoices=places=>[['','Chưa rõ nơi'],...places.filter(p=>!p.end).map(p=>[p.id,p.code+' · '+p.name])];

function createIntakePlaces(api,changed) {
  const by=id=>document.getElementById(id);
  const root=by('intake-places'), body=by('intake-body'), notice=by('intake-notice');
  const KINDS={showroom:'Showroom',dealer:'Đại lý',fair:'Hội chợ',site:'Công trình',vehicle:'Xe giao hàng',other:'Khác'};
  const CHANNELS={zalo:'Zalo',facebook:'Facebook',instagram:'Instagram',tiktok:'TikTok',youtube:'YouTube',linkedin:'LinkedIn',website:'Trang web',
    phone:'Điện thoại',email:'Thư điện tử',print:'Tờ in',other:'Khác'};
  const said=[['never used twice','Mã này đã dùng cho khách hàng này, kể cả khi đã ngừng. Hãy đặt mã khác.'],['has ended and takes','Nơi này đã ngừng, không nhận thêm.'],
    ['not open on that day','Nơi này không mở vào ngày khách tới.'],['place changed since','Nơi vừa được người khác đổi. Danh sách đã được đọc lại.'],
    ['already has this place','Mục này đang ở đúng nơi đó.'],['post changed since','Bài vừa có bản mới. Hãy chọn lại bài.'],['already ended','Mục này đã ngừng trước đó.']];
  let tenant='', client='', role='', brands=[], known={places:[],sources:[]}, turn=0;
  const add=(parent,tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;parent.append(n);return n;};
  const field=(parent,label,tag,extra)=>Object.assign(add(add(parent,'label',label),tag),extra || {});
  const choose=(parent,label,options,extra)=>{const el=field(parent,label,'select',extra);for(const [value,name] of options)el.add(new Option(name,value));return el;};
  const url=rest=>'/api/tenants/'+encodeURIComponent(tenant)+'/clients/'+encodeURIComponent(client)+'/intake-places'+rest;
  const writes=()=>['editor','admin','owner'].includes(role), decides=()=>['admin','owner'].includes(role);
  const money=n=>n.toLocaleString('vi-VN')+' đ', date=value=>value.split('-').reverse().join('/');
  const moment=value=>new Date(value).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'});
  const problem=e=>said.find(([part])=>e.message.includes(part))?.[1] || (e.status===422 ? 'Chưa lưu được. Mã chỉ gồm chữ không dấu, số và gạch nối; tên và lý do không chứa số điện thoại hay địa chỉ thư.'
    : [401,403,404].includes(e.status) ? 'Bạn không có quyền làm việc này, hoặc mục này không còn.' : 'Không thực hiện được: '+e.message);
  const placeName=id=>{const p=known.places.find(x=>x.id===id);return p ? p.code+' · '+p.name : 'nơi khác';};
  const sourceName=id=>{const s=known.sources.find(x=>x.id===id);return s ? s.code+(s.partner ? ' · '+s.partner : '') : '';};
  const described=item=>(item.place_id ? 'Nơi: '+placeName(item.place_id) : 'Chưa rõ nơi: '+(INTAKE_UNKNOWN[item.place_reason] || 'chưa có lý do'))
    +(item.source_id ? ' · Mã nguồn: '+sourceName(item.source_id) : '');

  /* One small form. Its key stays the same until a value changes, so a repeated click is not a second record. */
  function ask(parent,text,route,fields,read,done) {
    const box=add(parent,'form',null,'intake-form'), inputs=fields(box), button=add(box,'button',text,'secondary');
    let request='';
    button.type='submit';box.oninput=()=>{request='';};
    box.onsubmit=async event=>{
      event.preventDefault();
      if(!box.reportValidity())return;
      const mine=turn;
      request=request || crypto.randomUUID();button.disabled=true;
      try{
        await api(url(route),'POST',{key:request,...read(inputs)});
        if(mine===turn)await changed(done,body.contains(box));
      }catch(error){
        if(mine!==turn)return;
        if(error.message.includes('place changed since'))await changed(problem(error),body.contains(box));else notice.textContent=problem(error);
      }finally{button.disabled=false;}
    };
    return inputs;
  }
  const why=box=>field(box,'Lý do','input',{required:true,maxLength:120,placeholder:'Đừng ghi tên hay số của khách'});

  function counted(row) {
    return [row.forms+' biểu mẫu',...(row.requests===null ? [] : [row.requests+' hỏi giá',row.quotes+' báo giá',row.orders+' đơn','tiền ròng '+money(row.net_vnd)])].join(' · ');
  }
  function ending(parent,item,route,text,note) {
    if(item.end){add(parent,'p','Ngừng lúc '+moment(item.end.at)+': '+item.end.reason);return;}
    if(!decides())return;
    const more=add(parent,'details');add(more,'summary',text);add(more,'p',note);
    ask(more,text,route,box=>why(box),reason=>({reason:reason.value}),'Đã ngừng. Những gì đã ghi vẫn được đếm.');
  }
  function rows(title,entries,detail,empty,total) {
    add(body,'h3',title);
    const list=add(body,'ul',null,'intake-list');
    if(entries.length===1)add(list,'li',empty,'empty');
    for(const row of entries){
      const item=add(list,'li',null,'item'), text=add(item,'div');
      if(row.id)detail(text,row);else{add(text,'strong',title==='Theo nơi' ? 'Chưa rõ nơi' : 'Không có mã nguồn');add(text,'p',counted(row));}
    }
    add(body,'p','Tổng: '+counted(total),'intake-total');
  }
  function correction(parent,item,done) {
    ask(parent,'Lưu nơi mới','/corrections',box=>[choose(box,'Khách tới từ đâu',intakeChoices(known.places).filter(([id])=>(id || null)!==item.place_id)),why(box)],
      ([to,reason])=>({kind:item.kind,target_id:item.target_id,campaign_id:item.campaign_id,expected_place_id:item.place_id,place_id:to.value || null,reason:reason.value}),done);
  }
  function newPlace() {
    const more=add(body,'details');add(more,'summary','Thêm nơi nhận khách');
    ask(more,'Thêm nơi','',box=>[field(box,'Mã nơi','input',{required:true,maxLength:24,placeholder:'SR-01',autocomplete:'off'}),field(box,'Tên nơi','input',{required:true,maxLength:120}),
      choose(box,'Loại',Object.entries(KINDS)),field(box,'Tỉnh, thành','input',{required:true,maxLength:120}),field(box,'Mở từ ngày','input',{type:'date',required:true,defaultValue:known.today}),
      field(box,'Đến ngày (không bắt buộc)','input',{type:'date'})],
    ([code,name,kind,province,from,to])=>({code:code.value,name:name.value,kind:kind.value,province:province.value,starts_on:from.value,ends_on:to.value || null}),'Đã thêm nơi.');
  }
  function newSource() {
    const more=add(body,'details');add(more,'summary','Tạo mã nguồn cho liên kết');
    add(more,'p','Mỗi đối tác một mã, kể cả khi cùng chia sẻ một bài. Mã đã tạo không sửa và không dùng lại.');
    let cards=[], asked=0;
    ask(more,'Tạo mã','/sources',box=>{
      const code=field(box,'Mã nguồn','input',{required:true,maxLength:24,placeholder:'ZALO-DL-A',autocomplete:'off'});
      const channel=choose(box,'Kênh',Object.entries(CHANNELS)), partner=field(box,'Đối tác (không bắt buộc)','input',{maxLength:120});
      const place=choose(box,'Khách được tính cho nơi',[['','Không gắn nơi nào'],...intakeChoices(known.places).slice(1)]);
      const brand=choose(box,'Bài của thương hiệu (không bắt buộc)',[['','Không gắn bài'],...brands.map(b=>[b.id,b.name])]), post=choose(box,'Bài',[['','Chọn thương hiệu trước']]);
      const fill=()=>{const mine=cards.filter(c=>c.channel===channel.value && c.state!=='dropped');
        post.replaceChildren(...(mine.length ? mine.map(c=>new Option(c.title+' · bản '+c.revision,c.card_id)) : [new Option(brand.value ? 'Chưa có bài trên kênh này' : 'Chọn thương hiệu trước','')]));
        post.required=!!brand.value;};
      channel.onchange=fill;
      brand.onchange=async()=>{
        const mine=++asked, here=turn;cards=[];fill();
        if(!brand.value)return;
        try{const read=await api('/api/tenants/'+encodeURIComponent(tenant)+'/clients/'+encodeURIComponent(client)+'/brands/'+encodeURIComponent(brand.value)+'/post-board');
          if(mine===asked && here===turn){cards=read.cards;fill();}}
        catch(error){if(mine===asked && here===turn)notice.textContent=problem(error);}
      };
      return {code,channel,partner,place,brand,post};
    },f=>({code:f.code.value,channel:f.channel.value,partner:f.partner.value.trim() || null,place_id:f.place.value || null,
      post:f.brand.value ? {brand_id:f.brand.value,card_id:f.post.value,revision:cards.find(c=>c.card_id===f.post.value).revision} : null}),'Đã tạo mã nguồn.');
  }

  function draw(report) {
    body.replaceChildren();
    if(!known.places.length)add(body,'p','Chưa có nơi nào. Thêm showroom đầu tiên.','empty');
    if(writes()){newPlace();newSource();}
    rows('Theo nơi',report.by_place,(text,row)=>{
      const p=known.places.find(x=>x.id===row.id);if(!p)return;
      add(text,'strong',p.code+' · '+p.name);if(p.end)add(text,'span','Đã ngừng','state-chip');
      add(text,'p',KINDS[p.kind]+' · '+p.province+' · từ '+date(p.starts_on)+(p.ends_on ? ' đến '+date(p.ends_on) : ''));add(text,'p',counted(row));
      ending(text,p,'/'+encodeURIComponent(p.id)+'/end','Ngừng nơi này','Nơi đã ngừng không nhận biểu mẫu mới và không mở lại được.');
    },'Chưa có nơi nào được thêm.',report.total);
    const reasons=Object.entries(report.unknown_because);
    if(reasons.length)add(body,'p','Vì sao chưa rõ nơi: '+reasons.map(([key,n])=>n+' mục '+(INTAKE_UNKNOWN[key] || key)).join('; ')+'.');
    rows('Theo mã nguồn',report.by_source,(text,row)=>{
      const s=known.sources.find(x=>x.id===row.id);if(!s)return;
      add(text,'strong',sourceName(s.id));if(s.end)add(text,'span','Đã thu hồi','state-chip');
      add(text,'p',[CHANNELS[s.channel],s.place_id && placeName(s.place_id),s.post && 'Bài «'+s.post.title+'» bản '+s.post.revision].filter(Boolean).join(' · '));
      if(!s.end)add(text,'p','Gắn vào cuối liên kết: ?nguon='+s.code);
      add(text,'p',counted(row));
      ending(text,s,'/sources/'+encodeURIComponent(s.id)+'/end','Thu hồi mã này','Từ lúc thu hồi, mã không nhận nguồn mới. Khách đã ghi giữ nguyên.');
    },'Chưa có mã nguồn nào.',report.total);
    if(decides() && report.requests.length){
      const more=add(body,'details');add(more,'summary','Yêu cầu báo giá và nơi khách tới: '+report.requests.length);
      const list=add(more,'ul',null,'intake-list');
      for(const r of report.requests){
        const item=add(add(list,'li',null,'item'),'div');
        add(item,'strong',r.target_id);add(item,'p',moment(r.at)+' · '+described(r));
        const change=add(item,'details');add(change,'summary','Đặt lại nơi');correction(change,r,'Đã đổi nơi. Giá trị cũ vẫn nằm trong lịch sử.');
      }
    }
  }
  const typing=()=>[...body.querySelectorAll('.intake-form :is(input,select)')].some(e=>e.tagName==='SELECT' ? e.selectedIndex>0 : e.value!==e.defaultValue);
  async function load(message) {
    const mine=++turn;
    if(!client)return;
    if(!message)notice.textContent='Đang đọc nơi nhận khách…';
    try{
      const [list,report]=await Promise.all([api(url('')),api(url('/report'))]);
      if(mine!==turn)return;
      if(!message && typing()){notice.textContent='Bạn đang nhập dở nên phần này chưa đọc lại.';return;}
      const open=body.querySelectorAll('details[open]').length && [...body.querySelectorAll('details')].map(d=>d.open);
      known=list;draw(report);
      if(open && !message)[...body.querySelectorAll('details')].forEach((d,i)=>{d.open=!!open[i];});
      notice.textContent=(message || '').trim();
    }catch(error){if(mine===turn){clear();notice.textContent=problem(error);}}
  }
  function clear() {turn++;known={places:[],sources:[]};body.replaceChildren();notice.textContent='';}
  return {described,correction,clear,load,places:()=>known.places,decides,
    /* Another client, person or role: nothing of the one before stays on the page. */
    scope(t,r,c,b) {if(t!==tenant || r!==role || c!==client)clear();tenant=t;role=r;client=c;brands=b;root.hidden=!c;}};
}
