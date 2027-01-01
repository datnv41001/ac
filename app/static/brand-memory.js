/* What earlier work taught about this brand, shown where a campaign starts. Text from people is written with textContent only. */
function createBrandMemory(api,mayLeave,hasPending) {
  const by=id=>document.getElementById(id);
  const panel=by('brand-memory'), picker=by('memory-campaign'), board=by('memory-board'), notice=by('memory-notice');
  const kinds={decision:'Quyết định',correction:'Điều cần sửa',preference:'Sở thích của khách'};
  const states={in_use:'Đang dùng',proposed:'Chờ duyệt',rejected:'Không được duyệt',withdrawn:'Đã thôi dùng',expired:'Hết hạn'};
  const messages=[
    ['The item changed','Nội dung này vừa đổi. Danh sách đã được tải lại, hãy đọc bản mới.'],
    ['This revision already has a decision','Bản này đã có quyết định. Danh sách đã được tải lại.'],
    ['A second person decides','Cần một người khác duyệt điều bạn viết.'],
    ['An item ends in the future','Chọn ngày hết hạn từ ngày mai và trong vòng một năm.'],
    ['The item is out of date','Điều này đã hết hạn. Hãy sửa lại với ngày mới.'],
    ['The source is dated in the future','Ngày của nguồn đang nằm ở tương lai.'],
    ['The source differs','Tài liệu nguồn vừa đổi. Chọn lại tài liệu.'],
    ['Revision lacks current approved authority','Tài liệu nguồn không còn hiệu lực. Chọn nguồn khác.'],
    ['The source has another visibility','Tài liệu này có mức bảo mật khác. Hãy thôi dùng điều cũ rồi ghi một điều mới.'],
    ['Leave out phone numbers','Bỏ số điện thoại và email ra khỏi nội dung, vì điều đã ghi không xóa được.'],
  ];
  const say=error=>messages.find(([start])=>String(error.message).includes(start))?.[1]||error.message;
  const day=value=>new Date(value).toLocaleDateString('vi-VN');
  let tenant='', role='', actor='', rows=[], brands=[], cid='', followed='', epoch=0;
  const add=(parent,tag,text,cls)=>{const node=document.createElement(tag);if(text!=null)node.textContent=text;if(cls)node.className=cls;parent.append(node);return node;};
  const campaign=()=>rows.find(row=>row.id===cid);
  function root() {
    const brand=brands.find(row=>row.id===campaign().brand_id);
    return '/api/tenants/'+encodeURIComponent(tenant)+'/clients/'+encodeURIComponent(brand.client_id)+'/brands/'+encodeURIComponent(brand.id);
  }
  function clear() {epoch++;board.replaceChildren();notice.textContent='';}
  const editing=()=>hasPending?.(board) || board.querySelector('details[open]>form') || [...board.querySelectorAll('article>form input')].some(input=>input.value);
  function scope(nextTenant,nextRole,campaigns,brandRows,user) {
    if(nextTenant!==tenant || nextRole!==role || user!==actor || !campaigns.some(row=>row.id===cid)){clear();cid=followed='';}
    tenant=nextTenant;role=nextRole;actor=user;rows=campaigns;brands=brandRows;
    panel.hidden=!tenant || role==='client_viewer' || !rows.length;
    picker.replaceChildren(new Option('Chọn chiến dịch',''),...rows.map(row=>new Option(row.name,row.id)));picker.value=cid;
    // A refresh reads the memory again, unless somebody is writing in a form.
    if(cid && !editing())load(true);
  }
  async function open(id,focus=false) {
    const turn=epoch;
    if(cid && mayLeave){
      picker.value=cid;
      const allowed=await mayLeave({within:board});
      if(turn!==epoch)return;
      if(!allowed){notice.textContent='Đã giữ bản nháp ở chiến dịch đang chọn.';picker.focus();return;}
    }
    clear();cid=id;picker.value=id;load();
    if(focus)picker.focus();
  }
  picker.addEventListener('change',()=>open(picker.value));
  // The campaign opened by a link or in the control room is the one a person starts working on. Each is followed once, so that a refresh keeps the choice made here.
  function follow(id,explicit=false) {
    // Background refresh keeps a manual choice. An owner link always targets its own campaign.
    if((!explicit && id===followed) || !rows.some(row=>row.id===id))return;
    followed=id;
    if(id!==cid)open(id,explicit);
    else if(explicit){
      if(!editing())load(true);
      picker.focus();
    }
  }
  by('engine-select').addEventListener('change',event=>follow(event.target.value));
  const who=id=>id===actor?'bạn':'mã '+id.slice(0,8);
  const origin=(item,documents)=>item.source.type==='stated'?item.source.by+' ('+day(item.source.on+'T00:00')+')'
    :'tài liệu '+(documents.find(row=>row.id===item.source.revision_id)?.subject||item.source.revision_id.slice(0,8));
  function send(button,path,build) {
    let key,signature;
    return async event=>{
      event.preventDefault();if(button.disabled)return;
      const turn=epoch;
      button.parentElement.querySelector('.engine-error')?.remove();
      button.disabled=true;
      try{
        const payload=build(), next=JSON.stringify(payload);
        if(next!==signature){key=crypto.randomUUID();signature=next;}
        await api(path,'POST',{...payload,key});
        if(turn===epoch && await load()){notice.textContent='Đã ghi nhận.';notice.focus();}
      }catch(error){
        if(turn!==epoch)return;
        if(/^(The item changed|This revision already)/.test(error.message)){if(await load()){notice.textContent=say(error);notice.focus();}}
        else{add(button.parentElement,'small',say(error),'engine-error').setAttribute('role','alert');button.disabled=false;button.focus();}
      }
    };
  }
  function field(form,label,type,value='',max=0) {
    const input=add(add(form,'label',label),type==='textarea'?'textarea':'input');
    if(type!=='textarea')input.type=type;
    input.required=true;input.value=value;if(max)input.maxLength=max;
    return input;
  }
  function pick(form,label,options,value) {
    const select=add(add(form,'label',label),'select');
    for(const [id,name] of options)select.add(new Option(name,id));
    if(value)select.value=value;
    return select;
  }
  function editor(parent,title,documents,item) {
    const box=add(parent,'details'), form=add((add(box,'summary',title),box),'form'), stated=item?.source.type==='stated'?item.source:null;
    if(item)add(form,'small','Khi bạn gửi bản sửa, bản cũ ngừng được dùng ngay. Bản mới chờ người khác duyệt.');
    const kind=pick(form,'Loại',Object.entries(kinds),item?.kind), text=field(form,'Điều đã học','textarea',item?.text,600), why=field(form,'Vì sao cần nhớ','textarea',item?.why,600);
    const usable=documents.filter(row=>row.state==='approved');
    const source=pick(form,'Nguồn',[['','Lời của một người'],...usable.map(row=>[row.id,'Tài liệu '+row.subject+' · bản '+row.revision])],item?.source.revision_id||'');
    if(source.selectedIndex<0)source.value='';
    const person=field(form,'Ai nói, trong dịp nào','text',stated?.by,160), when=field(form,'Ngày nghe điều này','date',stated?.on);
    const sync=()=>{for(const input of [person,when]){input.disabled=!!source.value;input.parentElement.hidden=!!source.value;}};
    source.addEventListener('change',sync);sync();
    const until=field(form,'Dùng đến hết ngày','date',item&&item.state!=='expired'?new Date(item.valid_until).toLocaleDateString('sv-SE'):'');
    const topics=field(form,'Chỉ dùng cho chủ đề (cách nhau bằng dấu phẩy, để trống nếu dùng cho mọi việc)','text',item?.topics.join(', '));topics.required=false;
    const button=add(form,'button',item?'Gửi bản sửa':'Gửi để duyệt');button.type='submit';
    form.addEventListener('submit',send(button,root()+'/memory'+(item?'/'+item.item_id+'/corrections':''),()=>{
      const document=usable.find(row=>row.id===source.value);
      return {kind:kind.value,text:text.value,why:why.value,valid_until:new Date(until.value+'T23:59:59').toISOString(),
        topics:topics.value.split(',').map(part=>part.trim()).filter(Boolean),learned_in:item?item.learned_in:cid,
        source:document?{type:'knowledge',revision_id:document.id,digest:document.digest}:{type:'stated',by:person.value,on:when.value},
        ...(item?{expected_revision:item.revision,expected_digest:item.digest}:{})};
    }));
  }
  function card(parent,item,documents,mayDecide,reason) {
    const box=add(parent,'article',null,'engine-preview');
    add(box,'strong',item.text);
    add(box,'p',kinds[item.kind]+'. Vì sao: '+item.why);
    if(reason)add(box,'p','Được gợi ý vì '+(reason.topics.length?'chiến dịch có nhắc đến: '+reason.topics.join(', '):'áp dụng cho mọi việc của thương hiệu')+'.');
    else add(box,'p',(states[item.state]||'Nguồn không còn hiệu lực')+(item.topics.length?'. Chỉ dùng cho chủ đề: '+item.topics.join(', ')+'.':''));
    if(item.ended)add(box,'p','Lý do: '+item.ended.reason);
    add(box,'small','Nguồn: '+origin(item,documents)+' · Người ghi: '+who(item.written_by)+(item.approved_by?' · Người duyệt: '+who(item.approved_by):'')
      +' · Dùng đến '+day(item.valid_until)+(item.learned_in?' · Học từ chiến dịch '+(rows.find(row=>row.id===item.learned_in)?.name||item.learned_in.slice(0,8)):''));
    if(role==='viewer')return;
    const own=item.written_by===actor, choices=[];
    if(item.state==='proposed' && mayDecide && !own)choices.push(['approve','Duyệt'],['reject','Không duyệt']);
    if(!['withdrawn','rejected'].includes(item.state) && (mayDecide||own))choices.push(['withdraw','Thôi dùng']);
    if(item.state==='proposed' && own)add(box,'p','Cần một người khác duyệt.');
    if(choices.length){
      const form=add(box,'form'), reasonField=field(form,'Lý do quyết định','text','',160);
      for(const [decision,label] of choices){
        const button=add(form,'button',label);button.type='button';
        const run=send(button,root()+'/memory/'+item.item_id+'/decisions',()=>({decision,reason:reasonField.value,expected_revision:item.revision,expected_digest:item.digest}));
        button.addEventListener('click',event=>{if(form.reportValidity())run(event);});
      }
      form.addEventListener('submit',event=>event.preventDefault());
    }
    editor(box,'Sửa lại',documents,item);
  }
  async function load(preserveDraft=false) {
    if(!cid)return;
    const turn=++epoch;notice.textContent='Đang tải…';
    try{
      const get=path=>api(path);
      const [offer,all,...documents]=await Promise.all([get('/api/tenants/'+encodeURIComponent(tenant)+'/campaigns/'+encodeURIComponent(cid)+'/memory'),get(root()+'/memory'),
        ...['guidelines','source'].map(kind=>get(root()+'/knowledge/revisions?limit=100&kind='+kind))]);
      if(turn!==epoch)return;
      // A user may start a draft while a passive read is in flight.
      if(preserveDraft && editing()){notice.textContent='';return;}
      const papers=documents.flat(), used=new Set(offer.items.map(item=>item.item_id));
      board.replaceChildren();
      add(board,'h4','Nên nhớ khi làm chiến dịch này ('+offer.items.length+(offer.more?'+':'')+')');
      if(!offer.items.length)add(board,'p','Chưa có điều nào được duyệt cho chiến dịch này.');
      for(const item of offer.items)card(board,item,papers,all.may_decide,item.offered_because);
      const waiting=all.items.filter(item=>item.state==='proposed'), rest=all.items.filter(item=>item.state!=='proposed' && !used.has(item.item_id));
      if(waiting.length){add(board,'h4','Chờ duyệt ('+waiting.length+')');for(const item of waiting)card(board,item,papers,all.may_decide);}
      if(rest.length){
        const box=add(board,'details');add(box,'summary','Không gợi ý cho chiến dịch này ('+rest.length+')');
        for(const item of rest)card(box,item,papers,all.may_decide);
      }
      if(all.more)add(board,'p','Danh sách quá dài: một số điều cũ không hiện ở đây.');
      if(role!=='viewer')editor(board,'Ghi một điều mới học',papers);
      notice.textContent='';return true;
    }catch(error){if(turn===epoch)notice.textContent=say(error);}
  }
  return {scope,follow};
}
