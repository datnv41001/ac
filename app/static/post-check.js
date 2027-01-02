/* «Kiểm trước khi đăng» inside an open card of the post board (C5). The server works everything out at each reading, so this only shows it:
   what differs from the approved records, the rules of the platform, the questions for a person and the reasons of an administrator.
   A reading that fails never leaves an older answer standing. Every text is written with textContent. */
function createPostCheck(api) {
  const TOPICS={length:'Độ dài chữ',length_utf16:'Độ dài chữ',title:'Độ dài tên bài',hashtags:'Số thẻ #',mentions:'Số lần nhắc @',image:'Hình',
    ad_label:'Nhãn quảng cáo',ai_label:'Nhãn AI',ai_review:'Bài làm bằng AI',wording:'Từ ngữ'};
  const ANSWERS={met:'Đã đúng',not_applicable:'Không áp dụng',not_met:'Chưa đúng'};
  const CHIPS={held:'Giữ bài',ask:'Cần xem',match:'Khớp',met:'Đạt',not_applicable:'Không áp dụng',not_met:'Giữ bài',reread:'Cần đọc lại',passed:'Đã cho qua'};
  const SAYS={
    price_ok:f=>'giá «'+f.post+'» khớp hồ sơ: '+f.record+'.',
    unit_unstated:f=>'giá «'+f.post+'» khớp, nhưng bài không ghi đơn vị. Hồ sơ: '+f.record+'.',
    unit_unsure:f=>'giá «'+f.post+'» dùng đơn vị khác tên trong hồ sơ: '+f.record+'. Hai đơn vị có là một không?',
    price_differs:f=>'bài ghi «'+f.post+'», hồ sơ ghi «'+f.record+'». Sửa bài hoặc sửa hồ sơ.',
    unit_differs:f=>'sai đơn vị. Bài ghi «'+f.post+'», hồ sơ ghi «'+f.record+'». Sửa bài hoặc sửa hồ sơ.',
    price_expired:f=>'giá «'+f.post+'» hết hạn trước giờ đăng. Hồ sơ: '+f.record+'.',
    price_without_source:f=>'giá «'+f.post+'» chưa có nguồn. Thêm vào hồ sơ công khai rồi duyệt, hoặc bỏ giá này.',
    record_not_public:f=>'giá «'+f.post+'» chỉ có trong hồ sơ nội bộ: '+f.record+'. Cần một hồ sơ công khai đã duyệt.',
    record_lapsed:f=>'hồ sơ của giá «'+f.post+'» dựa trên phần không còn hiệu lực. Duyệt lại phần đó hoặc bỏ giá.',
    record_hidden:f=>'hồ sơ của giá «'+f.post+'» dựa trên phần bạn không được xem. Nhờ quản trị viên mở bài này.',
    goods_unnamed:f=>'giá «'+f.post+'» có trong hồ sơ của hàng này, nhưng bài không nêu tên hàng. Có đúng hàng không?',
    maybe_price:f=>'«'+f.post+'» có phải giá không? Máy không đọc chắc được.',
    day_ok:f=>'ngày «'+f.post+'» khớp hạn của ưu đãi trong hồ sơ.',
    day_differs:f=>'bài ghi hạn «'+f.post+'», hồ sơ ghi «'+f.record+'». Sửa bài hoặc sửa hồ sơ.',
    day_passed:f=>'ngày «'+f.post+'» đã qua khi bài đăng.'+(f.record ? ' Hạn trong hồ sơ: '+f.record+'.' : ''),
    day_without_record:f=>'ngày «'+f.post+'» chưa có ưu đãi nào trong hồ sơ để so.',
    promotion_ok:f=>'ưu đãi trong hồ sơ còn hạn, '+f.record+'.',
    promotion_over:f=>'bài nói «'+f.post+'», ưu đãi trong hồ sơ đã '+f.record+'. Sửa bài hoặc sửa hồ sơ.',
    promotion_without_record:f=>'bài nói «'+f.post+'», hồ sơ chưa có ưu đãi nào ghi ngày hết.',
    promotion_amount:f=>'máy không so được mức «'+f.post+'». Người duyệt xem lại.',
    stock_ok:f=>'«'+f.post+'» khớp hồ sơ.',
    stock_differs:f=>'bài ghi «'+f.post+'», hồ sơ ghi «'+f.record+'». Sửa bài hoặc sửa hồ sơ.',
    stock_partly:f=>'bài ghi «'+f.post+'», hồ sơ khác nhau theo nơi bán: '+f.record+'.',
    stock_without_record:f=>'«'+f.post+'» chưa có hồ sơ tình trạng hàng còn hiệu lực để so.',
    stock_out_unsaid:f=>'hồ sơ ghi «'+f.record+'», bài không nhắc tới.'};
  const said=[['changed since','Bài vừa đổi, hãy đọc lại kết quả mới rồi trả lời.'],['holds this post','Lời nhắc này không còn giữ bài.'],['not one of this post','Câu hỏi này không thuộc kênh của bài.']];
  const problem=e=>said.find(([part])=>e.message.includes(part))?.[1] || ([401,403,404].includes(e.status) ? 'Không làm được: bài không còn hoặc bạn không có quyền này.' : 'Không làm được: '+e.message);
  const add=(parent,tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;parent.append(n);return n;};
  const chip=(parent,state)=>{const n=add(parent,'span',CHIPS[state] || state,'state-chip');if(['held','not_met','ask','reread','Bị giữ'].includes(state))n.dataset.tone='attention';return n;};
  const day=value=>value.split('-').reverse().join('/'), count=value=>value.toLocaleString('vi-VN');
  const stamp=value=>new Date(value).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'});
  let turn=0;

  /* `place` is the address of the card; the same box keeps what a person chose or typed while the text stays the same. */
  async function show(box,place,role,message='') {
    const mine=++turn, writes=['editor','admin','owner'].includes(role), approves=['admin','owner'].includes(role);
    let view=null;
    try {
      [view]=await Promise.all([api(place+'/check'),amcStaff.ready()]);
    } catch(e){message=problem(e);}
    if(mine!==turn || !box.isConnected)return;
    const kept=new Map(), same=view && box.dataset.digest===view.digest, held=box.contains(document.activeElement) ? document.activeElement.name : null;
    if(same)for(const el of box.querySelectorAll('select,textarea'))if(el.value!==el.dataset.before)kept.set(el.name,el.value);
    const inside=box.contains(document.activeElement), wasOpen=same && box.querySelector('.post-check-rules')?.open;
    box.replaceChildren();
    if(view)box.dataset.digest=view.digest;else delete box.dataset.digest;
    const head=add(box,'div',null,'post-check-head'), title=add(head,'h4','Kiểm trước khi đăng');
    title.tabIndex=-1;
    if(!view)chip(head,'Chưa kiểm');
    else {
      if(view.held)chip(head,'Bị giữ');
      if(!view.checked)chip(head,'Chưa kiểm');
      else if(!view.held)chip(head,view.open ? 'Còn '+view.open+' điều cần xem' : 'Không thấy vướng');
    }
    add(box,'p','Đây là lời nhắc, không phải kết luận pháp lý. Máy so lại bài với hồ sơ và luật mỗi lần mở thẻ.');
    const notice=add(box,'p',null,'post-check-notice');
    notice.setAttribute('role','status');
    if(view){
      if(view.checked)add(box,'p',amcStaff.author(view.checked.by)+' trả lời gần nhất lúc '+stamp(view.checked.at)+'.');
      if(view.held)add(box,'p','Bài bị giữ nên chưa lên giờ được. Chỗ lệch với hồ sơ phải sửa mới gỡ.','post-alert');
      drawRecords(box,view);drawLabels(box,view);
      drawRules(box,view,writes,wasOpen,send);drawPasses(box,view,approves,send);
      for(const el of box.querySelectorAll('select,textarea')){el.dataset.before=el.value;if(kept.has(el.name))el.value=kept.get(el.name);}
    }
    notice.textContent=message;
    if(inside)([...box.querySelectorAll('select,textarea')].find(el=>el.name===held) || title).focus();

    async function send(part,body,done) {
      for(const b of box.querySelectorAll('button'))b.disabled=true;
      let text=done;
      try {
        await api(place+part,'POST',{key:crypto.randomUUID(),digest:view.digest,...body});
        for(const el of box.querySelectorAll('select,textarea'))if(el.dataset.part===part)el.dataset.before=el.value;
      } catch(e){text=problem(e);}
      if(!box.isConnected || mine!==turn)return;
      title.focus();
      await show(box,place,role,text);
    }
  }
  function drawRecords(box,view) {
    add(box,'h5','So với hồ sơ đã duyệt');
    if(!view.records.length){add(box,'p','Máy không thấy giá, hạn ưu đãi hay tình trạng hàng trong bài.');return;}
    const list=add(box,'ul',null,'post-check-list');
    for(const f of view.records){
      const row=add(list,'li');
      chip(row,f.state);
      const text=SAYS[f.issue](f);
      add(row,'span',f.item ? f.item+': '+text : text[0].toUpperCase()+text.slice(1));
    }
  }
  function drawLabels(box,view) {
    add(box,'h5','Lời báo trong chữ bài');
    const list=add(box,'ul',null,'post-check-list'), {advertising,ai_named}=view.labels;
    const ad=add(list,'li');
    add(ad,'span',advertising.text);
    const why=add(ad,'details');add(why,'summary','Căn cứ của lời báo quảng cáo');add(why,'p',advertising.basis);
    add(add(list,'li'),'span',ai_named ? 'Máy thấy lời báo AI trong chữ. Lời đó có đúng với hình, tiếng của bài không?' : 'Máy không thấy lời báo AI trong chữ, và không biết hình hay tiếng có làm bằng AI không.');
  }
  function drawRules(box,view,writes,wasOpen,send) {
    const all=add(box,'details',null,'post-check-rules'), todo=view.rules.filter(r=>['ask','reread','not_met'].includes(r.state)).length;
    all.open=wasOpen || view.rules.some(r=>r.state==='not_met');
    add(all,'summary','Luật của nền tảng ('+view.rules.length+')'+(todo ? ', cần xem '+todo : ''));
    const form=add(all,writes ? 'form' : 'div'), list=add(form,'ul',null,'post-check-list');
    for(const r of view.rules){
      const row=add(list,'li');
      chip(row,r.state);
      if(r.reread && r.state!=='reread')chip(row,'reread');
      const text=add(row,'span');
      add(text,'strong',TOPICS[r.topic]+'. ');text.append(r.idea+(r.by_machine ? ' Bài có '+count(r.measured)+'.' : r.topic==='image' ? ' Thẻ chưa giữ hình nên máy không đo được.' : ''));
      if(r.answer && !r.by_machine)add(row,'span',amcStaff.author(r.answer.by)+': '+ANSWERS[r.answer.answer]+'.');
      if(r.pass)add(row,'span',amcStaff.author(r.pass.by)+' cho qua lúc '+stamp(r.pass.at)+': '+r.pass.reason);
      if(writes && !r.by_machine){
        const pick=add(add(row,'label','Trả lời về '+TOPICS[r.topic]),'select');
        pick.name=r.id;pick.dataset.part='/checks';
        pick.add(new Option('Chưa trả lời',''));
        for(const [id,name] of Object.entries(ANSWERS))pick.add(new Option(name,id));
        pick.value=r.answer?.answer || '';
      }
      const source=add(row,'details'), head=add(source,'summary','Nguồn, đọc ngày '+day(r.read_on)+(r.reread ? ', đã quá ngày đọc lại' : ''));
      head.setAttribute('aria-label',head.textContent+': '+TOPICS[r.topic]);
      add(source,'q',r.quote);
      const link=add(add(source,'p'),'a','Mở trang gốc');
      link.href=r.url;link.target='_blank';link.rel='noopener noreferrer';
      add(source,'p','Phải đọc lại trước ngày '+day(r.reread_on)+'.');
    }
    if(!writes)return;
    add(form,'button','Lưu câu trả lời','secondary').type='submit';
    form.onsubmit=event=>{
      event.preventDefault();
      const answers=Object.fromEntries([...form.querySelectorAll('select')].filter(el=>el.value).map(el=>[el.name,el.value]));
      if(!Object.keys(answers).length){box.querySelector('.post-check-notice').textContent='Chọn ít nhất một câu trả lời.';form.querySelector('select')?.focus();return;}
      send('/checks',{answers},'Đã lưu câu trả lời.');
    };
  }
  function drawPasses(box,view,approves,send) {
    const broken=view.rules.filter(r=>r.state==='not_met');
    if(!broken.length)return;
    if(!approves){add(box,'p','Lời nhắc của nền tảng: sửa bài, hoặc nhờ quản trị viên cho qua kèm lý do.');return;}
    for(const r of broken){
      const form=add(box,'form'), why=add(add(form,'label','Lý do cho qua: '+TOPICS[r.topic]),'textarea');
      Object.assign(why,{name:'pass-'+r.id,rows:2,maxLength:400,required:true});why.dataset.part='/check-passes';
      const go=add(form,'button','Cho qua','secondary');
      go.type='submit';go.setAttribute('aria-label','Cho qua: '+TOPICS[r.topic]);
      form.onsubmit=event=>{event.preventDefault();send('/check-passes',{rule:r.id,reason:why.value},'Đã cho qua lời nhắc «'+TOPICS[r.topic]+'».');};
    }
  }
  return {show};
}
