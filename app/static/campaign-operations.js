/* Render from scoped API receipts. Controls reuse the campaign's revision and retry handling. */
function campaignOperationMessage(text) {
  const known=[
    ['The spend lock has a newer revision','Đã có đề xuất khóa chi mới hơn. Tải lại trạng thái để đọc bản mới.'],
    ['The cap is above the approved plan budget','Trần chi vượt ngân sách của kế hoạch đã duyệt. Nhập số nhỏ hơn hoặc bằng ngân sách.'],
    ['The forecast spend is above the cap','Chi dự báo cao nhất vượt trần chi. Giảm dự báo hoặc tăng trần chi.'],
    ['The owner of the spend must be a current approver','Người chịu trách nhiệm phải đang có quyền duyệt trong workspace này.'],
    ['Approve the current proposed spend lock','Đề xuất này đã đổi hoặc đã được duyệt. Tải lại trạng thái để đọc bản hiện tại.'],
    ['The owner of this spend lock is no longer an approver','Người chịu trách nhiệm không còn quyền duyệt. Gửi một đề xuất khóa chi mới.'],
    ['Approve a spend lock (forecast, cap and owner)','Việc này có thể phát sinh chi. Cần một khóa chi đã duyệt trước khi cho phép chạy.'],
    ['The spend lock changed after this action was authorized','Khóa chi đã đổi sau khi việc này được cho phép. Hủy việc này rồi lên lịch lại.'],
    ['The owner or the approver of the spend lock is no longer','Người chịu trách nhiệm hoặc người duyệt khóa chi không còn quyền duyệt. Cần duyệt một khóa chi mới.'],
    ['This action would exceed the cap of the spend lock','Việc này làm tổng chi vượt trần chi đã khóa.'],
    ['The target changed after the preview','Đích đến đã đổi sau khi xem trước. Tải lại trạng thái, cho phép chạy rồi xem trước lại.'],
    ['The target changed','Đích đến đã đổi. Tải lại trạng thái rồi xem trước đầu ra.'],
    ['The right changed after the preview','Quyền chạy đã đổi sau khi xem trước. Tải lại trạng thái rồi xem trước lại.'],
    ['The target is not the one you read','Đích đến không còn là đích bạn vừa đọc. Tải lại trạng thái để đọc đích mới.'],
    ['Name the current preview of this action','Đã có bản xem trước mới hơn. Tải lại trạng thái để đọc bản đó rồi chạy.'],
    ['Only an authorized action that did not run yet','Chỉ xem trước được việc đã được cho phép và chưa chạy. Tải lại trạng thái.'],
    ['Execution authority was withdrawn','Người cho phép chạy không còn quyền duyệt. Hủy việc này rồi lên lịch lại.'],
    ['Execution is not due or is no longer retryable','Chưa đến giờ chạy, hoặc việc này đã chạy xong hay hết lượt thử.'],
    ['A different campaign approver must authorize','Cần một người duyệt khác cho phép chạy.'],
    ['Approval would exceed the simulated campaign budget','Việc này làm tổng chi vượt ngân sách của kế hoạch đã duyệt.'],
    ['Only pending sandbox work can change its target','Việc này đã chạy hoặc đã hủy nên không đổi đích được. Tải lại trạng thái.'],
    ['Scheduled capability or its group approval changed','Nội dung hoặc lượt duyệt của nhóm nội dung này đã đổi. Hủy việc này rồi lên lịch lại.'],
    ['Simulated action needs current independent QA','Tài liệu đã đổi hoặc chưa qua QA độc lập. Duyệt bản hiện tại, hủy việc này rồi lên lịch lại.'],
    ['The exact asset group needs a current independent approval','Nhóm nội dung này cần lượt duyệt của một người khác còn quyền duyệt.'],
    ['Independent Marketing Studio signoff is required','Nội dung cần được một người khác còn quyền duyệt ký lại trong Marketing Studio.'],
    ['The final Studio reviewer no longer has approval authority','Người duyệt nội dung không còn quyền duyệt. Cần một người duyệt khác duyệt lại nội dung.'],
    ['Knowledge dependencies changed','Dữ liệu nguồn của kế hoạch đã đổi. Cần lập và duyệt kế hoạch mới.'],
    ['Revision lacks current approved authority','Dữ liệu nguồn của kế hoạch không còn được duyệt. Cần duyệt lại nguồn, hoặc lập và duyệt kế hoạch mới.'],
    ['Campaign revision is no longer active','Kế hoạch đã được thay bằng bản mới. Hủy việc này rồi lên lịch lại.'],
    ['Name the ad account of this action first','Việc này chưa ghi tài khoản quảng cáo. Ghi một tài khoản đã duyệt trước.'],
    ['This ad account is not on the approved list','Tài khoản này không có trong danh sách đã duyệt của thương hiệu này.'],
    ['The ad account was withdrawn','Tài khoản quảng cáo đã ngừng dùng. Ghi một tài khoản đã duyệt khác.'],
    ['The ad account changed after the preview','Tài khoản quảng cáo đã đổi sau khi xem trước. Tải lại trạng thái rồi xem trước lại.'],
    ['The ad account changed; read it again','Thông tin tài khoản quảng cáo đã đổi. Đọc lại rồi ghi lại tài khoản cho việc này.'],
    ['The ad account pays in another currency','Tài khoản quảng cáo trả bằng đơn vị tiền khác với kế hoạch.'],
    ['This ad account is approved for another customer','Tài khoản này đang được duyệt cho một khách hàng khác. Ngừng dùng ở khách hàng đó trước.'],
    ['The ad account is not the one you read','Tài khoản quảng cáo không còn là tài khoản bạn vừa đọc. Tải lại trạng thái để đọc lại.'],
    ['Only pending sandbox work can change its ad account','Việc này đã chạy hoặc đã hủy nên không đổi tài khoản được. Tải lại trạng thái.'],
    ['The ad account has a newer revision','Tài khoản này đã có trong danh sách hoặc vừa được sửa. Tải lại trạng thái để đọc bản mới.'],
    ['The ad account entry was changed or decided already','Mục này đã đổi hoặc đã có quyết định. Tải lại trạng thái để đọc bản mới.'],
    ['A different approver must approve the ad account','Cần một người duyệt khác đồng ý với tài khoản này.'],
    ['Campaign has no approved plan','Chiến dịch chưa có kế hoạch đang được duyệt.'],
  ];
  return known.find(([start])=>String(text).startsWith(start))?.[1]||text;
}
// The name the person gave themselves, else an address when the server may tell it, else the role; the founder of a workspace is its only owner.
function campaignPerson(person,id,actor) {
  if(id===actor)return 'bạn';
  const named=typeof amcStaff==='undefined' ? '' : amcStaff.named(id);
  if(named)return named;
  if(person?.email)return person.email;
  const role={owner:'Chủ workspace',admin:'Quản trị viên',editor:'Biên tập viên',viewer:'Người xem'}[person?.role];
  return role==='Chủ workspace'?role:(role||'Người không còn trong workspace')+' (mã '+String(id).slice(0,8)+')';
}
// Why the server would refuse this step now, in the words of the person who would press the button.
function campaignRefusal(action,kind,reason) {
  const timed=action.execution_mode==='scheduled';
  if(reason.startsWith('Execution is not due')){
    if(action.attempts>=3)return 'Đã hết lượt thử. Hủy việc này rồi lên lịch lại.';
    return timed?'Bộ điều phối sẽ chạy việc này khi đến giờ.':'Chưa đến giờ chạy. Khi đến giờ, tải lại trạng thái để chạy.';
  }
  if(reason.startsWith(adUnread))return 'Đọc tài khoản quảng cáo của việc này, rồi cho phép chạy bằng nút bên dưới.';
  const said=campaignOperationMessage(reason);
  return (kind==='authorize'?'Chưa cho phép chạy được. ':timed?'Bộ điều phối sẽ không chạy việc này. ':'Chưa chạy được. ')
    +(said===reason?'Tài liệu, kế hoạch hoặc dữ liệu nguồn không còn đủ điều kiện. Nhờ người phụ trách nội dung kiểm tra. Hệ thống trả lời: '+reason:said);
}
// Every approved content group with the local destinations that carry it.
function campaignTargets(production) {
  const groupFor = {landing:'copy',seo:'seo',strategy:'client_strategy',measurement:'client_measurement',
    ad:'ad',social:'social',calendar:'calendar',creative_brief:'creative_brief'};
  const options = [];
  for (const asset of production.assets) {
    const group=groupFor[asset.kind];
    if (!group || !asset.approval_receipt || !['approved','shared'].includes(asset.status)) continue;
    const placement=['paid_media','sandbox_ad_slot','rehearse_placement','Vị trí quảng cáo'];
    const routes=({copy:[['website','sandbox_page','render_preview','Trang web'],placement],ad:[placement],
      seo:[['organic_search','sandbox_search','render_preview','Kết quả tìm kiếm']],
      social:[['organic_social','sandbox_social','render_preview','Mạng xã hội']]})[group]||[['internal','sandbox_review','render_preview','Duyệt nội bộ']];
    for (const [channel,destination,action_type,name] of routes) options.push({asset,group,channel,destination,action_type,name});
  }
  return options;
}
const campaignModes=[['scheduled','Bộ điều phối cục bộ'],['manual','Chạy bằng tay']];
function campaignTarget(option,mode) {
  return {contract:'sandbox-capability/1',action_type:option.action_type,channel:option.channel,destination:option.destination,
    group:option.group,group_digest:option.asset.digest,mode};
}
// The same approved document goes elsewhere. The command names the target that was read, if there was one, so a move by someone else is noticed.
function campaignRetarget({row,action,plan,targets,add,details,pick,command,sandbox}) {
  const same=(o,mode)=>action.target?.destination===o.destination && action.target.group===o.group && action.target.mode===mode;
  const choices=targets.filter(o=>o.asset.deliverable_id===action.deliverable_id && o.asset.revision===action.asset_revision
    && o.asset.document_digest===action.asset_digest).flatMap(o=>campaignModes.filter(([mode])=>!same(o,mode)).map(([mode,name])=>({o,mode,name})));
  if(!choices.length)return;
  const form=add(details(row,'Đổi đích đến'),'form');
  add(form,'small','Đổi đích sẽ hủy lượt cho phép chạy và bản xem trước hiện có. Một người duyệt khác cần cho phép lại.');
  const choice=pick(form,'Đích đến mới',choices.map(({o,name},i)=>[String(i),o.name+' · '+name+' · '+o.asset.title]));
  command(form,'Lưu đích đến mới',()=>{
    const {o,mode}=choices[Number(choice.value)];
    return sandbox(plan,{kind:'retarget_action',action_id:action.id,...(action.target?{target_digest:action.target.capability_digest}:{}),target:campaignTarget(o,mode)});
  },{form:true});
}
function campaignOperationForms({plan,production,ops,actions,sales,add,details,field,pick,command,sandbox,actor,targets:options}) {
  const who=id=>campaignPerson(ops.people?.[id],id,actor);
  campaignAdAccounts({plan,ops,actions,who,add,details,field,pick,command,sandbox,actor});
  // A cost or a paid placement runs only under an approved spend lock of this plan.
  const lock=ops.spend_lock, locks=ops.spend_locks||[], newest=locks[locks.length-1];
  const vnd=value=>value.toLocaleString('vi-VN')+' VND';
  const terms=(box,row)=>{
    add(box,'p','Trần chi '+vnd(row.cap_vnd)+' · Chi dự báo '+vnd(row.forecast.spend_low_vnd)+' đến '+vnd(row.forecast.spend_high_vnd));
    add(box,'p',row.forecast.result_name+' (ước tính): '+row.forecast.result_low+' đến '+row.forecast.result_high);
    add(box,'p','Giả định: '+row.forecast.assumptions.join(' · ')+' · Nguồn: '+row.forecast.source);
    add(box,'small','Người chịu trách nhiệm '+(row.owner_id!==actor && row.owner_id===row.proposed_by?'là người đề xuất: ':'là ')+who(row.owner_id)+' · mã đối chiếu '+row.digest.slice(0,12));
  };
  const spend=details(actions,'Khóa dự báo, trần chi và người chịu trách nhiệm · '+(!lock?'chưa khóa':lock.in_force?'đang hiệu lực':'hết hiệu lực'));
  spend.querySelector('summary').dataset.entity='spend_lock';
  add(spend,'p','Trần chi là số tiền tối đa chiến dịch được chi. Quảng cáo và việc có chi phí chỉ chạy sau khi một người duyệt đề xuất khóa chi và một người duyệt khác đồng ý. Ngân sách của kế hoạch: '
    +vnd(plan.budget_vnd)+'. Tiền ở đây là mô phỏng.');
  if(lock)terms(spend,lock);
  if(newest && newest.status==='proposed' && newest.plan_id===plan.id){
    const draft=details(spend,'Bản đề xuất '+newest.revision+' đang chờ duyệt');
    terms(draft,newest);
    if(newest.proposed_by===actor)add(draft,'small','Cần một người duyệt khác.');
    else command(draft,'Duyệt khóa chi',()=>sandbox(plan,{kind:'approve_spend_lock',expected_digest:newest.digest}));
  }
  {
    const f=add(details(spend,'Đề xuất khóa chi mới (bạn là người chịu trách nhiệm)'),'form');
    const cap=field(f,'Trần chi (VND)','number'), low=field(f,'Chi dự báo thấp nhất (VND)','number'), high=field(f,'Chi dự báo cao nhất (VND)','number'),
      result=field(f,'Kết quả dự báo','text'), least=field(f,'Kết quả thấp nhất','number'), most=field(f,'Kết quả cao nhất','number'),
      basis=field(f,'Giả định','text'), source=field(f,'Nguồn của dự báo','text');
    for(const node of [cap,low,high,least,most])node.min=0;
    command(f,'Gửi đề xuất khóa chi',()=>{
      if(low.valueAsNumber>high.valueAsNumber)throw Error('Chi dự báo thấp nhất đang lớn hơn chi dự báo cao nhất.');
      if(least.valueAsNumber>most.valueAsNumber)throw Error('Kết quả thấp nhất đang lớn hơn kết quả cao nhất.');
      return sandbox(plan,{kind:'propose_spend_lock',expected_revision:newest?newest.revision:0,cap_vnd:cap.valueAsNumber,
      owner_id:actor,forecast:{spend_low_vnd:low.valueAsNumber,spend_high_vnd:high.valueAsNumber,result_name:result.value,
        result_low:least.valueAsNumber,result_high:most.valueAsNumber,assumptions:[basis.value],source:source.value}});
    },{form:true});
  }
  if (options.length) {
    const f=add(details(actions,'Lên lịch cho một nhóm nội dung đã duyệt'),'form');
    const target=pick(f,'Tài sản và đích mô phỏng',options.map((o,i)=>[String(i),o.asset.title+' · '+o.name]));
    const mode=pick(f,'Cách thực hiện',campaignModes);
    const id=field(f,'Mã lịch nhóm','text'), due=field(f,'Thời gian đến hạn','datetime-local'), fee=field(f,'Dự toán (VND)','number','0');
    const account=adAccountChoice(f,ops,pick);
    command(f,'Giao tác vụ sandbox',()=>{
      const o=options[Number(target.value)];
      return sandbox(plan,{kind:'schedule',action_id:id.value,due_at:new Date(due.value).toISOString(),cost_vnd:fee.valueAsNumber,
        deliverable_id:o.asset.deliverable_id,expected_revision:o.asset.revision,expected_digest:o.asset.document_digest,
        target:campaignTarget(o,mode.value),...account()});
    },{form:true});
  }
  if(production.assets.some(asset=>!asset.approval_receipt))add(actions,'small','Chỉ nhóm nội dung trên bản giao đã qua QA và có biên nhận duyệt riêng mới xuất hiện trong danh sách điều phối.');
  if (plan.buyer_action==='appointment' && plan.selling_unit) {
    const f=add(details(sales,'Yêu cầu lịch dịch vụ'),'form');
    const id=field(f,'Mã lịch hẹn','text'), qty=field(f,'Số lượng ('+plan.selling_unit+')','number','1'),
      when=field(f,'Giờ mong muốn','datetime-local'), place=field(f,'Nơi phục vụ','text'), purpose=field(f,'Nội dung dịch vụ','text');
    field(f,'Khách yêu cầu liên hệ để đặt lịch','checkbox');
    let observed;
    command(f,'Ghi nhận lịch hẹn',()=>sandbox(plan,{kind:'appointment',contract:'service-appointment/1',appointment_id:id.value,product_id:plan.product_id,
      unit:plan.selling_unit,quantity:qty.value,location:place.value,requested_for:new Date(when.value).toISOString(),service_scope:purpose.value,
      contact_purpose:'appointment_request',occurred_at:observed??=new Date().toISOString()}),{form:true});
  }
  const names={requested:'Đã yêu cầu',confirmed:'Đã xác nhận',assigned:'Đã phân công',completed:'Đã phục vụ',cancelled:'Đã hủy',no_show:'Khách vắng mặt'};
  for(const row of ops.appointments){
    const box=details(sales,row.id+' · '+names[row.state]);
    const slot=row.confirmed_for||row.requested_for;
    add(box,'p',[row.service_scope,row.location,slot?new Date(slot).toLocaleString('vi-VN'):'Chờ chọn giờ'].filter(Boolean).join(' · '));
    if(row.assignee_id)add(box,'p','Người phụ trách: '+who(row.assignee_id));
    for(const h of row.history) if(h.feedback)add(box,'p',h.feedback);
    const next={requested:['confirm','cancel'],confirmed:['assign','cancel','no_show'],assigned:['complete','cancel','no_show']}[row.state]||[];
    for(const step of next){
      if(step==='complete' && row.assignee_id!==actor)continue;
      const label={confirm:'Xác nhận lịch hẹn',assign:'Nhận phụ trách lịch',complete:'Hoàn thành dịch vụ',cancel:'Hủy lịch hẹn',no_show:'Ghi nhận vắng mặt'}[step];
      const f=add(details(box,label),'form');
      const when=step==='confirm'?field(f,'Giờ hẹn đã thống nhất','datetime-local'):null;
      const note=['complete','cancel','no_show'].includes(step)?field(f,'Kết quả và phản hồi','text'):null;
      let observed;
      command(f,'Lưu '+label.toLocaleLowerCase('vi'),()=>sandbox({id:row.plan_id},{kind:'appointment_decision',appointment_id:row.id,expected_revision:row.revision,
        step,occurred_at:observed??=new Date().toISOString(),...(when?{confirmed_for:new Date(when.value).toISOString()}:{}),...(note?{feedback:note.value}:{}),
        ...(step==='assign'?{assignee_id:actor}:{})}),{form:true});
    }
  }
}
