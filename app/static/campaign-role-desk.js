/* Grant and case state are scoped to one authenticated actor, workspace and campaign. */
function createCampaignRoleDesk(api,mayLeave) {
  const by = id => document.getElementById(id);
  const panel = by('campaign-role-desk'), campaign = by('desk-campaign'), controls = by('desk-controls');
  const cases = by('desk-cases'), notice = by('desk-notice');
  const roles = {marketing_operator:'Điều phối Marketing',sales_recipient:'Nhân viên Sales',service_assignee:'Người thực hiện dịch vụ',
    reviewer:'Người phản biện',business_owner:'Người phụ trách kinh doanh'};
  const labels = {request:'Yêu cầu',requested:'Mới tiếp nhận',qualified:'Đủ điều kiện',received:'Chờ bổ sung',assigned:'Đã phân công',
    confirmed:'Đã xác nhận',completed:'Hoàn thành',cancelled:'Đã hủy',no_show:'Khách vắng mặt',accepted:'Sales đã nhận',quoted:'Đã báo giá',
    ordered:'Đã đặt hàng',rejected:'Đã từ chối',assign:'Phân công',reassign:'Chuyển người phụ trách',confirm:'Xác nhận lịch',
    reschedule:'Đổi lịch',cancel:'Hủy',complete:'Xác nhận hoàn thành',accept:'Tiếp nhận',reject:'Từ chối',quote:'Đã gửi báo giá',
    order:'Đã nhận đơn',review_feedback:'Gửi nhận xét',refer:'Giao tư vấn',consulting:'Đang tư vấn',awaiting_assignment:'Đủ điều kiện, chờ giao Sales',consultation:'Ghi nhận tư vấn'};
  let tenant='', actor='', membership='', cid='', active='', epoch=0;
  const node=(parent,tag,text)=>{const n=document.createElement(tag); if(text!=null)n.textContent=text; parent.append(n);return n;};
  function field(form,label,type,options) {
    const wrapper=node(form,'label',label), el=node(wrapper,options?'select':'input');
    if(options)for(const [value,name] of options)el.add(new Option(name,value));
    else {el.type=type;el.required=true;}
    return el;
  }
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/campaigns/'+encodeURIComponent(cid)+'/business-desk';
  function clear() {epoch++;controls.replaceChildren();cases.replaceChildren();notice.textContent='';}
  function scope(t,r,rows,user,manualRefresh) {
    const same=t===tenant && r===membership && user===actor && rows.some(x=>x.id===cid);
    if(!same){clear();cid='';active='';}
    tenant=t;actor=user;membership=r;
    panel.hidden=!t || r==='client_viewer' || !rows.length;
    campaign.replaceChildren(new Option('Chọn chiến dịch',''),...rows.map(c=>new Option(c.name,c.id)));campaign.value=cid;
    // A workspace refresh can keep the membership but lose a campaign grant.
    if(same && cid && manualRefresh)load();
  }
  async function post(form,path,payload) {
    const generation=epoch;
    const button=form.querySelector('button');button.disabled=true;
    try {await api(path,'POST',payload);if(generation===epoch)await load();}
    catch(e){
      if(generation!==epoch)return;
      if([401,403,404].includes(e.status)){
        await load();
        if(generation+1===epoch && cases.children.length)notice.textContent=e.message;
        return;
      }
      notice.textContent=e.message;button.disabled=false;
    }
  }
  async function allowRedraw(except) {
    const before=epoch;
    const ok=await mayLeave({within:panel,except});
    if(before!==epoch)return false;
    if(!ok){
      const filter=controls.querySelector('[data-desk-filter]');
      if(filter && filter.value!=='all'){
        // The draft guard cannot focus a field while its card is hidden.
        const draft=[...cases.querySelectorAll('article[hidden] form input,article[hidden] form select')]
          .find(el=>!except?.contains(el) && (el.options ? el.selectedIndex>0 : el.value!==el.defaultValue));
        filter.value='all';
        filter.dispatchEvent(new Event('change'));
        if(!cases.contains(document.activeElement))draft?.focus();
      }
    }
    return ok;
  }
  function submit(form,title,onSubmit) {
    const btn=node(form,'button',title);btn.type='submit';
    form.addEventListener('submit',async e=>{
      e.preventDefault();
      if(!btn.disabled && form.reportValidity() && await allowRedraw(form) && form.isConnected)onSubmit();
    });
  }
  function manager(grants) {
    const group=node(controls,'details');node(group,'summary','Phân quyền theo chiến dịch');
    const form=node(group,'form'),subject=field(form,'Mã thành viên nội bộ','text');
    const role=field(form,'Vai trò được giao',null,Object.entries(roles));
    const mode=field(form,'Thay đổi quyền',null,[['grant','Cấp quyền'],['withdraw','Thu hồi']]);
    const key=crypto.randomUUID();
    submit(form,'Lưu phân quyền',()=>{
      const current=grants.find(g=>g.subject===subject.value.trim() && g.role===role.value);
      post(form,root()+'/grants',{key,subject:subject.value.trim(),role:role.value,enabled:mode.value==='grant',expected_revision:current?.revision||0});
    });
    for(const g of grants.filter(x=>x.effective))node(group,'p',roles[g.role]+' · '+campaignPerson(g.member,g.subject,actor));
  }
  function actions(entity,value) {
    const state=value.state;
    let result=[];
    const routes=['marketing_operator','business_owner'].includes(active);
    if(entity==='appointments'){
      if(routes)result=({requested:['confirm','cancel'],confirmed:['assign','reschedule','cancel'],assigned:['reassign','reschedule','cancel']})[state]||[];
      if(active==='service_assignee' && state==='assigned')result=['complete','no_show','cancel'];
    }else{
      if(routes)result=({received:value.contact_purpose==='quote_request'?['refer']:[],consulting:['reassign','cancel'],qualified:['assign'],awaiting_assignment:['assign','cancel'],assigned:['reassign','cancel'],accepted:['cancel'],quoted:['cancel'],ordered:['cancel'],confirmed:['cancel']})[state]||[];
      if(active==='sales_recipient')result=({consulting:['consultation','reject'],assigned:['accept','reject'],accepted:['quote','reject'],quoted:['order','reject']})[state]||[];
    }
    if(['reviewer','business_owner'].includes(active))result=[...result,'review_feedback'];
    return result;
  }
  const localTime=iso=>new Date(iso).toLocaleString('vi-VN',{
    timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'
  })+' (giờ Việt Nam)';
  function waitLabel(seconds) {
    if(seconds==null)return 'Chưa rõ thời gian';
    if(seconds<60)return 'Dưới 1 phút';
    const days=Math.floor(seconds/86400), hours=Math.floor(seconds/3600)%24, minutes=Math.floor(seconds/60)%60;
    return [days && days+' ngày',hours && hours+' giờ',minutes && minutes+' phút'].filter(Boolean).join(' ');
  }
  function renderCase(x,wait) {
    const value=x.value, card=node(cases,'article');card.className='panel';
    node(card,'h4',(x.entity==='leads'?'Yêu cầu báo giá':'Lịch dịch vụ')+' · '+value.id);
    if(value.intake){
      node(card,'strong','Phiếu khách đã gửi');
      for(const f of value.intake.fields){
        const answer=value.intake.answers[f.id];
        if(answer!==undefined)node(card,'p',f.label+' · '+(f.options?.find(o=>o.value===answer)?.label||answer)+(f.unit?' '+(f.unit_label||f.unit):''));
      }
      if(x.entity==='leads'){
        if(value.required_date){
          const [year,month,day]=value.required_date.split('-');
          node(card,'p','Ngày cần hàng · '+[day,month,year].join('/'));
        }
        const consent=value.intake.consent;
        const purpose=consent?.purpose==='quote_request'?'Yêu cầu báo giá':consent?.purpose;
        const status=consent?.granted===true?'Đã đồng ý':consent?.granted===false?'Không đồng ý':'Chưa ghi nhận';
        node(card,'p','Đồng ý khi gửi phiếu · '+(purpose||'Chưa ghi mục đích')+' · '+status);
      }
      if(value.missing?.includes('commercial_moq'))node(card,'p','Cần đối chiếu số lượng đặt tối thiểu trước khi báo giá.');
    }
    if(value.feedback?.length)for(const entry of value.feedback.filter(x=>x.step==='consultation')){
      node(card,'p','Tư vấn · '+entry.text);
    }
    if(value.state==='cancelled')for(const entry of (value.feedback||[]).filter(x=>x.step==='cancel'))node(card,'p',labels.cancel+' · '+entry.text);
    if(value.feedback?.some(x=>x.step==='consultation')){
      node(card,'p','Hồ sơ hiện tại · '+[value.quantity,value.location,value.required_date].filter(Boolean).join(' · '));
    }
    node(card,'p',(labels[value.state]||value.state)+' · Lần cập nhật '+value.revision);
    if(x.entity==='leads' && active!=='reviewer'){
      if(wait){
        const info=node(card,'div');info.className='desk-wait';
        node(info,'strong','Chờ Sales nhận · '+waitLabel(wait.elapsed_seconds));
        if(wait.assigned_at)node(info,'span','Giao gần nhất lúc '+localTime(wait.assigned_at));
        if(!wait.recipient_has_access){
          node(info,'p','Người nhận chưa có quyền trên bàn giao. Kiểm tra quyền hoặc chuyển người phụ trách.');
        }
      }
      if(x.identity_review?.decision==='keep_separate'){
        const why={inactive_request:'Yêu cầu đã đóng.',no_quote_permission:'Chưa có quyền phản hồi báo giá.',
          unverified_identity:'Chưa xác minh người mua từ riêng phiếu này. Quản trị viên đối chiếu riêng từng yêu cầu với biểu mẫu.'};
        node(card,'p','Giữ riêng phiếu · '+why[x.identity_review.reason]);
      }
      const history=(value.feedback||[]).filter(f=>f.step==='accept' || f.step==='reject');
      if(history.length){
        node(card,'strong','Lịch sử tiếp nhận và từ chối');
        const list=node(card,'ol');
        for(const entry of history)node(list,'li',(entry.step==='accept'?'Tiếp nhận':'Từ chối')+' · '+entry.text);
      }
    }
    if(value.location)node(card,'p',value.location);
    if(value.confirmed_for)node(card,'p','Lịch xác nhận · '+new Date(value.confirmed_for).toLocaleString('vi-VN'));
    const options=actions(x.entity,value);if(!options.length)return card;
    const form=node(card,'form'),step=field(form,'Thao tác',null,options.map(s=>[s,labels[s]])),fields=node(form,'div');
    let extra,reason,changes;
    function update() {
      fields.replaceChildren();extra=null;reason=null;changes={};
      if(['refer','assign','reassign'].includes(step.value))extra=field(fields,'Mã người nhận có quyền trong chiến dịch','text');
      if(step.value==='consultation'){
        reason=field(fields,'Nội dung tư vấn','text');
        changes.quantity=field(fields,'Số lượng khách bổ sung','number');
        changes.quantity.step='any';
        changes.location=field(fields,'Địa điểm khách bổ sung','text');
        changes.required_date=field(fields,'Ngày cần hàng bổ sung','date');
        for(const input of Object.values(changes))input.required=false;
      }
      if(['confirm','reschedule'].includes(step.value))extra=field(fields,'Thời gian hẹn','datetime-local');
      if(['review_feedback','cancel','complete','no_show','reassign','reschedule','accept','reject'].includes(step.value))reason=field(fields,'Nhận xét và lý do','text');
    }
    step.addEventListener('change',update);update();
    let previous='',key='';
    submit(form,'Ghi nhận',()=>{
      const kind=['review_feedback','consultation'].includes(step.value)?step.value:x.entity==='leads'?'sales':'appointment_decision';
      const payload={kind,plan_id:value.plan_id,expected_revision:value.revision};
      if(kind==='review_feedback')Object.assign(payload,{entity:x.entity,entity_id:value.id,note:reason.value});
      else if(kind==='consultation'){
        Object.assign(payload,{rfq_id:value.id,note:reason.value});
        for(const [name,input] of Object.entries(changes))if(input.value)payload[name]=input.value;
      } else {
        payload[kind==='sales'?'rfq_id':'appointment_id']=value.id;payload.step=step.value;
        if(extra) {if(extra.type==='datetime-local')payload.confirmed_for=new Date(extra.value).toISOString();else payload.assignee_id=extra.value.trim();}
        if(reason)payload[kind==='sales'?'reason':'feedback']=reason.value;
      }
      const logical=JSON.stringify(payload);
      if(logical!==previous){key=crypto.randomUUID();previous=logical;form.dataset.at=new Date().toISOString();}
      if(kind!=='review_feedback')payload.occurred_at=form.dataset.at;
      post(form,root()+'/'+active+'/decisions',{...payload,request_id:key});
    });
    return card;
  }
  function showInbox(state) {
    const queue=state.sales_queue, pending=new Map();
    if(queue){
      const blocked=queue.entries.filter(entry=>!entry.recipient_has_access).length;
      queue.entries.forEach((entry,rank)=>pending.set(entry.rfq_id,{...entry,rank}));
      const summary=node(controls,'div');summary.className='desk-queue';
      node(summary,'strong',pending.size+' phiếu chờ Sales nhận'+(blocked?' · '+blocked+' cần kiểm tra quyền':''));
      node(summary,'span','Tính đến '+localTime(queue.observed_at));
      const refresh=node(summary,'button','Đọc lại bàn giao');refresh.type='button';
      refresh.addEventListener('click',async ()=>{
        if(!await allowRedraw())return;
        const next=epoch+1;
        await load();
        if(epoch===next && document.activeElement===document.body){
          (controls.querySelector('.desk-queue button')||campaign).focus();
        }
      });
    }
    const rows=state.items.map(item=>{
      const v=item.value, entry=pending.get(v.id);
      const wait=item.entity==='leads' && v.state==='assigned' && entry?.revision===v.revision && entry?.plan_id===v.plan_id
        ?entry:null;
      return {item,wait};
    });
    rows.sort((a,b)=>(a.wait?.rank??pending.size)-(b.wait?.rank??pending.size));
    for(const row of rows)row.card=renderCase(row.item,row.wait);
    const notes=state.feedback.map(f=>({entry:f,line:node(cases,'p',f.entity_id+' · Nhận xét lần '+f.reviewed_revision+' · '+f.note)}));
    const total=rows.length;
    const overview=total?total+' hồ sơ trong phạm vi phụ trách.':'Chưa có hồ sơ được giao.';
    notice.textContent=overview;
    if(!['marketing_operator','business_owner'].includes(active) || !rows.some(r=>r.item.entity==='leads'))return;
    const filter=field(controls,'Lọc hồ sơ bàn giao',null,[
      ['all','Tất cả hồ sơ'],['assigned','Chờ Sales tiếp nhận'],['access','Cần kiểm tra quyền nhận'],
      ['accepted','Đã nhận, chưa báo giá'],['rejected','Yêu cầu đã từ chối']
    ]);
    filter.dataset.deskFilter='';
    filter.addEventListener('change',()=>{
      // Filter by current state. A previously accepted request can since have been rejected.
      // Keep the live cards so changing this view never drops an unfinished form.
      const all=filter.value==='all', visible=new Set();
      for(const {item,card,wait} of rows){
        const match=filter.value==='access' ? wait?.recipient_has_access===false : item.entity==='leads' && item.value.state===filter.value;
        card.hidden=!all && !match;
        if(match)visible.add(item.value.id);
      }
      for(const {entry,line} of notes)line.hidden=!all && (entry.entity!=='leads' || !visible.has(entry.entity_id));
      notice.textContent=all?overview:visible.size?visible.size+' yêu cầu báo giá phù hợp.':'Không có yêu cầu báo giá phù hợp.';
    });
  }
  async function load() {
    clear();if(!cid)return;
    const generation=epoch,path=root();notice.textContent='Đang tải bàn giao…';
    try {
      const access=await api(path+'/access');if(generation!==epoch)return;
      const grantList=access.may_manage?await api(path+'/grants'):[];if(generation!==epoch)return;
      if(access.may_manage)manager(grantList);
      if(!access.roles.length){notice.textContent='Tài khoản chưa được giao vai trò trong chiến dịch này.';return;}
      if(!access.roles.includes(active))active=access.roles[0];
      const chooser=field(controls,'Vai trò đang làm việc',null,access.roles.map(r=>[r,roles[r]]));chooser.value=active;
      chooser.addEventListener('change',async ()=>{
        const next=chooser.value;
        chooser.value=active;
        if(await allowRedraw()){active=next;load();}
      });
      const state=await api(path+'/'+active+'/inbox');if(generation!==epoch)return;
      showInbox(state);
    }catch(e){if(generation===epoch)notice.textContent=e.message;}
  }
  campaign.addEventListener('change',async ()=>{
    const next=campaign.value;
    campaign.value=cid;
    if(await allowRedraw()){cid=next;campaign.value=cid;active='';load();}
  });
  return {scope,clear:()=>{cid='';active='';clear();panel.hidden=true;}};
}
