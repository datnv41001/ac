/* Lead desk (WF-01): each person who wrote in is one card with every form and consent, the statement of work and the onboarding.
   What a person typed can be erased: one administrator asks, another one decides. The form stays on its card and in every count.
   Matching happens on the server; here a person corrects it. Every card is masked. Individual contact access requires a separate audited request.
   Every text is written with textContent. A redrawn list keeps what somebody has typed but not saved. */
function createLeadDesk(api) {
  const by=id=>document.getElementById(id);
  const root=by('lead-desk'), picker=by('lead-client'), fresh=by('lead-new'), form=by('lead-form'), list=by('lead-list'), notice=by('lead-notice');
  const steps={new:['Chưa có hợp đồng phạm vi',''],signoff_needed:['Chờ khách ký hợp đồng','attention'],signed:['Đã ký, chưa khởi động',''],
    onboarding:['Đang khởi động',''],confirm_onboarding:['Điều khoản đổi, cần xác nhận lại','attention']};
  const purposes={quote_request:'Nhận báo giá',appointment_request:'Hẹn lịch',newsletter:'Nhận bản tin',offers:'Nhận ưu đãi',service_follow_up:'Chăm sóc sau dịch vụ'};
  const kinds={phone:'số điện thoại',email:'địa chỉ thư'};
  const said=[['changed since','Thông tin của khách này vừa thay đổi. Danh sách đã được đọc lại, hãy xem rồi làm lại.'],
    ['statement of work changed','Hợp đồng vừa có bản mới. Hãy bấm «Đọc lại» và xem bản hiện tại.'],['is linked','Khách này không còn gắn với hợp đồng nào.'],['has not signed','Khách chưa ký bản hiện tại của hợp đồng.'],
    ['already belongs','Hợp đồng này đã gắn với một khách khác trong danh sách.'],['already has a statement','Khách này đã có hợp đồng. Hãy chuyển biểu mẫu của khách kia sang đây.'],
    ['already recorded','Biểu mẫu này đã được ghi trước đó.'],['in the future','Thời điểm gửi không thể ở tương lai.']];
  let tenant='', role='', user='', clients=[], brands=[], leads=[], sows=[], turn=0, built='', loaded='', wanted=1, deciders=[], onlyErasure=false;
  const add=(parent,tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;parent.append(n);return n;};
  const when=value=>new Date(value).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'});
  const money=(amount,currency)=>{const [whole,cents]=amount.split('.');return whole.replace(/\B(?=(\d{3})+(?!\d))/g,'.')+(cents==='00'?'':','+cents)+' '+currency;};
  const url=rest=>'/api/tenants/'+encodeURIComponent(tenant)+'/clients/'+encodeURIComponent(picker.value)+'/leads'+rest;
  const writes=()=>['editor','admin','owner'].includes(role), records=()=>['admin','owner'].includes(role);
  const ofClient=()=>brands.filter(b=>b.client_id===picker.value);
  const brandName=id=>brands.find(b=>b.id===id)?.name || 'thương hiệu khác';
  const GONE='Đã xóa thông tin';
  const known=lead=>lead.forms.find(f=>!f.contact.erased)?.contact;
  const personName=lead=>known(lead)?.name || GONE;
  const day=value=>value.split('-').reverse().join('/');
  const problem=error=>said.find(([part])=>error.message.includes(part))?.[1] || (error.status===422
    ? 'Chưa lưu được. Kiểm tra số điện thoại và địa chỉ thư; tên biểu mẫu, trang, lời đồng ý và lý do không được chứa số điện thoại, địa chỉ thư hay phần sau dấu hỏi của đường dẫn.'
    : [401,403,404].includes(error.status) ? 'Bạn không có quyền làm việc này, hoặc mục này không còn.' : 'Không thực hiện được: '+error.message);
  const where=createIntakePlaces(api,(message,inPlaces)=>load(inPlaces ? '' : message,'',inPlaces ? message : ' '));
  function field(parent,label,tag,extra) {
    const el=add(add(parent,'label',label),tag);
    Object.assign(el,extra || {});
    return el;
  }
  const choose=(parent,label,options)=>{const el=field(parent,label,'select',{required:true});for(const [value,name] of options)el.add(new Option(name,value));return el;};

  /* Another customer or a new brand changes only the choice of brands: what somebody typed stays. */
  function buildForm() {
    const key=[tenant,user,role].join('|');
    if(!records() || !picker.value){built='';form.replaceChildren();return;}
    if(built!==key){built=key;form.replaceChildren();drawForm();}
    const brand=form.querySelector('select'), before=brand.value;
    brand.replaceChildren(...ofClient().map(b=>new Option(b.name,b.id)));
    if([...brand.options].some(o=>o.value===before))brand.value=before;
  }
  function drawForm() {
    let request='';
    form.oninput=()=>{request='';};
    const brand=choose(form,'Gửi cho thương hiệu',[]);
    const name=field(form,'Họ tên người gửi','input',{required:true,maxLength:200,autocomplete:'off'});
    const phone=field(form,'Số điện thoại','input',{type:'tel',maxLength:60,placeholder:'0900 000 678',autocomplete:'off'});
    const email=field(form,'Địa chỉ thư','input',{type:'email',maxLength:200,autocomplete:'off'});
    const need=field(form,'Khách cần gì','textarea',{required:true,maxLength:1000});
    const source=field(form,'Tên biểu mẫu','input',{required:true,maxLength:200,placeholder:'Biểu mẫu báo giá'});
    const page=field(form,'Trang có biểu mẫu','input',{required:true,maxLength:200,placeholder:'/bao-gia'});
    const at=field(form,'Khách gửi lúc','input',{type:'datetime-local',required:true});
    const keep=field(form,'Giữ thông tin liên hệ đến ngày (nếu có)','input',{type:'date'});
    const place=choose(form,'Khách tới từ nơi nào',[['','Chưa rõ nơi']]), code=field(form,'Mã nguồn trên liên kết (không bắt buộc)','input',{maxLength:200,autocomplete:'off'});
    place.required=false;place.dataset.places='';
    const agreed=add(form,'fieldset');add(agreed,'legend','Khách đồng ý cho dùng thông tin để');
    const boxes=Object.entries(purposes).map(([value,text])=>{const label=add(agreed,'label',null,'lead-check'), box=add(label,'input');box.type='checkbox';box.value=value;add(label,'span',text);return box;});
    const wording=field(form,'Nguyên văn câu đồng ý trên biểu mẫu','input',{maxLength:200});
    const expires=field(form,'Đồng ý đến (nếu có)','input',{type:'datetime-local'});
    expires.required=false;
    const test=add(form,'label',null,'lead-check'), sure=add(test,'input');sure.type='checkbox';sure.required=true;add(test,'span','Đây là dữ liệu thử, không phải người thật');
    const button=add(form,'button','Ghi biểu mẫu');button.type='submit';
    form.onsubmit=async event=>{
      event.preventDefault();
      const ticked=boxes.filter(b=>b.checked);
      phone.setCustomValidity(phone.value.trim() || email.value.trim() ? '' : 'Ghi số điện thoại hoặc địa chỉ thư');
      wording.required=ticked.length>0;
      if(!form.reportValidity())return;
      const mine=turn;
      request=request || crypto.randomUUID();button.disabled=picker.disabled=true;
      try{
        const made=await api(url('/forms'),'POST',{key:request,synthetic:true,brand_id:brand.value,form:source.value,page:page.value,received_at:new Date(at.value).toISOString(),
          name:name.value,phone:phone.value.trim() || null,email:email.value.trim() || null,need:need.value,consents:ticked.map(b=>({purpose:b.value,wording:wording.value,...(expires.value?{valid_until:new Date(expires.value).toISOString()}:{})})),
          ...(keep.value ? {keep_until:keep.value} : {}),...(place.value ? {place_id:place.value} : {}),...(code.value.trim() ? {source_code:code.value.trim()} : {})});
        if(mine!==turn)return;
        request='';form.reset();
        await load(made.joined ? 'Đã thêm biểu mẫu vào khách đã có, vì trùng '+made.matched_on.map(k=>kinds[k]).join(' và ')+'.'
          : made.candidates.length ? 'Đã ghi thành khách mới. Có '+made.candidates.length+' khách dùng cùng thông tin liên hệ: hãy xem và chọn.' : 'Đã ghi khách mới.',made.lead_id);
      }catch(error){if(mine===turn)notice.textContent=problem(error);}
      finally{button.disabled=picker.disabled=false;}
    };
    phone.oninput=email.oninput=()=>phone.setCustomValidity('');
  }

  /* One small form of a card. Its key stays the same until a value changes, so a repeated click is not a second decision. */
  function decision(parent,lead,route,text,fields,body,done,part='') {
    const box=add(parent,'form',null,'lead-decision'), read=fields(box), button=add(box,'button',text,'secondary');
    let request='';
    box.dataset.keep=[lead.id,route,part].join('|');
    button.type='submit';box.oninput=()=>{request='';};
    box.onsubmit=async event=>{
      event.preventDefault();
      if(!box.reportValidity())return;
      const mine=turn;
      request=request || crypto.randomUUID();button.disabled=true;
      try{
        const made=await api(url('/'+encodeURIComponent(lead.id)+'/'+route),'POST',{key:request,expected_revision:lead.revision,...body(read)});
        if(mine!==turn)return;
        box.reset();await load(done,made.lead_id);
      }catch(error){
        if(mine!==turn)return;
        button.disabled=false;
        if(error.message.includes('changed since'))await load(problem(error),lead.id);else notice.textContent=problem(error);
      }
    };
  }

  function sent(parent,lead,item) {
    const li=add(parent,'li'), c=item.contact;
    add(li,'strong','Phiếu '+(lead.forms.indexOf(item)+1)+' · '+item.form+' · '+item.page);
    add(li,'p',when(item.received_at)+' · '+brandName(item.brand_id));
    if(c.erased){
      const e=item.erasure, held=Object.keys(kinds).filter(k=>item.guard[k]?.blocked).map(k=>kinds[k]);
      add(li,'p',GONE+(e.at ? ' lúc '+when(e.at)+' · Người duyệt: '+amcStaff.author(e.by) : '')+'. Phiếu vẫn được đếm trong báo cáo.','lead-erased');
      if(held.length)add(li,'p','Vẫn chặn liên hệ theo '+held.join(' và ')+' của phiếu này, kể cả khi nhập lại.','lead-alert');
    }else{
      add(li,'p',[c.name,c.phone,c.email].filter(Boolean).join(' · '));
      add(li,'p','Cần: '+c.need);
      if(item.erasure.keep_until)add(li,'p',(item.erasure.overdue ? 'Đã quá ngày giữ thông tin: ' : 'Giữ thông tin đến: ')+day(item.erasure.keep_until),item.erasure.overdue ? 'lead-alert' : '');
    }
    add(li,'p',where.described(item));
    for(const move of item.place_moves)add(li,'p','Đã đổi nơi lúc '+when(move.at)+': '+where.described({place_id:move.from,place_reason:'not_named'})+' → '+where.described({place_id:move.to,place_reason:'set_by_person'})+'. '+move.reason);
    if(where.decides()){
      const change=add(li,'details');add(change,'summary','Đặt lại nơi của phiếu này');
      where.correction(change,{...item,kind:'form',target_id:item.id,campaign_id:null},'Đã đổi nơi. Giá trị cũ vẫn nằm trong lịch sử.');
    }
    if(item.matched_on.length)add(li,'p','Ghép vào khách này vì trùng '+item.matched_on.map(k=>kinds[k]).join(' và ')
      +(item.differs_on.length ? ', nhưng '+item.differs_on.map(k=>kinds[k]).join(' và ')+' khác. Hãy kiểm tra.' : '.'));
    const others=leads.filter(l=>l.id!==lead.id), waits=item.candidates.length>0, only=lead.forms.length===1;
    if(!writes() || only && !waits && !others.length)return;
    const more=add(li,'details');more.open=waits;add(more,'summary',waits ? 'Ai đã gửi biểu mẫu này?' : only ? 'Cùng người với một khách khác?' : 'Không phải cùng một người?');
    decision(more,lead,'placements','Lưu',box=>{
      const first=others.filter(l=>item.candidates.includes(l.id)), rest=others.filter(l=>!first.includes(l));
      const named=[...first,...rest].map(l=>[l.id,'Cùng người với '+personName(l)+' ('+l.forms.length+' biểu mẫu, '+(known(l)?.phone || known(l)?.email || 'không còn thông tin liên hệ')+')']);
      return [choose(box,'Biểu mẫu này là của',[...(waits && !only ? [[lead.id,'Đúng người ở thẻ này, giữ nguyên']] : []),
        ...(only && !waits ? [] : [['',only ? 'Người khác, để riêng' : 'Người khác, tách thành khách mới']]),...named]),
        field(box,'Vì sao','input',{required:true,maxLength:200,placeholder:'Đừng ghi tên hay số của khách'})];
    },([to,why])=>({form_id:item.id,to_lead:to.value || null,reason:why.value,
      expected_target_revision:leads.find(l=>l.id===to.value)?.revision}),'Đã lưu. Biểu mẫu và lời đồng ý đi cùng đúng người gửi.',item.id);
    more.querySelector('select').required=false;
  }

  /* A contact is visible only in the card that requested it. A late reply must not reopen it. */
  let contactTurn=0, currentPanel=null, conceal;
  const localTime=value=>new Date(value).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short',timeZone:'Asia/Ho_Chi_Minh'});
  function hideContact() {
    contactTurn++;
    clearTimeout(conceal);
    currentPanel?.querySelector('[data-contact-value]')?.replaceChildren();
    currentPanel=null;
  }
  for(const event of ['pointerdown','focusin'])document.addEventListener(event,e=>{
    if(currentPanel && !currentPanel.contains(e.target))hideContact();
  },true);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)hideContact();});
  window.addEventListener('pagehide',hideContact);
  function reveal(panel,value,name) {
    if(!value || !panel.open || document.hidden || !shown())return;
    currentPanel=panel;
    const slot=panel.querySelector('[data-contact-value]');
    add(slot,'strong',value);
    add(slot,'span',name);
    const close=add(slot,'button','Ẩn liên hệ','secondary');
    close.type='button';close.onclick=hideContact;
    conceal=setTimeout(hideContact,60000);
  }
  function contacts(box,lead) {
    if(!writes())return;
    const choices=[];
    lead.forms.forEach((item,index)=>{
      for(const channel of ['phone','email']){
        const guard=item.guard?.[channel];
        if(!guard || !item.contact[channel] && !item.contact.erased)continue;  // an erased person can still ask for no more calls
        choices.push({item,channel,guard,id:item.id+'|'+channel,
          label:'Phiếu '+(index+1)+' · '+brandName(item.brand_id)+' · '+(item.contact[channel] || kinds[channel]+' (đã xóa)')});
      }
    });
    if(!choices.length)return;
    const panel=add(box,'details');
    panel.dataset.contact=lead.id;
    add(panel,'summary','Liên hệ thử');
    add(panel,'p','Dữ liệu thử. Hệ thống không gọi hoặc gửi thư.');
    const pick=choices.length>1 ? choose(panel,'Phiếu và kênh',choices.map(c=>[c.id,c.label])) : null;
    if(!pick)add(panel,'p',choices[0].label);
    const content=add(panel,'div');
    panel.ontoggle=()=>{if(!panel.open && currentPanel===panel)hideContact();};
    if(pick)pick.onchange=()=>{hideContact();draw();};

    function draw() {
      const choice=choices.find(row=>row.id===(pick?.value || choices[0].id));
      if(!choice)return;
      content.replaceChildren();
      const {item,guard,channel}=choice, phone=channel==='phone';
      const options=lead.consents.filter(c=>c.form_id===item.id && purposes[c.purpose] && (!phone || c.purpose!=='newsletter'))
        .map(c=>[c.purpose,purposes[c.purpose]]);
      const active=guard.active, mine=active && active.id===guard.unfinished;
      if(guard.blocked)add(content,'p','Đã chặn liên hệ.','lead-alert');
      if(phone && guard.retry_at)add(content,'p','Mốc 24 giờ cho quảng cáo · '+localTime(guard.retry_at)+' (giờ Việt Nam)');
      if(active)add(content,'p','Đã giữ lượt · '+purposes[active.purpose]+' · đến '+localTime(active.expires_at)+' (giờ Việt Nam). Hết lượt, chọn Đọc lại.');
      else if(guard.unfinished)add(content,'p','Lượt giữ đã hết. Nếu bạn đã gọi, hãy ghi kết quả.');
      const slot=add(content,'div',null,'review-buttons');
      slot.dataset.contactValue='';slot.setAttribute('aria-live','polite');
      const note=add(content,'p');
      note.dataset.contactNotice='';note.setAttribute('role','status');note.tabIndex=-1;
      if(!records() && guard.blocked)return;
      if(records() && !options.length)add(content,'p','Phiếu này chưa có đồng ý phù hợp cho kênh đã chọn.');
      if(records() && guard.blocked)add(content,'p','Cần phiếu mới có đồng ý sau khi chặn và một người duyệt khác.');
      const entry=add(content,'form',null,'lead-decision');
      entry.autocomplete='off';entry.onsubmit=e=>e.preventDefault();
      const purpose=records() && options.length ? choose(entry,'Mục đích',options) : null;
      const reason=field(entry,'Lý do','input',{required:true,maxLength:200,autocomplete:'off',placeholder:'Không ghi thông tin liên hệ'});
      let request='', prior='', resultPicker;
      entry.oninput=()=>{request='';};
      function command(title,action,extra,done) {
        const button=add(entry,'button',title,'secondary');
        button.type='button';
        button.onclick=async()=>{
          if(resultPicker)resultPicker.required=action==='result';
          if(entry.inert || !entry.reportValidity() || list.hasAttribute('aria-busy'))return;
          hideContact();
          currentPanel=panel;
          const mine=turn, ticket=contactTurn;
          if(prior!==action || !request)request=crypto.randomUUID();
          prior=action;
          entry.inert=true;
          if(pick)pick.disabled=true;
          note.textContent='Đang kiểm tra…';
          try{
            const made=await api(url('/'+encodeURIComponent(lead.id)+'/contact'),'POST',{
              key:request,expected_revision:lead.revision,form_id:item.id,channel,action,reason:reason.value,...extra()
            });
            if(mine!==turn)return;
            request='';
            reason.value='';
            entry.dispatchEvent(new Event('amc-saved',{bubbles:true}));
            if(action==='view'){
              note.textContent=done;
              if(ticket===contactTurn){note.focus();reveal(panel,made.value,made.name);}
              return;
            }
            const same=ticket===contactTurn && panel.open;
            const refresh=contactTurn+1;
            const updating=load(done);
            if(same)currentPanel=panel;
            const loadedAgain=await updating;
            if(!loadedAgain && mine+1===turn){
              for(const stale of list.querySelectorAll('[data-contact]'))stale.remove();
              notice.textContent=done+' Chưa tải được trạng thái mới. Hãy đọc lại.';
              return;
            }
            if(!same || refresh!==contactTurn || mine+1!==turn || !shown() || document.hidden)return;
            const next=list.querySelector('[data-contact="'+CSS.escape(lead.id)+'"]');
            if(next?.restoreContact(choice.id,done,made.call_id) && action==='prepare')reveal(next,made.value,made.name);
          }catch(error){
            if(mine!==turn)return;
            if(error.status===409)request='';
            note.textContent=error.status===409 ? error.message : error.status===422
              ? 'Kiểm tra lý do và mục đích. Không ghi thông tin liên hệ.' : problem(error);
            if(panel.open && ticket===contactTurn)note.focus();
          }finally{
            entry.inert=false;
            if(pick)pick.disabled=false;
          }
        };
        return button;
      }
      const selected=()=>({purpose:purpose.value});
      if(!guard.blocked && purpose && !item.contact.erased){
        const view=command('Xem liên hệ','view',selected,'Đã ghi nhận lượt xem.');
        const update=()=>{view.hidden=phone && purpose.value==='offers' && !(mine && active.purpose==='offers');};
        purpose.onchange=()=>{hideContact();update();};
        update();
        if(phone && !active)command('Chuẩn bị gọi','prepare',selected,'Đã giữ lượt gọi thử.');
      }
      if(records() && guard.unfinished){
        const outcome=choose(entry,'Kết quả cuộc gọi',[['','Chọn kết quả'],['reached','Đã liên lạc'],['no_answer','Không nghe máy'],
          ['do_not_call','Xin đừng gọi'],['reschedule','Xin đổi giờ hẹn']]);
        resultPicker=outcome;
        command('Ghi kết quả','result',()=>({call_id:guard.unfinished,outcome:outcome.value}),'Đã ghi kết quả.');
      }
      if(!guard.blocked)command('Chặn liên hệ','block',()=>({}),'Đã chặn liên hệ.');
      else if(purpose && guard.block_id)command('Duyệt gỡ chặn','lift',()=>({...selected(),block_id:guard.block_id}),'Đã duyệt gỡ chặn.');
      if(!entry.querySelector('button'))entry.remove();
    }
    panel.restoreContact=(id,message,callId)=>{
      if(!choices.some(c=>c.id===id))return false;
      if(pick)pick.value=id;
      draw();
      panel.open=true;
      const note=panel.querySelector('[data-contact-notice]');
      note.textContent=message;
      note.focus();
      const saved=choices.find(c=>c.id===id).guard;
      return !saved.blocked && saved.active?.id===callId && saved.unfinished===callId;
    };
    draw();
  }

  /* Erasing what a person typed. One administrator asks with a reason, another one decides; nothing here erases by itself. */
  function erasing(box,lead) {
    if(!records())return;
    const open=lead.erasures.filter(q=>!q.decision), number=id=>lead.forms.findIndex(f=>f.id===id)+1;
    const late=lead.forms.some(f=>f.erasure.overdue), free=lead.forms.filter(f=>f.erasure.state==='kept'), old=lead.forms.filter(f=>f.erasure.state==='old');
    const numbers=ids=>ids.map(number).filter(Boolean).join(', ');
    const panel=add(box,'details');
    panel.dataset.erasure=lead.id;panel.open=open.length>0;
    add(panel,'summary','Xóa thông tin khách'+(open.length ? ' · đang chờ duyệt' : late ? ' · có phiếu quá ngày giữ' : ''));
    add(panel,'p','Xóa hẳn tên, số điện thoại, địa chỉ thư và nhu cầu. Vẫn giữ số đếm, nơi nhận, lời đồng ý và lệnh chặn liên hệ. Để lệnh chặn còn tác dụng, hệ thống giữ một mã đối chiếu không đọc ra số hay thư.');
    add(panel,'p','Các bản sao lưu vẫn còn thông tin này cho đến khi hết hạn lưu. Tên trang, lời đồng ý và các lý do đã ghi trước đây cũng không bị xóa.');
    async function send(form,button,route,body,done) {
      const mine=turn;
      button.disabled=true;
      try{
        await api(url('/'+encodeURIComponent(lead.id)+'/erasures'+route),'POST',{expected_revision:lead.revision,...body});
        if(mine===turn){form.reset();await load(done,lead.id);}
      }catch(error){
        if(mine!==turn)return;
        button.disabled=false;
        const words=error.status===409 && !error.message.includes('changed since') ? error.message : problem(error);
        if(error.message.includes('changed since')){await load(words,lead.id);return;}
        let note=form.querySelector('[role=alert]');
        if(!note){note=add(form,'p',null,'lead-alert');note.setAttribute('role','alert');}
        note.textContent=words;button.focus();
      }
    }
    for(const q of open){
      const own=q.asked_by===user, others=deciders.filter(id=>id!==q.asked_by);
      const part=add(panel,'form',null,'lead-decision');
      part.dataset.request=q.id;
      add(part,'p',(q.scope==='person' ? 'Đề nghị xóa thông tin của cả khách, phiếu ' : 'Đề nghị xóa thông tin của phiếu ')+numbers(q.form_ids)+' · '+amcStaff.author(q.asked_by)+' · '+when(q.asked_at)+'. Căn cứ: '+q.reason,'lead-wide');
      if(own)add(part,'p',others.length ? 'Cần một người khác duyệt: '+others.map(id=>amcStaff.author(id)).join(', ')+'.' : 'Chưa có quản trị viên thứ hai để duyệt. Hãy mời thêm một người vào nhóm.','lead-wide');
      const pick=choose(part,'Quyết định',own ? [['','Chọn'],['withdraw','Rút đề nghị']] : [['','Chọn'],['approve','Đồng ý xóa, không lấy lại được'],['reject','Không xóa']]);
      const button=add(part,'button','Ghi quyết định','secondary');button.type='submit';
      part.onsubmit=event=>{
        event.preventDefault();
        if(part.reportValidity())send(part,button,'/'+encodeURIComponent(q.id)+'/decisions',{decision:pick.value},
          {approve:'Đã xóa thông tin. Phiếu vẫn được đếm trong báo cáo.',reject:'Đã ghi: không xóa.',withdraw:'Đã rút đề nghị xóa.'}[pick.value]);
      };
    }
    if(old.length)add(panel,'p','Phiếu '+numbers(old.map(f=>f.id))+' ghi từ trước, nằm trong nhật ký không sửa được. Chưa xóa được theo cách này.');
    if(free.length){
      if(!deciders.some(id=>id!==user))add(panel,'p','Chưa có quản trị viên thứ hai để duyệt. Hãy mời thêm một người vào nhóm.','lead-alert');
      const ask=add(panel,'form',null,'lead-decision'), whole=!open.length && !old.length && free.length>1;
      ask.dataset.ask=lead.id;
      const scope=choose(ask,'Xóa thông tin ở',[['forms','Phiếu được chọn bên dưới'],...(whole ? [['person','Cả khách này, mọi phiếu trên thẻ']] : [])]);
      const group=add(ask,'fieldset',null,'lead-wide');add(group,'legend','Chọn phiếu');
      const boxes=free.map(f=>{const label=add(group,'label',null,'lead-check'), tick=add(label,'input');tick.type='checkbox';tick.value=f.id;
        add(label,'span','Phiếu '+number(f.id)+' · '+f.form+' · '+when(f.received_at)+(f.erasure.overdue ? ' · quá ngày giữ' : ''));return tick;});
      const reason=field(ask,'Căn cứ','input',{required:true,maxLength:200,autocomplete:'off',placeholder:'Ví dụ: khách gửi yêu cầu ngày 02/01'});
      const button=add(ask,'button','Đề nghị xóa','secondary');button.type='submit';
      const fits=()=>boxes[0].setCustomValidity(scope.value==='person' || boxes.some(b=>b.checked) ? '' : 'Chọn ít nhất một phiếu');
      scope.onchange=()=>{group.hidden=scope.value==='person';};
      let request='';
      ask.oninput=()=>{request='';fits();};
      ask.restoreDraft=draft=>{scope.value=[...scope.options].some(o=>o.value===draft.scope) ? draft.scope : 'forms';reason.value=draft.reason;
        for(const b of boxes)b.checked=draft.ticked.includes(b.value);scope.onchange();panel.open=true;};
      ask.draft=()=>({id:lead.id,scope:scope.value,reason:reason.value,ticked:boxes.filter(b=>b.checked).map(b=>b.value)});
      ask.onsubmit=event=>{
        event.preventDefault();fits();
        if(!ask.reportValidity())return;
        request=request || crypto.randomUUID();
        send(ask,button,'',{key:request,scope:scope.value,form_ids:scope.value==='person' ? free.map(f=>f.id) : boxes.filter(b=>b.checked).map(b=>b.value),reason:reason.value},
          'Đã gửi đề nghị xóa. Chưa xóa gì cho đến khi một quản trị viên khác duyệt.');
      };
    }
    const past=lead.erasures.filter(q=>q.decision), ends={approved:'Đã xóa',rejected:'Không xóa',withdrawn:'Đã rút đề nghị'};
    for(const q of past)add(panel,'p',ends[q.decision]+' · phiếu '+numbers(q.form_ids)+' · '+when(q.decided_at)+' · '+amcStaff.author(q.decided_by)+'. Căn cứ: '+q.reason);
  }
  /* The machine only reminds: how many requests wait and how many contacts are past their day, with a way to see just those cards. */
  function reminder(found) {
    if(!records() || !found.waiting && !found.overdue && !onlyErasure)return;
    const line=add(list,'div',null,'lead-head');
    line.dataset.reminder='';
    add(line,'p',[found.waiting ? found.waiting+' đề nghị xóa chờ duyệt' : '',found.overdue ? found.overdue+' phiếu đã quá ngày giữ thông tin' : ''].filter(Boolean).join(' · ')
      +(found.waiting || found.overdue ? '. Hệ thống chỉ nhắc, không tự xóa.' : 'Không còn thẻ nào cần xem về việc xóa thông tin.'),found.waiting || found.overdue ? 'lead-alert' : '');
    const button=add(line,'button',onlyErasure ? 'Hiện tất cả khách' : 'Chỉ xem các thẻ này','secondary');
    button.type='button';
    button.onclick=async()=>{onlyErasure=!onlyErasure;wanted=1;await load(onlyErasure ? 'Đang chỉ hiện các thẻ cần xem về việc xóa thông tin.' : 'Đang hiện tất cả khách.');list.querySelector('[data-reminder] button')?.focus();};
  }

  function card(lead) {
    const box=add(list,'article',null,'item lead-card');box.dataset.id=lead.id;
    const head=add(box,'h3',personName(lead)), [text,tone]=steps[lead.state];
    head.id='lead-'+lead.id;head.tabIndex=-1;box.setAttribute('aria-labelledby',head.id);
    const chip=add(box,'span',text,'state-chip');if(tone)chip.dataset.tone=tone;
    if(lead.candidates.length)add(box,'p','Có thông tin liên hệ trùng. Kiểm tra từng biểu mẫu trước khi chọn người gửi.'
      +(lead.candidates.every(id=>leads.some(l=>l.id===id)) ? '' : ' Có người chưa hiện trong danh sách: bấm «Hiện khách cũ hơn» ở cuối.'),'lead-alert');
    const forms=add(box,'details');forms.open=lead.candidates.length>0;add(forms,'summary','Biểu mẫu đã gửi: '+lead.forms.length);
    const all=add(forms,'ul');for(const item of lead.forms)sent(all,lead,item);
    for(const move of lead.placements)add(forms,'p','Đã xếp lại lúc '+when(move.at)+': '+move.reason);
    const agreed=add(box,'details');add(agreed,'summary','Lời đồng ý: '+lead.consents.length);
    agreed.dataset.consents=lead.id;
    if(!lead.consents.length)add(agreed,'p','Không có sự đồng ý còn hiệu lực trên thẻ này.');
    const lines=add(agreed,'ul');
    const numbers=new Map(lead.forms.map((f,i)=>[f.id,i+1]));
    const source=c=>purposes[c.purpose]+' · '+c.form+' ('+c.page+') · Phiếu '+numbers.get(c.form_id)+' · '+brandName(c.brand_id)+' · '+when(c.received_at);
    if(records() && lead.consents.length)add(agreed,'p','Đối chiếu số phiếu trước khi ghi nhận. Chỉ cập nhật biểu mẫu này, chưa đồng bộ sang yêu cầu báo giá hay chuỗi liên hệ.');
    for(const c of lead.consents){
      const line=add(lines,'li',source(c)+' · «'+c.wording+'»'+(c.valid_until?' · Hết hạn '+localTime(c.valid_until)+' (giờ Việt Nam)':''));
      if(records())decision(line,lead,'withdrawals','Ghi nhận đã rút',
        box=>choose(box,'Khách đã rút đồng ý cho mục đích này?', [['','Chọn để xác nhận'],['withdraw','Đúng, chỉ trên biểu mẫu này']]),
        ()=>({form_id:c.form_id,purpose:c.purpose}),'Đã ghi nhận khách rút đồng ý · '+purposes[c.purpose]+'.',c.form_id+'|'+c.purpose);
    }
    if(lead.withdrawals.length){
      add(box,'p','Đã rút đồng ý trên '+lead.withdrawals.length+' mục. Xem chi tiết trong phần Lời đồng ý.','lead-alert');
      for(const c of lead.withdrawals)add(lines,'li','Đã rút · '+source(c)+' · Ghi nhận lúc '+when(c.at));
    }
    contacts(box,lead);
    erasing(box,lead);
    add(box,'h4','Hợp đồng phạm vi công việc');
    const s=lead.scope;
    if(s){
      add(box,'p',s.title+' · bản '+s.revision+' · '+money(s.price_amount,s.currency));
      add(box,'p',s.signed ? 'Khách đã ký bản này lúc '+when(s.signed_at)+'.' : s.signed_before
        ? 'Giá hoặc phạm vi đã đổi sau khi ký. Khách cần ký lại bản '+s.revision+'.' : 'Đang chờ khách ký bản '+s.revision+'.',s.signed ? '' : 'lead-alert');
    }
    const used=leads.map(l=>l.scope?.sow_id), free=sows.filter(x=>x.client_id===picker.value && !used.includes(x.id));
    if(!s && !free.length)add(box,'p','Chưa có hợp đồng nào để gắn. Lập hợp đồng cho khách hàng này ở phần trên, rồi bấm «Đọc lại».');
    else if(!lead.onboarding && writes())decision(box,lead,'scope',s ? 'Đổi hợp đồng' : 'Gắn hợp đồng',f=>{
      const pick=choose(f,s ? 'Gắn nhầm hợp đồng?' : 'Hợp đồng của khách này',[...free.map(x=>[x.id,x.title+' · bản '+x.current_revision]),...(s ? [['','Gỡ hợp đồng khỏi khách này']] : [])]);
      pick.required=false;return pick;
    },pick=>({sow_id:pick.value || null}),'Đã lưu hợp đồng của khách này.');
    add(box,'h4','Khởi động (onboarding)');
    const o=lead.onboarding;
    add(box,'p',o ? 'Mở lúc '+when(o.opened_at)+' cho '+brandName(o.brand_id)+', theo bản '+o.sow_revision+' của hợp đồng.'+
      (o.state==='in_force' ? '' : ' Tạm dừng: hợp đồng đã có bản mới.') : 'Chỉ mở được khi khách đã ký bản hiện tại của hợp đồng.');
    const again=lead.state==='onboarding', choices=ofClient().filter(b=>!again || b.id!==o.brand_id);
    if(writes() && choices.length && (again || ['signed','confirm_onboarding'].includes(lead.state)))
      decision(box,lead,'onboarding',again ? 'Đổi thương hiệu' : o ? 'Xác nhận theo bản '+s.revision : 'Mở bước khởi động',
        f=>{const pick=choose(f,again ? 'Chọn nhầm thương hiệu?' : 'Khởi động cho',choices.map(b=>[b.id,b.name]));if(o && !again)pick.value=o.brand_id;return pick;},
        pick=>({brand_id:pick.value,sow_revision:s.revision,sow_digest:s.digest}),again ? 'Đã đổi thương hiệu.' : 'Đã mở bước khởi động.');
  }

  const typed=()=>[...list.querySelectorAll('[data-keep]')].map(box=>[box.dataset.keep,box.querySelector('select')?.selectedIndex===-1 ? null : box.querySelector('select')?.value,box.querySelector('input')?.value,
    leads.find(l=>l.id===box.querySelector('select')?.value)?.revision]).filter(row=>row[2]);
  function restore(rows) {
    for(const [keep,choice,words,revision] of rows){
      const box=[...list.querySelectorAll('[data-keep]')].find(b=>b.dataset.keep===keep), pick=box?.querySelector('select');
      if(!box)continue;
      if(![...pick.options].some(o=>o.value===choice) || (choice && !leads.some(l=>l.id===choice && l.revision===revision))){
        pick.selectedIndex=-1;
        pick.setCustomValidity('Thẻ đích đã thay đổi. Hãy chọn lại người gửi.');
        pick.onchange=()=>pick.setCustomValidity('');
        add(box,'p','Thẻ đích đã thay đổi. Hãy chọn lại người gửi.','lead-alert');
      }else pick.value=choice;
      box.querySelector('input').value=words;
      for(let up=box.closest('details');up;up=up.parentElement.closest('details'))up.open=true;
    }
  }
  async function load(message,focus,said) {
    hideContact();
    const mine=++turn, open=new Set([...list.querySelectorAll('article')].filter(a=>a.querySelector('details:first-of-type[open]')).map(a=>a.dataset.id));
    const consents=new Set([...list.querySelectorAll('details[data-consents][open]')].map(d=>d.dataset.consents));
    loaded=[tenant,user,role,picker.value].join('|');
    if(!picker.value)return;
    if(!message)notice.textContent='Đang tải danh sách khách…';
    list.setAttribute('aria-busy','true');
    try{
      const contracts=await api('/api/tenants/'+encodeURIComponent(tenant)+'/commercial/sows'), seen=new Map();
      let part, read=0;
      do{
        if(mine!==turn)return;
        part=await api(url('?limit=100&offset='+read+(onlyErasure ? '&only=erasure' : '')));read+=part.leads.length;
        for(const lead of part.leads)seen.set(lead.id,lead);  // a form that came in between moves the pages, so one lead may be read twice
      }while(part.leads.length && wanted>read && part.total>read);
      await Promise.all([where.load(said),amcStaff.ready()]);
      if(mine!==turn)return;
      const places=form.querySelector('[data-places]'), picked=places?.value;
      if(places){places.replaceChildren(...intakeChoices(where.places()).map(([id,name])=>new Option(name,id)));if([...places.options].some(o=>o.value===picked))places.value=picked;}
      const drafts=typed(), asks=[...list.querySelectorAll('[data-ask]')].map(f=>f.draft()).filter(d=>d.reason);
      leads=[...seen.values()];sows=contracts;deciders=part.erasure.administrators;list.replaceChildren();
      reminder(part.erasure);
      if(!leads.length && !onlyErasure)add(list,'p','Chưa có ai gửi biểu mẫu cho khách hàng này.','empty');
      for(const lead of leads)card(lead);
      for(const id of open){const first=list.querySelector('[data-id="'+CSS.escape(id)+'"] details');if(first)first.open=true;}
      for(const el of list.querySelectorAll('details[data-consents]'))el.open=consents.has(el.dataset.consents);
      restore(drafts);
      for(const draft of asks)list.querySelector('[data-ask="'+CSS.escape(draft.id)+'"]')?.restoreDraft(draft);
      if(part.total>read){
        add(list,'p','Đang hiện '+leads.length+' khách mới nhất trong '+part.total+'.');
        const more=add(list,'button','Hiện khách cũ hơn','secondary');more.type='button';
        more.onclick=()=>{const last=leads.at(-1).id;wanted=read+1;more.disabled=true;load('Đã hiện thêm khách cũ hơn.',last);};
      }
      notice.textContent=message || '';
      if(focus)by('lead-'+focus)?.focus();
      if(mine===turn)list.removeAttribute('aria-busy');
      return true;
    }catch(error){if(mine===turn){loaded='';notice.textContent=problem(error);}}
    if(mine===turn)list.removeAttribute('aria-busy');
  }
  function clear() {hideContact();where.clear();turn++;wanted=1;onlyErasure=false;loaded='';leads=[];sows=[];list.replaceChildren();list.removeAttribute('aria-busy');notice.textContent='';}
  const shown=()=>!root.hidden && !root.classList.contains('screen-off');
  function show() {if(!shown())hideContact();where.scope(tenant,role,root.hidden ? '' : picker.value,ofClient());if(shown() && loaded!==[tenant,user,role,picker.value].join('|'))load();}

  function scope(t,r,c,b,u) {
    const same=t===tenant && r===role && u===user;
    if(!same){clear();built='';form.replaceChildren();}
    tenant=t;role=r;user=u;brands=b || [];clients=(c || []).filter(x=>brands.some(y=>y.client_id===x.id));
    root.hidden=!t || r==='client_viewer';
    if(root.hidden){where.scope('','','',[]);return;}
    const before=picker.value;
    picker.replaceChildren(...clients.map(x=>new Option(x.name,x.id)));
    if(clients.some(x=>x.id===before))picker.value=before;
    if(picker.value!==before)clear();  // also when access was lost: the page gets no customer then, and no contact may stay behind
    fresh.hidden=!records() || !clients.length;
    by('lead-empty').hidden=clients.length>0;
    buildForm();
    if(same)loaded='';
    show();
  }
  picker.addEventListener('change',()=>{clear();buildForm();show();});
  by('lead-reload').addEventListener('click',()=>load());
  new MutationObserver(show).observe(root,{attributes:true,attributeFilter:['class']});
  return {scope};
}
