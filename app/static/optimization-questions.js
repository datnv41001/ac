/* Keep, change, stop or test: a question is asked before its data exists, and read on its planned days. Text is written with textContent only. */
function createOptimizationQuestions(api) {
  const by=id=>document.getElementById(id);
  const panel=by('optimization-questions'), board=by('questions-board'), notice=by('questions-notice');
  const verdicts={hold:'HOLD: tạm giữ nguyên, chưa kết luận',keep:'Giữ bản đang dùng',change:'Đổi sang phương án mới',stop:'Dừng phương án mới',
    test:'Cần thử nghiệm chia ngẫu nhiên'};
  const states={open:'Đang chờ số liệu',concluded:'Đã có câu trả lời',withdrawn:'Đã rút'};
  const metrics={'rfq.received':'Có gửi yêu cầu báo giá (kể cả thiếu thông tin)','rfq.qualified':'Gửi yêu cầu báo giá đủ thông tin',
    'appointment.requested':'Có gửi yêu cầu đặt lịch','appointment.confirmed':'Lịch hẹn được nhân sự xác nhận','appointment.completed':'Buổi hẹn đã hoàn tất'};
  const terms={metric:'điều được đếm',follow_up_days:'số ngày theo dõi',baseline_bp:'tỷ lệ hiện tại',lift_bp:'mức tăng cần thấy',looks:'số lần xem kết quả',
    assignment:'cách chia nhóm',action_a:'bản đang dùng',action_b:'phương án mới',window:'khoảng thời gian'};
  const refusals=[
    ['There is an open question','Đang có một câu hỏi mở về một trong hai việc này. Điều kiện và thời gian đã đăng ký được giữ nguyên cho đến khi có câu trả lời.'],
    ['The size or the days changed','Cỡ mẫu hoặc ngày bắt đầu đã đổi. Xem lại cỡ mẫu rồi đăng ký.'],
    ['Only the planned days are read','Chưa đến ngày xem đã đăng ký.'],
    ['This question has ended','Câu hỏi này đã kết thúc. Hãy đặt câu hỏi mới với thời gian riêng.'],
    ['The question differs','Câu hỏi vừa đổi. Tải lại rồi đọc bản mới.'],
    ['This plan records no receipts','Kế hoạch này không ghi nhận điều bạn muốn đếm.'],
    ['Compare two actions','Chọn hai việc của kế hoạch đang duyệt, chưa bị hủy.'],
    ['Campaign revision is no longer active','Kế hoạch đã được thay bằng bản mới. Tải lại trang.'],
    ['A different approver','Cần một người duyệt khác.'],
    ['This answer was already proposed','Câu trả lời này đã được đề xuất, hoặc thuộc về kế hoạch cũ.'],
  ];
  const say=error=>refusals.find(([start])=>String(error.message).startsWith(start))?.[1]||campaignOperationMessage(error.message);
  const day=value=>value.split('-').reverse().join('/'), whole=new Intl.NumberFormat('vi-VN'), percent=bp=>(bp/100).toLocaleString('vi-VN');
  let tenant='', role='', actor='', cid='', epoch=0;
  const add=(parent,tag,text,cls)=>{const node=document.createElement(tag);if(text!=null)node.textContent=text;if(cls)node.className=cls;parent.append(node);return node;};
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/campaigns/'+encodeURIComponent(cid);
  function lacking(item) {
    return {
      registered_question:()=>'Chưa có câu hỏi nào được đăng ký trước khi có số liệu cho kế hoạch đang duyệt.',
      look_day:()=>'Chưa đến ngày xem kết quả: '+day(item.opens_on)+'.',
      sample:()=>'Chưa đủ khách: cần '+whole.format(item.needed)+' khách mỗi nhóm, có '+whole.format(item.a)+' ở bản đang dùng và '+whole.format(item.b)+' ở phương án mới.',
      uneven:()=>'Hai nhóm lệch nhau quá nhiều ('+whole.format(item.a)+' và '+whole.format(item.b)+' khách) so với chia ngẫu nhiên. Kiểm tra cách chia khách.',
      mixed:()=>'Có '+whole.format(item.visitors)+' khách xem cả hai bản, nên hai nhóm không còn tách biệt.',
      not_random:()=>'Khách không được chia nhóm ngẫu nhiên, nên chưa thể nói hai bản như nhau hay khác nhau.',
      wait:()=>'Lần xem sớm này chưa thấy chênh lệch đủ lớn và đủ rõ. Chờ lần xem kế tiếp.',
      unclear:()=>'Đủ khách nhưng chênh lệch vẫn có thể do ngẫu nhiên. Muốn biết rõ hơn cần một câu hỏi mới.',
    }[item.code]?.()||item.code;
  }
  function reasons(parent,missing,today='') {
    if(!missing.length)return;
    const list=add(parent,'ul');for(const item of missing)add(list,'li',item.code==='look_day' && item.opens_on<=today
      ?'Đã đến ngày xem kết quả. Bấm «Xem kết quả theo kế hoạch» ở câu hỏi đang chờ.':lacking(item));
  }
  function clear() {epoch++;board.replaceChildren();notice.textContent='';}
  // One logical request keeps its key across a lost answer; other inputs are a new request.
  function send(button,build,done) {
    let key,signature;
    return async event=>{
      event.preventDefault();if(button.disabled)return;
      const turn=epoch;button.parentElement.querySelector('.engine-error')?.remove();button.disabled=true;
      try{
        const {path,payload,name}=build(), next=JSON.stringify([path,payload]);
        if(next!==signature){key=crypto.randomUUID();signature=next;}
        const answer=await api(root()+path,'POST',name?{...payload,[name]:key}:payload);
        if(turn!==epoch)return;
        if(done)done(answer);
        else if(await load()){notice.textContent='Đã ghi nhận.';notice.focus();}
      }catch(error){
        if(turn===epoch)add(button.parentElement,'small',say(error),'engine-error').setAttribute('role','alert');
      }finally{button.disabled=false;}
    };
  }
  function act(parent,title,build) {
    const box=add(parent,'div'), button=add(box,'button',title);button.type='button';button.addEventListener('click',send(button,build));
  }
  function earlier(parent,value) {
    if(value)add(parent,'p','Câu hỏi mới, không so được với lần trước. Đã có '+value.count+' câu hỏi về các việc này hoặc cùng tài liệu. Khác lần gần nhất ở: '
      +value.changed.map(key=>terms[key]).join(', ')+'. Càng hỏi nhiều lần, càng dễ gặp một kết quả tốt do may mắn.');
  }
  function size(parent,asked) {
    add(parent,'p','Cần '+whole.format(asked.per_group)+' khách mỗi nhóm, tổng '+whole.format(asked.total)+' khách, trong '+whole.format(asked.days)+' ngày.');
    if(asked.schedule.length)add(parent,'p','Tính khách vào từ '+day(asked.starts_on)+' đến '+day(asked.schedule.at(-1).ends_on)+'. Ngày xem kết quả: '
      +asked.schedule.map(look=>day(look.opens_on)).join(', ')+'.');
  }
  function editor(parent,data) {
    const box=add(parent,'details'), form=(add(box,'summary','Đặt câu hỏi mới'),add(box,'form'));
    if(data.actions.length<2){form.remove();add(box,'p','Cần ít nhất hai việc chưa hủy trong kế hoạch đang duyệt để so sánh.');return;}
    const pick=(label,items)=>{const node=add(add(form,'label',label),'select');for(const [id,name] of items)node.add(new Option(name,id));return node;};
    const number=(label,value,min,max,step=1)=>{const node=add(add(form,'label',label),'input');Object.assign(node,{type:'number',required:true,value,min,max,step});return node;};
    const names=data.actions.map(id=>[id,id]), old=pick('Bản đang dùng',names), fresh=pick('Phương án mới',names);fresh.selectedIndex=1;
    const guess=add(add(form,'label','Vì sao phương án mới có thể tốt hơn'),'input');guess.required=true;guess.maxLength=160;
    const metric=pick('Đếm điều gì',data.metrics.map(id=>[id,metrics[id]]));
    const base=number('Tỷ lệ hiện tại (%)','',.01,98,.01), lift=number('Mức tăng nhỏ nhất đáng để đổi (điểm phần trăm)','',.01,98,.01);
    const daily=number('Số khách mỗi ngày của cả hai bản','',1,10000000), follow=number('Theo dõi mỗi khách trong (ngày)',7,1,30);
    const looks=pick('Số lần xem kết quả',[[1,'1 lần, khi kết thúc'],[2,'2 lần'],[3,'3 lần'],[4,'4 lần']]);
    const chance=pick('Khách vào bản nào là do',[['random','Hệ thống chia ngẫu nhiên'],['not_random','Khách tự chọn, hoặc hai kênh khác nhau']]);
    const button=add(form,'button','Xem cỡ mẫu và số ngày');button.type='submit';
    const shown=add(box,'div');shown.setAttribute('aria-live','polite');
    form.addEventListener('input',()=>shown.replaceChildren());
    let sent;
    const payload=()=>({plan_id:data.plan_id,action_a:old.value,action_b:fresh.value,metric:metric.value,follow_up_days:follow.valueAsNumber,
      baseline_bp:Math.round(base.valueAsNumber*100),lift_bp:Math.round(lift.valueAsNumber*100),looks:Number(looks.value),visitors_per_day:daily.valueAsNumber,
      assignment:chance.value,hypothesis:guess.value});
    form.addEventListener('submit',send(button,()=>{
      if(old.value===fresh.value)throw Error('Chọn hai việc khác nhau.');
      if(base.valueAsNumber+lift.valueAsNumber>99)throw Error('Tỷ lệ hiện tại cộng mức tăng phải từ 99% trở xuống.');
      shown.replaceChildren();sent=payload();return {path:'/optimization-questions/estimate',payload:sent};
    },asked=>{
      if(JSON.stringify(payload())!==JSON.stringify(sent))return;  // the form changed while the server was counting
      const part=add(shown,'div',null,'engine-preview');size(part,asked);earlier(part,asked.earlier);const read=sent;
      if(asked.looks<read.looks)add(part,'p','Thời gian này chỉ đủ cho '+asked.looks+' lần xem, không phải '+read.looks+'.');
      if(!asked.registrable){add(part,'p','Lâu hơn 12 tuần nên không đăng ký được. Chọn mức tăng lớn hơn, hoặc chờ khi có nhiều khách hơn.');return;}
      add(part,'p','Sau khi đăng ký, không đổi được điều kiện và thời gian. Khách vào trước ngày bắt đầu không được tính.');
      act(part,'Đăng ký câu hỏi',()=>({path:'/optimization-questions',name:'key',payload:{...read,expected_digest:asked.digest}}));
    }));
  }
  function answer(parent,look,data) {
    const part=add(parent,'div',null,'engine-preview'), {a,b}=look.counts;
    add(part,'strong',verdicts[look.verdict]);add(part,'p',look.recommendation);reasons(part,look.missing);
    add(part,'p','Bản đang dùng: '+a.reached+' trên '+a.visitors+' khách. Phương án mới: '+b.reached+' trên '+b.visitors+' khách.');
    if(look.interval_bp)add(part,'small','Chênh lệch thật có thể nằm từ '+percent(look.interval_bp[0])+' đến '+percent(look.interval_bp[1])+' điểm phần trăm.');
    const left=[['mixed','khách xem cả hai bản'],['seen_before','khách đã vào trước ngày bắt đầu']].filter(([key])=>look.counts[key]).map(([key,name])=>look.counts[key]+' '+name);
    if(look.late.visitors)left.push(look.late.visitors+' khách được nhập sau khi chốt số');
    if(look.late.reached)left.push(look.late.reached+' kết quả được nhập sau khi chốt số');
    if(left.length)add(part,'small','Không tính: '+left.join(', ')+'.');
    if(look.verdict==='hold')return;
    const proposal=data.proposals[look.id];
    const order=(title,kind)=>act(part,title,()=>({path:'/sandbox/commands',name:'request_id',payload:{kind,plan_id:data.plan_id,proposal_id:look.id}}));
    if(proposal?.status==='approved')add(part,'p','Đã được một người khác duyệt.');
    else if(look.plan_id!==data.plan_id)add(part,'p','Câu trả lời này thuộc về kế hoạch cũ. Muốn làm theo, hãy đặt câu hỏi mới cho kế hoạch đang duyệt.');
    else if(!proposal)order('Đề xuất làm theo câu trả lời này','propose_optimization');
    else if(proposal.author===actor)add(part,'p','Đã đề xuất. Cần một người duyệt khác.');
    else order('Duyệt đề xuất này','approve_optimization');
  }
  function draw(data) {
    const now=data.standing, top=add(board,'div',null,'questions-standing');
    add(top,'strong',verdicts[now.verdict]);reasons(top,now.missing,data.today);
    const again=add(board,'button','Tải lại');again.type='button';again.className='secondary';
    again.onclick=()=>{if(board.querySelector('details[open]>form'))notice.textContent='Đóng biểu mẫu đang mở rồi bấm «Tải lại». Tải lại sẽ xóa nội dung đang nhập.';else load();};
    if(data.plan_id)editor(board,data);
    for(const asked of data.questions){
      const box=add(board,'article',null,'questions-row'), head=add(box,'h4','Câu hỏi '+asked.number+': «'+asked.action_b+'» có tốt hơn «'+asked.action_a+'» không? ');
      add(head,'span',states[asked.state],'state-chip');
      add(box,'p',asked.hypothesis);
      add(box,'p','Đếm: '+metrics[asked.metric]+', trong '+asked.follow_up_days+' ngày sau lần vào đầu tiên, mỗi khách một lần. Tỷ lệ hiện tại '+percent(asked.baseline_bp)
        +'%, mức tăng cần thấy '+percent(asked.lift_bp)+' điểm phần trăm.');
      size(box,asked);earlier(box,asked.earlier);
      for(const look of asked.looks_taken)answer(box,{...look,plan_id:asked.plan_id},data);
      if(asked.withdrawn)add(box,'p','Lý do rút: '+asked.withdrawn.reason);
      if(asked.state!=='open')continue;
      const path='/optimization-questions/'+encodeURIComponent(asked.id), expected_digest=asked.digest;
      if(asked.next_look.opens_on<=data.today)act(box,'Xem kết quả theo kế hoạch',()=>({path:path+'/looks',name:'key',payload:{expected_digest}}));
      else add(box,'p','Lần xem kế tiếp: '+day(asked.next_look.opens_on)+'.');
      const undo=add(box,'details'), form=(add(undo,'summary','Rút câu hỏi vì đặt nhầm'),add(undo,'form'));
      const reason=add(add(form,'label','Lý do rút'),'input');reason.required=true;reason.maxLength=160;
      const button=add(form,'button','Rút câu hỏi');button.type='submit';
      form.addEventListener('submit',send(button,()=>({path:path+'/withdrawal',name:'key',payload:{expected_digest,reason:reason.value}})));
    }
  }
  async function load() {
    clear();if(!cid)return false;
    const turn=epoch;notice.textContent='Đang đọc câu hỏi…';
    try{
      const data=await api(root()+'/optimization-questions');
      if(turn!==epoch)return false;
      notice.textContent='';draw(data);return true;
    }catch(error){
      if(turn!==epoch)return false;
      notice.textContent=say(error);const retry=add(board,'button','Thử tải lại');retry.type='button';retry.onclick=load;return false;
    }
  }
  function follow(id) {if(id!==cid){cid=id;load();}}
  by('engine-select').addEventListener('change',event=>follow(event.target.value));
  function scope(nextTenant,nextRole,campaigns,user) {
    if(nextTenant!==tenant || nextRole!==role || user!==actor || !campaigns.some(row=>row.id===cid)){clear();cid='';}
    tenant=nextTenant;role=nextRole;actor=user;
    panel.hidden=!tenant || !['owner','admin'].includes(role) || !campaigns.length;
    // A refresh reads again, unless somebody has a form open.
    if(cid && !board.querySelector('details[open]>form'))load();
  }
  return {scope,follow};
}
