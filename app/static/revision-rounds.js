/* Revision rounds: every request of a customer on a sent version, counted against the number in the signed statement of work. Staff say why
   the version came back; an approver decides on a round beyond the number. The count comes from the server. Every text is written with
   textContent, and a redrawn list keeps what somebody has typed but not saved. */
/* The refusals of this rule in plain words. A round is also stopped on the screens where a document is saved, so app.js asks here. */
function revisionRoundText(text) {
  const where=' Mở màn hình «Hợp đồng phạm vi công việc», mục «Vòng sửa của khách».';
  const said=[['Record the reason why the customer returned','Chưa lưu được: hãy ghi lý do khách trả lại bản này trước (lỗi của chúng tôi hay yêu cầu mới).'+where],
    ['an approver makes it free or offers','Chưa lưu được: vòng sửa này vượt số đã thỏa thuận. Quản trị viên hoặc chủ sở hữu cần chọn làm miễn phí hoặc tính giá.'+where],
    ['starts when the customer has signed its price','Chưa lưu được: vòng sửa này vượt số đã thỏa thuận và đang chờ khách ký giá.'+where],
    ['count of this document changed','Số đếm vừa thay đổi. Danh sách đã được đọc lại, hãy xem rồi làm lại.'],['has started as our own','Vòng này đã làm như lỗi của chúng tôi nên không chuyển thành yêu cầu mới được.'],
    ['round has started, so','Vòng này đã bắt đầu nên không tính giá được nữa.'],['price was offered already','Đã có giá cho vòng này. Đổi giá trong chính phiếu giá đó.'],
    ['not beyond the agreed number','Yêu cầu này không còn vượt số vòng đã gồm. Danh sách đã được đọc lại.'],['This request is not counted','Yêu cầu này không được tính vòng nữa. Danh sách đã được đọc lại.'],
    ['approver changes the price of a revision','Chỉ quản trị viên hoặc chủ sở hữu đổi giá của một vòng sửa.'],['approver takes back a price','Phiếu giá đã gửi khách: chỉ quản trị viên hoặc chủ sở hữu rút lại.'],
    ['approver says that a document is under','Chỉ quản trị viên hoặc chủ sở hữu chuyển tài liệu sang hợp đồng khác hoặc ra ngoài các hợp đồng.']];
  return said.find(([part])=>text.includes(part))?.[1] || text;
}

function createRevisionRounds(api, openStatements) {
  const by=id=>document.getElementById(id);
  const root=by('rounds-desk'), list=by('rounds-list'), notice=by('rounds-notice'), reload=by('rounds-reload');
  let tenant='', role='', user='', clients=[], data=null, turn=0, focus=null;
  const drafts=new Map();
  const add=(parent,tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;parent.append(n);return n;};
  const money=(minor,currency)=>{const text=String(minor).padStart(3,'0'), cents=text.slice(-2);return text.slice(0,-2).replace(/\B(?=(\d{3})+(?!\d))/g,'.')+(cents==='00'?'':','+cents)+' '+currency;};
  const url=rest=>'/api/tenants/'+encodeURIComponent(tenant)+'/revision-rounds'+rest;
  const approver=()=>['admin','owner'].includes(role), writes=()=>role==='editor' || approver();
  const problem=error=>'Không thực hiện được: '+error.message;
  const draft=id=>{if(!drafts.has(id))drafts.set(id,{});return drafts.get(id);};

  /* A control whose value outlives a redraw. A changed value is a new request, so it gets a new key. */
  function keep(el,id,name,initial) {
    const held=draft(id);
    el.value=held[name] ?? initial;
    el.addEventListener('input',()=>{held[name]=el.value;held.key='';});
    return el;
  }
  async function load() {
    const mine=++turn;
    const found=await api(url(''));
    if(mine!==turn)return;
    data=found;render();
  }
  async function send(item,line,button,part,body,done) {
    const mine=turn, held=draft(line.id);
    button.disabled=true;
    try {
      held.key=held.key || crypto.randomUUID();
      await api(url('/'+encodeURIComponent(line.id)+'/'+part),'POST',{key:held.key,digest:line.digest,sequence:item.sequence,...body});
      if(mine!==turn)return;
      drafts.delete(line.id);notice.textContent=done;
    } catch(error) {
      if(mine!==turn)return;
      notice.textContent=problem(error);button.disabled=false;
      if(error.status!==409)return;
      held.key='';
    }
    focus=item.deliverable_id;
    await load().catch(error=>{notice.textContent=problem(error);button.disabled=false;});
  }

  function reasonForm(parent,item,line) {
    const form=add(parent,'form',null,'rounds-form'), offers=data.agreements.filter(a=>a.client_id===item.client_id);
    const why=add(add(form,'label','Vì sao khách trả lại bản này?'),'select');why.required=true;
    for(const [value,text] of [['','Chọn lý do'],['our_mistake','Chúng tôi làm sai (không tính vòng)'],['new_wish','Khách có yêu cầu mới (tính một vòng)']])why.add(new Option(text,value));
    keep(why,line.id,'reason',line.reason || '');
    const under=add(add(form,'label','Tính theo hợp đồng'),'select');
    if(!item.sow_id && offers.length!==1)under.add(new Option('Chọn hợp đồng',''));
    for(const a of offers)under.add(new Option(a.title+' ('+a.included+' vòng)',a.id));
    if(approver() || item.outside)under.add(new Option('Ngoài các hợp đồng có số vòng','none'));
    under.required=true;
    keep(under,line.id,'under',item.outside ? 'none' : item.sow_id || (offers.length===1 ? offers[0].id : ''));
    const note=add(add(form,'label','Giải thích (khách sẽ đọc được)'),'textarea');
    Object.assign(note,{required:true,minLength:5,maxLength:400,rows:2});
    keep(note,line.id,'note',line.note || '');
    const button=add(form,'button','Ghi lý do');button.type='submit';
    form.onsubmit=event=>{
      event.preventDefault();
      if(form.reportValidity())send(item,line,button,'reason',{reason:why.value,note:note.value.trim(),sow_id:under.value==='none' ? null : under.value},'Đã ghi lý do.');
    };
  }
  function freeButton(parent,item,line,text) {
    const button=add(parent,'button',text,'secondary');button.type='button';
    button.onclick=()=>{draft(line.id).key='';send(item,line,button,'choice',{choice:'free'},'Vòng này làm miễn phí, có thể bắt đầu sửa.');};
  }
  function choiceForm(parent,item,line) {
    const box=add(parent,'div',null,'rounds-choice');
    add(box,'p','Đây là vòng thứ '+line.position+', hợp đồng gồm '+item.included+' vòng. Chưa được bắt đầu sửa.','rounds-alert');
    if(!approver()){add(box,'p','Quản trị viên hoặc chủ sở hữu chọn làm miễn phí hay tính giá.');return;}
    freeButton(box,item,line,'Làm miễn phí');
    const form=add(box,'form',null,'rounds-form'), currency=data.agreements.find(a=>a.id===item.sow_id)?.currency || '';
    const price=add(add(form,'label','Hoặc tính giá ('+currency+')'),'input');
    Object.assign(price,{required:true,inputMode:'decimal',pattern:'[0-9]{1,12}([.][0-9]{1,2})?',placeholder:'Ví dụ 500000',maxLength:15,autocomplete:'off'});
    keep(price,line.id,'price','');
    const button=add(form,'button','Gửi giá cho khách ký');button.type='submit';
    form.onsubmit=event=>{event.preventDefault();if(form.reportValidity())send(item,line,button,'choice',{choice:'priced',price_amount:price.value.trim()},'Đã lập phiếu giá. Khách ký ở «Hợp đồng phạm vi công việc».');};
  }
  function row(parent,item,line) {
    const li=add(parent,'li');li.dataset.id=line.id;
    add(li,'p','Bản '+line.version+(line.position ? ' · vòng '+line.position : '')+' · '+line.state_text+(line.price_minor ? ' · '+money(line.price_minor,line.currency) : ''),'rounds-state');
    add(li,'p','Khách yêu cầu: '+line.request);
    if(line.note)add(li,'p','Lý do đã ghi: '+line.note);
    if(!writes() || ['before_agreement','withdrawn'].includes(line.state))return;
    if(line.state==='needs_choice' && !line.started)choiceForm(li,item,line);
    if(line.state==='waiting_customer' || line.state==='priced'){
      const box=add(li,'div',null,'rounds-choice'), open=add(box,'button','Xem phiếu giá','secondary');open.type='button';open.onclick=()=>openStatements(line.order_id);
      if(approver())freeButton(box,item,line,'Đổi sang miễn phí');
    }
    if(line.state==='needs_reason'){reasonForm(li,item,line);return;}
    const more=add(li,'details');add(more,'summary','Sửa lý do');
    more.open=Boolean(draft(line.id).note ?? draft(line.id).reason ?? draft(line.id).under);
    reasonForm(more,item,line);
  }
  function render() {
    list.replaceChildren();
    if(!data.agreements.length)add(list,'p','Chưa có hợp đồng nào nêu số vòng sửa mà khách đã ký. Ghi số vòng khi lập hợp đồng ở phần trên.','empty');
    else if(!data.items.length)add(list,'p','Khách chưa trả lại bản nào.','empty');
    for(const item of data.items){
      const card=add(list,'article',null,'panel rounds-card');card.dataset.id=item.deliverable_id;
      add(card,'h3',item.title);
      add(card,'p',(clients.find(c=>c.id===item.client_id)?.name || 'Khách hàng')+(item.sow_title ? ' · Hợp đồng: '+item.sow_title : ''));
      add(card,'p',item.included==null ? 'Đã đếm '+item.used+' vòng' : 'Đã đếm '+item.used+' vòng, hợp đồng gồm '+item.included+' vòng','rounds-count');
      const lines=add(card,'ol');
      for(const line of item.lines)row(lines,item,line);
      if(focus===item.deliverable_id){const head=card.querySelector('h3');head.tabIndex=-1;head.focus();focus=null;}
    }
    if(data.more)add(list,'p','Chỉ hiện 100 tài liệu khách trả lại gần đây nhất.');
  }
  function read(){load().catch(error=>{notice.textContent=problem(error);});}
  reload.onclick=()=>{notice.textContent='';read();};

  function scope(t,r,c,u) {
    if(t!==tenant || r!==role || u!==user){turn++;data=null;drafts.clear();notice.textContent='';list.replaceChildren();}
    tenant=t;role=r;user=u;clients=c || [];
    root.hidden=!t || !['viewer','editor','admin','owner'].includes(r);
    if(!root.hidden)read();
  }
  return {scope};
}
