/* A request in plain words, read by fixed rules and shown back field by field. Nothing is stored: the corrected values only fill a form
   that is already on another screen, and that form still waits for its own button. Text is written with textContent only. */
function createRequestReader(api, {go, say}) {
  const by=id=>document.getElementById(id);
  const panel=by('request-reader'), fold=by('request-reader-new'), form=by('request-reader-form'), notice=by('request-reader-notice'), result=by('request-reader-result');
  const box=form.elements.text, press=form.querySelector('button');
  const chips={read:'Đã đọc',check:'Cần xem lại',missing:'Còn thiếu',optional:'Chưa nêu',edited:'Bạn đã sửa'};
  const numbers={budget:1e9,time:180}; // the most the task form takes
  let tenant='', brands=[], campaigns=[], used=false, turn=0, last=null, rows={}, toTask=null;

  const add=(parent,tag,text,cls)=>{const node=document.createElement(tag);if(text!=null)node.textContent=text;if(cls)node.className=cls;parent.append(node);return node;};
  const values=()=>Object.fromEntries(Object.entries(rows).map(([id,row])=>[id,row.input.value.trim()]));
  const edited=()=>Object.values(rows).some(row=>row.input.value!==row.first);
  function lacking() {return Object.values(rows).filter(row=>row.needed && !row.input.value.trim()).map(row=>row.label);}
  function standing() {
    const names=lacking();
    notice.textContent=names.length?'Còn thiếu '+names.length+' ý để lập kế hoạch: '+names.join(', ')+'.':'Đã có đủ các ý chính. Hãy xem lại từng ô trước khi dùng.';
  }
  function clear() {turn++;last=null;rows={};toTask=null;result.replaceChildren();notice.textContent='';press.disabled=false;}

  function field(item) {
    const row=add(result,'div',null,'item'), label=add(row,'label',item.label), input=add(label,'input');
    input.name='request-'+item.id;
    if(item.id in numbers){input.type='number';input.min=item.id==='time'?'1':'0';input.max=numbers[item.id];input.step='1';}
    else{input.type='text';input.maxLength=240;}
    input.value=item.value;
    const chip=add(row,'span',null,'state-chip');
    const mark=state=>{if(state==='missing'&&!item.needed)state='optional';chip.textContent=chips[state];if(state==='check'||state==='missing')chip.dataset.tone='attention';else delete chip.dataset.tone;};
    mark(item.state);
    if(item.quotes.length)add(row,'small','Từ lời bạn viết: '+item.quotes.map(words=>'«'+words+'»').join(', '));
    const help=[item.note, item.value?'':item.question+' Người trả lời được: '+item.who+'.'].filter(Boolean).join(' ');
    if(help){const line=add(row,'p',help);line.id='request-help-'+item.id;input.setAttribute('aria-describedby',line.id);}
    rows[item.id]={input,label:item.label,needed:item.needed,first:input.value};
    input.addEventListener('input',()=>{mark(input.value===rows[item.id].first?item.state:input.value.trim()?'edited':'missing');standing();});
  }
  function draw(reading) {
    result.replaceChildren();rows={};last=reading;
    if(reading.hint==='diagnosis') {
      const line=add(result,'p','Bạn đang hỏi vì sao kết quả chưa tốt. Muốn trả lời cần có số liệu: nhập ở ');
      const link=add(line,'a','Tri thức, phần «Số liệu đã nhập»');link.href='#/knowledge';
      line.append(', rồi đặt câu hỏi ở «Giữ, đổi, dừng hay thử nghiệm» trên màn này.');
    }
    for(const item of reading.fields)field(item);
    if(reading.unread.length) {
      add(result,'p','Những ý chưa dùng tới:');
      const list=add(result,'ul');for(const words of reading.unread)add(list,'li',words);
    }
    const bar=add(result,'div',null,'request-reader-go');
    const toCampaign=add(bar,'button','Điền vào phiếu tạo chiến dịch','secondary');toCampaign.type='button';toCampaign.onclick=fillCampaign;
    toTask=add(bar,'button','Điền vào phiếu giao việc Marketing','secondary');toTask.type='button';toTask.onclick=fillTask;
    offer();standing();
  }
  // The task form exists for a team working for its own company, and a task belongs to a campaign.
  function offer() {if(toTask)toTask.hidden=document.body.dataset.workspaceMode!=='inhouse'||!campaigns.length;}

  function put(control,value) {
    if(!control||!value)return;
    control.value=value;
    for(const kind of ['input','change'])control.dispatchEvent(new Event(kind,{bubbles:true}));
  }
  const free=controls=>!controls.some(control=>control?.value.trim()) || window.confirm('Phiếu này đang có nội dung. Thay bằng yêu cầu vừa đọc?');
  function numbersFit() {
    const wrong=['budget','time'].map(id=>rows[id].input).find(input=>!input.checkValidity());
    if(wrong){notice.textContent='Ô «'+wrong.labels[0].firstChild.textContent+'» cần số nguyên từ '+wrong.min+' đến '+Number(wrong.max).toLocaleString('vi-VN')+'.';wrong.focus();}
    return !wrong;
  }
  function filled(target,text) {
    // The words now stand in the other form, which guards them itself.
    panel.dispatchEvent(new CustomEvent('amc-saved',{bubbles:true}));
    say(text);target.focus();
  }
  function fillCampaign() {
    if(!numbersFit())return;
    const v=values(), target=by('campaign-form'), c=target.elements;
    if(!free([c.name,c.objective,c.brief]))return;
    go('settings');
    document.querySelector('.settings-picker button[aria-controls="campaign-form"]').click();
    if(brands.some(brand=>brand.id===last.brand_id))put(c.brand_id,last.brand_id);else if(brands.length===1)put(c.brand_id,brands[0].id);
    const lines=Object.entries(v).filter(([,value])=>value).map(([id,value])=>
      '- '+rows[id].label+': '+(id in numbers?Number(value).toLocaleString('vi-VN'):value));
    for(const control of [c.name,c.objective,c.brief])control.value='';
    put(c.name,v.product && v.product[0].toUpperCase()+v.product.slice(1));put(c.objective,v.goal);
    put(c.brief,last.text+(lines.length?'\n\nĐã xem lại:\n'+lines.join('\n'):''));
    const empty=[c.brand_id,c.name,c.objective].find(control=>!control.value);
    filled(empty||target.querySelector('button[type=submit]'),'Đã điền phiếu chiến dịch, chưa lưu. Xem lại rồi bấm «Tạo chiến dịch».');
  }
  function fillTask() {
    if(!numbersFit())return;
    const v=values(), entry=document.querySelector('#workforce-panel [data-task-entry]');
    // While that panel is being read again it is inert, and what is written into it would be drawn over.
    if(!entry||entry.closest('[inert]')){notice.textContent='Phiếu giao việc đang được tải lại. Chờ vài giây rồi bấm lại.';notice.focus();return;}
    const limits=Boolean(v.budget && v.time), many=v.channel.includes(',');
    const intent={purpose:v.goal,product:v.product,audience:v.audience,channel:many?'':v.channel,region:v.region,locale:'vi-VN',
      buyer_action:last.buyer_action,max_media_budget_vnd:limits?v.budget:'',max_duration_days:limits?v.time:''};
    if(!free(['purpose','product','audience','channel','region'].map(name=>entry.querySelector('[name="'+name+'"]'))))return;
    go('workforce');
    for(let node=entry;node;node=node.parentElement)if(node.tagName==='DETAILS')node.open=true;
    for(const [name,value] of Object.entries(intent)) {
      const control=entry.querySelector('[name="'+name+'"]');
      if(control&&control.tagName!=='SELECT')control.value='';
      put(control,value);
    }
    const empty=[...entry.querySelectorAll('input,select,textarea')].find(control=>!control.value && !['buyer_input','exclusions'].includes(control.name));
    filled(empty||entry.querySelector('button'),'Đã điền phiếu giao việc, chưa gửi. Hãy điền các ô còn trống.'
      +(many?' Mỗi nhiệm vụ dùng một kênh, hãy chọn một trong: '+v.channel+'.':'')
      +(limits?'':' Chưa có giới hạn vì thiếu trần chi phí hoặc số ngày.'));
  }

  form.addEventListener('submit',async event=>{
    event.preventDefault();if(press.disabled)return;
    if(edited() && !window.confirm('Đọc lại sẽ thay các ô bạn đã sửa. Tiếp tục?'))return;
    const text=box.value.trim(), mine=++turn;
    press.disabled=true;notice.textContent='Đang đọc…';
    try{
      const reading=await api('/api/tenants/'+encodeURIComponent(tenant)+'/request-readings','POST',{text});
      if(mine!==turn)return;
      draw({...reading,text});notice.focus();
    }catch(error){if(mine===turn)notice.textContent=error.message+' Lời bạn viết vẫn còn ở ô trên.';}
    finally{if(mine===turn)press.disabled=false;}
  });
  box.addEventListener('input',()=>{used=true;if(last)notice.textContent='Bạn đã sửa lời viết. Bấm «Đọc yêu cầu» để đọc lại.';});
  fold.querySelector('summary').addEventListener('click',()=>{used=true;});

  return {scope(id,role,itsCampaigns,itsBrands) {
    if(id!==tenant){tenant=id;used=false;form.reset();clear();}
    campaigns=itsCampaigns;brands=itsBrands;
    panel.hidden=!tenant||!['owner','admin','editor'].includes(role);
    if(!used)fold.open=!campaigns.length; // daily users see their campaigns first
    offer();
  }};
}
