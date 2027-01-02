/* Support desk (module SAA-09): a reported incident, its owner, its limits and the recovery conditions confirmed before it is
   resolved. The list holds what the signed-in member may see; each action is offered only to the role the API accepts it from.
   Every text is written with textContent, so nothing a user typed is read as markup. */
function createSupportDesk(api) {
  const by = id => document.getElementById(id);
  const section = by('support-desk'), form = by('support-form'), list = by('support-list'), notice = by('support-notice');
  const limits = {within:'Trong hạn',acknowledgement_overdue:'Quá hạn tiếp nhận',recovery_overdue:'Quá hạn khôi phục',
    resolved_within:'Đóng trong hạn',resolved_late:'Đóng trễ hạn'};
  const labels = {p1:'P1 · khẩn',p2:'P2 · quan trọng',p3:'P3 · nhẹ',open:'Mở',acknowledged:'Đã tiếp nhận',resolved:'Đã khôi phục'};
  const kinds = {outage:'Dịch vụ gián đoạn',security:'Bảo mật',data_loss:'Mất dữ liệu',access:'Không truy cập được',
    quality:'Chất lượng',billing:'Thanh toán',other:'Khác'};
  const events = {reported:'Báo sự cố',owner_assigned:'Giao owner',acknowledged:'Tiếp nhận',condition_added:'Thêm điều kiện khôi phục',
    condition_confirmed:'Xác nhận điều kiện',resolved:'Đóng sự cố'};
  let tenant='', role='', user='', clients=[], rows=[], epoch=0, focus=null, builtFor='';
  const node=(parent,tag,text,className)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(className)n.className=className;parent.append(n);return n;};
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/support/incidents';
  const when=value=>new Date(value).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'});
  const who=value=>amcStaff.author(value);

  function input(parent,label,kind) {
    const wrapper=node(parent,'label',label), el=node(wrapper,kind==='textarea'?'textarea':'input');
    if(kind!=='textarea')el.type=kind;
    el.required=true;
    return el;
  }
  function choose(parent,label,options,required=true) {
    const wrapper=node(parent,'label',label), el=node(wrapper,'select');
    for(const [value,name] of options)el.add(new Option(name,value));
    el.required=required;
    return el;
  }

  function buildForm() {
    /* One request key per filled form: sending the same report again does not create a second incident. */
    const key=[tenant,user,role,clients.length].join(':');
    if(builtFor===key)return;
    builtFor=key;
    let request='';
    form.replaceChildren();
    form.oninput=()=>{if(!request)request=crypto.randomUUID();};
    const title=input(form,'Tiêu đề','text');title.maxLength=160;
    const detail=input(form,'Mô tả','textarea');detail.maxLength=4000;
    const kind=choose(form,'Loại',Object.entries(kinds));
    const severity=choose(form,'Mức độ',[['p1',labels.p1],['p2',labels.p2],['p3',labels.p3]]);
    let client=null;
    if(role!=='client_viewer' && clients.length)client=choose(form,'Khách hàng',[['','Toàn tenant'],...clients.map(c=>[c.id,c.name])],false);
    const button=node(form,'button','Gửi báo sự cố');button.type='submit';
    form.onsubmit=async event=>{
      event.preventDefault();
      if(!form.reportValidity())return;
      const generation=epoch;
      const body={request_key:request || crypto.randomUUID(),title:title.value.trim(),detail:detail.value.trim(),kind:kind.value,severity:severity.value,
        ...(client && client.value?{client_id:client.value}:{})};
      button.disabled=true;
      try {
        const made=await api(root(),'POST',body);
        if(generation!==epoch)return;
        request='';form.reset();notice.textContent='Đã báo sự cố: '+made.title;
        focus={id:made.id};
        await load();
      } catch(e){if(generation===epoch){notice.textContent=e.message;button.disabled=false;}}
    };
  }

  async function load() {
    const generation=epoch;
    const [found]=await Promise.all([api(root()),amcStaff.ready()]);
    if(generation!==epoch)return;
    rows=found;
    render();
  }

  /* After an action the list is drawn again; the focus returns to the same action, or to the incident when the action is gone. */
  function render() {
    list.replaceChildren();
    if(!rows.length)node(list,'p','Chưa có sự cố nào.','empty');
    for(const incident of rows)card(incident);
    if(!focus)return;
    const target=list.querySelector('[data-id="'+focus.id+'"]');
    const held=target && focus.label ? [...target.querySelectorAll('button')].find(b=>b.textContent===focus.label) : null;
    const again=held || (target && target.querySelector('h3'));
    if(again){
      if(!held)again.tabIndex=-1;
      again.focus();
    }
    focus=null;
  }

  function act(parent,incident,labelText,buttonTitle,action,payload) {
    const local=node(parent,'form');
    let text=null;
    if(action==='owner')text=amcStaff.pick(local,labelText);
    else if(labelText){text=input(local,labelText,'text');text.maxLength=400;}
    const button=node(local,'button',buttonTitle);button.type='submit';
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      const generation=epoch;
      button.disabled=true;
      try {
        const sent=api(root()+'/'+encodeURIComponent(incident.id)+'/'+action,'POST',text?payload(text.value):{});
        await (action==='owner' ? amcStaff.assign(sent) : sent);
        if(generation!==epoch)return;
        focus={id:incident.id,label:buttonTitle};
        notice.textContent='';
        await load();
      } catch(e){
        if(generation!==epoch)return;
        notice.textContent=e.message;button.disabled=false;
        if(action==='owner' && e.status===404){focus={id:incident.id,label:buttonTitle};load().catch(()=>{});}
      }
    };
  }

  function card(x) {
    const article=node(list,'article',null,'panel support-card');article.dataset.id=x.id;
    node(article,'h3',x.title);
    node(article,'p',labels[x.severity]+' · '+kinds[x.kind]+' · '+labels[x.status]+' · SLA: '+limits[x.sla.state]);
    node(article,'p','Báo lúc '+when(x.created_at)+' · Hạn tiếp nhận '+when(x.sla.acknowledge_due_at)+' · Hạn khôi phục '+when(x.sla.recover_due_at));
    node(article,'p',x.detail);
    node(article,'p','Người báo: '+who(x.reporter_id)+' · Owner: '+amcStaff.name(x.owner_id));
    if(x.conditions.length){
      const items=node(article,'ul');items.setAttribute('role','list');
      for(const c of x.conditions)node(items,'li',c.seq+'. '+c.requirement+' — '+(c.confirmed_by?'đã xác nhận bởi '+who(c.confirmed_by)+': '+c.note:'chưa xác nhận'));
    }
    const history=node(article,'details');
    node(history,'summary','Lịch sử ('+x.events.length+')');
    const entries=node(history,'ol');
    for(const e of x.events)node(entries,'li',when(e.created_at)+' · '+events[e.kind]+' · '+who(e.actor_id)+(e.note?': '+e.note:''));
    const open=x.status!=='resolved', chief=role==='admin' || role==='owner', mine=x.owner_id===user, reported=x.reporter_id===user;
    const actions=node(article,'div',null,'support-actions');
    if(open && chief)act(actions,x,'Giao cho đồng nghiệp','Giao owner','owner',v=>({owner_id:v}));
    if(open && mine && x.status==='open')act(actions,x,null,'Tiếp nhận','acknowledge',()=>({}));
    if(open && (chief || mine))act(actions,x,'Điều kiện khôi phục','Thêm điều kiện','conditions',v=>({requirement:v.trim()}));
    if(open && (chief || reported))for(const c of x.conditions.filter(c=>!c.confirmed_by))
      act(actions,x,'Ghi chú xác nhận','Xác nhận điều kiện '+c.seq,'conditions/'+encodeURIComponent(c.id)+'/confirmation',v=>({note:v.trim()}));
    if(open && mine && x.status==='acknowledged')act(actions,x,null,'Đóng sự cố','resolution',()=>({}));
  }

  function scope(t,r,c,u) {
    if(t!==tenant || r!==role || u!==user){epoch++;rows=[];focus=null;notice.textContent='';list.replaceChildren();}
    tenant=t;role=r;user=u;clients=c || [];
    section.hidden=!t;
    if(!t)return;
    buildForm();
    load().catch(e=>{notice.textContent=e.message;});
  }
  return {scope};
}
