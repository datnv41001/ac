/* Colleagues of the workspace (C14): one list for every screen that names or chooses a person. A person is shown by the name they
   gave themselves and their role; without a name by the role and the last four characters of their identifier, which also tell two
   people of the same name apart. The list is read for staff only and holds no address. It grants nothing: the server checks again
   who can take work when an assignment is saved. Every text is written with textContent or as an Option. */
const amcStaff = (() => {
  const roles = {owner:'Chủ workspace',admin:'Quản trị viên',editor:'Biên tập viên',viewer:'Người xem'};
  const workers = ['editor','admin','owner'], FRESH = 60000;
  let api=null, tenant='', role='', user='', people=new Map(), twins=new Map(), known=false, failed=false, readAt=0, reading=null, epoch=0;
  const tail=id=>String(id || '').slice(-4);
  const fold=name=>name.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replaceAll('đ','d');

  function scope(t,r,u) {
    if(t===tenant && r===role && u===user)return;
    tenant=t || '';role=r || '';user=u || '';
    epoch++;people=new Map();twins=new Map();known=failed=false;readAt=0;reading=null;
  }
  const staff=()=>Boolean(tenant) && Object.hasOwn(roles,role);

  /* Resolves when the list is as fresh as it can be; it never rejects, because a screen without names is still a screen. */
  function ready(again=false) {
    if(!staff() || !api)return Promise.resolve();
    if(reading)return reading;
    if(!again && known && Date.now()-readAt<FRESH)return Promise.resolve();
    const generation=epoch;
    const mine=api('/api/tenants/'+encodeURIComponent(tenant)+'/staff').then(page=>{
      if(generation!==epoch)return;
      people=new Map(page.members.map(m=>[m.id,m]));
      twins=new Map();
      for(const m of page.members)if(m.name)twins.set(fold(m.name),(twins.get(fold(m.name)) || 0)+1);
      known=true;failed=false;readAt=Date.now();
    },()=>{if(generation===epoch)failed=true;}).finally(()=>{if(reading===mine)reading=null;});
    return reading=mine;
  }
  function label(m) {
    if(!m.name)return roles[m.role]+' · mã '+tail(m.id);
    return m.name+' · '+roles[m.role]+(twins.get(fold(m.name))>1 ? ' · mã '+tail(m.id) : '');
  }
  /* The words for a person named by a record: «Tôi», a colleague, or someone who is not in the list. A person in charge of work
     who is not in it has left; the author of a record may also be the contact of a customer. Before the list is read, the identifier. */
  function name(id,none='Chưa có',outside='Không còn trong nhóm') {
    if(!id)return none;
    if(id===user)return 'Tôi';
    if(people.has(id))return label(people.get(id));
    return known ? outside+' · mã '+tail(id) : 'mã '+String(id).slice(0,8);
  }
  const author=id=>name(id,'Chưa có','Ngoài nhóm nhân viên');
  const named=id=>people.get(id)?.name ? label(people.get(id)) : '';

  /* A labelled select of colleagues. `who` are the roles that may be chosen, `first` the words of the empty choice. */
  function pick(parent,text,{who=workers,first='Chọn đồng nghiệp',without=''}={}) {
    const wrapper=document.createElement('label'), el=document.createElement('select');
    wrapper.textContent=text;wrapper.append(el);parent.append(wrapper);
    el.required=true;el.dataset.staff='';
    const fill=()=>{
      const kept=el.value, rows=[...people.values()].filter(m=>who.includes(m.role) && m.id!==without);
      const mine=rows.find(m=>m.id===user), others=rows.filter(m=>m.id!==user);
      const empty=!known ? (failed ? 'Chưa đọc được danh sách đồng nghiệp' : 'Đang đọc danh sách…') : others.length ? first : 'Nhóm chưa có ai khác';
      el.replaceChildren(new Option(empty,''),...(mine ? [new Option('Tôi',user)] : []),...others.map(m=>new Option(label(m),m.id)));
      el.value=rows.some(m=>m.id===kept) ? kept : '';
    };
    fill();
    if(!known || Date.now()-readAt>=FRESH)ready().then(()=>{if(el.isConnected)fill();});
    /* After a failed read, the next look at the list tries again. */
    el.addEventListener('focus',()=>{if(failed)ready(true).then(()=>{if(el.isConnected)fill();});});
    return el;
  }
  /* An assignment: when the server finds no such colleague any more, the list is read again and the person reads why. */
  async function assign(call) {
    try {return await call;}
    catch(error) {
      if(error.status!==404)throw error;
      await ready(true);
      throw Object.assign(new Error('Chưa giao được: người này không còn nhận việc được, hoặc việc đã đổi. Danh sách đã đọc lại, hãy chọn lại.'),{status:404});
    }
  }
  return {connect(call){api=call;},scope,ready,name,author,named,pick,assign,roles};
})();

/* The name a staff member gives themselves, on the account screen. */
function createStaffName(api) {
  const by=id=>document.getElementById(id);
  const section=by('staff-name'), form=by('staff-name-form'), notice=by('staff-name-notice'), input=by('staff-name-input'), seen=by('staff-name-seen');
  let tenant='', role='', user='', saved='', epoch=0;
  const path=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/staff';

  async function read() {
    const generation=epoch;
    try {
      const page=await api(path());
      if(generation!==epoch)return;
      const name=page.members.find(m=>m.id===page.you)?.name || '';
      if(input.value===saved)input.value=name;
      saved=name;show();
    } catch(e){if(generation===epoch)notice.textContent=e.message;}
  }
  function show() {
    seen.textContent='Đồng nghiệp đang thấy bạn là: '+(saved ? saved+' · '+amcStaff.roles[role] : amcStaff.roles[role]+' · mã '+user.slice(-4));
  }
  form.onsubmit=async event=>{
    event.preventDefault();
    const generation=epoch, button=form.querySelector('button'), name=input.value.trim();
    button.disabled=true;
    try {
      const done=await api(path()+'/me','PUT',{name:name || null});
      if(generation!==epoch)return;
      input.value=saved=done.name || '';show();
      notice.textContent=saved ? 'Đã lưu tên.' : 'Đã bỏ tên. Đồng nghiệp thấy vai trò của bạn.';
      form.dispatchEvent(new CustomEvent('amc-saved',{bubbles:true}));
      amcStaff.ready(true);
    } catch(e){if(generation===epoch)notice.textContent=e.status===422 ? 'Tên dài từ 1 đến 60 ký tự, trên một dòng và không phải địa chỉ email.' : e.message;}
    finally {if(generation===epoch){button.disabled=false;button.focus();}}
  };
  return {scope(t,r,u) {
    const staff=Boolean(t) && Object.hasOwn(amcStaff.roles,r);
    if(t!==tenant || r!==role || u!==user){epoch++;saved='';input.value='';notice.textContent='';seen.textContent='';form.querySelector('button').disabled=false;}
    tenant=t || '';role=r || '';user=u || '';
    section.hidden=!staff;
    if(staff)read();
  }};
}
