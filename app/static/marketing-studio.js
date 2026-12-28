/* All values are rendered as text. Only a deliberate edit/save changes a working revision. */
const studioLabels = {
  research:'Nghiên cứu người mua',strategy:'Chiến lược',measurement:'Kế hoạch đo lường',copy:'Nội dung trang',seo:'SEO',
  buyer_problem:'Vấn đề của người mua',research_question:'Câu hỏi nghiên cứu',evidence:'Dữ kiện và điều kiện',
  hypothesis:'Giả thuyết cần kiểm chứng',positioning:'Định vị',channel_choice:'Kênh đề xuất',rationale:'Lý do lựa chọn',
  execution:'Cách triển khai',test_hypothesis:'Thử nghiệm',measurable_action:'Sự kiện cần đo',measurement_method:'Cách đo',
  headline:'Tiêu đề',value_proposition:'Giá trị cho người mua',benefit:'Lợi ích có căn cứ',commercial_terms:'Điều kiện thương mại',
  call_to_action:'Hành động mong muốn',page_title:'Tiêu đề SEO',meta_description:'Mô tả tìm kiếm',search_intent:'Ý định tìm kiếm',
  client_strategy:'Chiến lược giao khách',client_measurement:'Đo lường giao khách',target:'Đối tượng',decision:'Lựa chọn chiến lược',
  activation:'Triển khai trên kênh',next_decision:'Quyết định tiếp theo',conversion:'Hành động của người mua',method:'Phương pháp đo'
};
let studioHintSequence=0;
function mountMarketingStudio(host,api,path,role,afterSave,previewDirty=()=>false) {
  const add=(p,tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;p.append(e);return e;};
  const panel=add(host,'details');panel.className='marketing-studio';
  add(panel,'summary','Biên tập tài liệu Marketing');
  const body=add(panel,'div');
  const states={missing:'Thiếu nội dung',repetition:'Nội dung bị lặp, cần biên tập lại',entity_only:'Cần diễn giải ý nghĩa, hiện chỉ có tên hoặc đối tượng trong brief',placeholder:'Cần thay nội dung hướng dẫn',
    buyer_action:'Chưa khớp hành động đã giao',channel_contract:'Đối chiếu với kênh, mốc, hành động, điều kiện và quyền đã ghim',private_context:'Cần bỏ nội dung chỉ dùng nội bộ khỏi bản giao khách',missing_declaration:'Thiếu công bố hoặc điều kiện đã duyệt',relevance:'Cần liên hệ rõ hơn với sản phẩm được giao',
    contradiction:'Mâu thuẫn cần sửa',unresolved:'Cần xác minh',needs_correction:'Cần đối chiếu cách viết',reviewed:'Đã xác minh',verified:'Khớp nguồn',editorial:'Nội dung biên tập',
    payment_direction:'Đảo chiều thanh toán',payment_kind:'Biến giá bán thành khoản hoàn hoặc ưu đãi',component_scope:'Gán đặc tính của bộ phận cho cả sản phẩm',observation_status:'Trình bày giả thuyết như kết quả đã quan sát',
    missing_qualifier:'Thiếu điều kiện áp dụng',unsupported_format:'Cách trình bày chưa đối chiếu được',unsupported_assertion:'Chưa có căn cứ cho nhận định này',
    known_contradiction:'Mâu thuẫn với nguồn hoặc quy tắc đã duyệt',semantic_interpretation:'Cần người có chuyên môn xác minh ý nghĩa'};
  let view,group,draft,dirty=false,openRequest=0;
  let pin=null, refreshKit=null;
  let edition=false;
  let journeyIndex='', dismissed=new Set();
  const use=()=>body.isConnected && panel.open;
  function button(p,title,fn) {
    const b=add(p,'button',title);b.type='button';
    b.onclick=async()=>{b.disabled=true;try{await fn();}catch(e){if(use())note(e.message);}finally{b.disabled=false;}};
    return b;
  }
  function note(text){const e=body.querySelector('[role=status]');if(e)e.textContent=text;}
  function setDirty(value){
    dirty=value;host.dataset.studioDirty=String(value);
    host.dispatchEvent(new Event('studiochange'));
  }
  function install(value){
    if(view?.revision!==value.revision){journeyIndex='';dismissed.clear();}
    view=value;draft=structuredClone(view.groups);setDirty(false);
    pin=view.brand_image ?? null;
    edition=view.delivery_version;
    if(!draft[group])group=Object.keys(draft)[0];
    draw();
  }
  function draw(){
    body.replaceChildren();
    const status=add(body,'p',view.mode==='proposal'?'Bản đề xuất · chờ biên tập và lưu':('Bản làm việc · lần lưu '+view.revision));
    status.setAttribute('role','status');
    const spec=edition && edition===view.channel_edition?.version?view.channel_edition:view.customer_edition;
    const name=k=>studioLabels[k]||spec.labels[k]||k;
    const count=Object.keys(view.approvals).length;
    add(body,'p',count+'/'+Object.keys(draft).length+' phần đã được duyệt ở lần lưu '+view.revision+'.');
    if(view.strategy_handoff_available){
      mountStrategyHandoff(body,api,path+'/content-handoff',()=>dirty || previewDirty());
    }
    if(!edition){
      button(body,'Soạn bộ tài liệu giao khách',()=>{
        Object.assign(draft,structuredClone(spec.groups));edition=spec.version;setDirty(true);
        group=Object.keys(spec.fields)[0];draw();
      });
    }
    const channels=view.channel_edition;
    if(channels && edition!==channels.version){
      button(body,'Soạn bộ nội dung theo kế hoạch',()=>{
        for(const [key,fields] of Object.entries(channels.groups))if(!draft[key])draft[key]=structuredClone(fields);
        edition=channels.version;group='social';setDirty(true);draw();
      });
    }
    if(spec.plan)add(body,'p','Kế hoạch v'+spec.plan.plan_revision+' · '+spec.plan.channel_plan.join(' · ')+' · '+spec.plan.plan_digest.slice(0,12));
    refreshKit=null;
    if(view.brand_kit_available && spec.plan){
      refreshKit=mountBrandKit(body,api,path,role,add,view.brand_image,()=>pin,value=>{pin=value;setDirty(true);note('Có thay đổi chưa lưu');});
    }
    const nav=add(body,'div');nav.className='studio-nav';nav.setAttribute('aria-label','Phần tài liệu');
    for(const id of Object.keys(draft)){
      const b=button(nav,name(id),()=>{
        group=id;draw();
        const current=body.querySelector('.studio-nav [aria-pressed=true]');
        current.focus({preventScroll:true});
        current.scrollIntoView({block:'nearest',inline:'center'});
      });
      if(id!==group)b.className='secondary';
      b.setAttribute('aria-pressed',String(id===group));
    }
    const layout=add(body,'div');layout.className='studio-layout';
    const edit=add(layout,'section');edit.setAttribute('aria-label',name(group));
    add(edit,'h4',name(group));
    const journeys=['social','ad','creative_brief','calendar'].includes(group)?null:view.buyer_journeys;
    if(journeys?.eligible.length){
      const selector=add(edit,'label','Ngành và loại sản phẩm áp dụng cho đề xuất');
      const choose=add(selector,'select');choose.add(new Option('Chọn sau khi đối chiếu brief',''));
      journeys.eligible.forEach((v,i)=>choose.add(new Option(v.industry+' · '+v.product_type+' · '+v.unit,String(i))));
      choose.add(new Option('Ngành hoặc loại sản phẩm khác','other'));
      choose.value=journeyIndex;choose.onchange=()=>{journeyIndex=choose.value;draw();};
      if(journeyIndex==='other')add(edit,'small','Dùng quy trình chung cho tổ hợp này. Có thể bổ sung thông tin từ brief trước khi chọn lại.');
    }else if(journeys){
      add(edit,'small','Dùng quy trình chung. Xác nhận ngành, loại sản phẩm, kênh và đơn vị bán trước khi chọn playbook chuyên ngành.');
    }
    if(edition)add(edit,'p',Object.hasOwn(spec.fields,group)?'Thuộc bộ tài liệu giao khách.':'Chỉ dành cho đội ngũ nội bộ.');
    if(['admin','owner'].includes(role) && ['copy','creative_brief'].includes(group) && view.channel_edition?.plan){
      mountProductionStudio(edit,api,path,view,group==='copy'?'landing':'creative',()=>dirty);
    }
    const pending=view.findings.filter(i=>i.field.startsWith('studio.') && !['verified','reviewed','editorial'].includes(i.outcome));
    const problems=new Map();
    for(const i of view.quality_issues)problems.set(i.group+'.'+i.field,states[i.reason]||'Cần sửa nội dung');
    for(const i of pending)problems.set(i.field.slice(7),states[i.diagnostic]||states[i.outcome]||'Cần xác minh');
    // An unresolved interpretation can be cleared in the independent evidence panel without saving again.
    const mandatory=new Set(view.quality_issues.map(i=>i.group+'.'+i.field));
    for(const i of pending)if(['contradiction','needs_correction'].includes(i.outcome))mandatory.add(i.field.slice(7));
    const blockers=[...problems].filter(([field])=>field.startsWith(group+'.') && mandatory.has(field));
    const state=add(edit,'p',view.approvals[group]?'Đã duyệt phần này':blockers.length?'Cần sửa trước khi duyệt':'Chờ duyệt độc lập');
    if(blockers.length){
      const warning=add(edit,'div');warning.className='studio-blockers';
      add(warning,'strong',(view.mode==='saved'?'Bản đã lưu':'Bản đề xuất')+' · '+blockers.length+' trường cần kiểm tra');
      for(const [field,reason] of blockers){
        const key=field.split('.')[1];
        button(warning,name(key)+' · '+reason,()=>editField(key)).className='secondary';
      }
      add(warning,'small','Chọn trường để đối chiếu với nguồn. Sau khi sửa, lưu lại để kiểm tra.');
    }
    state.className='studio-decision';state.dataset.signed=String(Boolean(view.approvals[group]));
    let refreshSample=()=>{};
    if(['ad','creative_brief'].includes(group)){
      const sample=add(edit,'section');sample.className='studio-channel-sample';
      const creative=group==='creative_brief';
      add(sample,'h5',creative?'Bản phác thảo sản xuất':'Bản xem thử lời quảng cáo');
      const fields=creative?['concept','image_spec','video_spec','provenance']:['headlines','description','buyer_action'];
      const lines=fields.map(key=>{
        const item=add(sample,'div');
        if(creative)add(item,'small',name(key));
        return [key,add(item,key==='headlines'?'strong':'p')];
      });
      refreshSample=()=>{for(const [key,line] of lines)line.textContent=draft[group][key];};
      refreshSample();
    }
    for(const [key,value] of Object.entries(draft[group])){
      const label=add(edit,'label',name(key));
      const input=add(label,'textarea');input.value=value;input.rows=key==='commercial_terms'||key==='evidence'?4:2;
      input.maxLength=['commercial_terms','evidence'].includes(key)?30000:5000;
      input.dataset.field=key;
      input.oninput=()=>{draft[group][key]=input.value;refreshSample();setDirty(true);note('Có thay đổi chưa lưu · QA áp dụng cho bản đã lưu.');};
      const issues=view.quality_issues.filter(i=>i.group===group && i.field===key).map(i=>states[i.reason]);
      const evidence=view.findings.filter(i=>i.field==='studio.'+group+'.'+key);
      const ids=[];
      for(const item of new Set([...issues,...evidence.map(i=>states[i.outcome==='reviewed'?'reviewed':i.diagnostic]||states[i.outcome])])){
        if(!item)continue;
        const finding=add(edit,'small',item);finding.id='studio-finding-'+(++studioHintSequence);ids.push(finding.id);
      }
      if(ids.length)input.setAttribute('aria-describedby',ids.join(' '));
      const sourceHandles=[...new Set(evidence.flatMap(i=>i.handles||[]))];
      const refs=view.references.filter(r=>sourceHandles.includes(r.handle));
      if(refs.length){
        const refsPanel=add(edit,'details');add(refsPanel,'summary','Nguồn của trường này ('+refs.length+')');
        for(const ref of refs){add(refsPanel,'strong',ref.handle);add(refsPanel,'p',ref.text);}
      }
      const suggestion=view.suggestions[group]?.[key];
      const selected=journeys?.eligible[journeyIndex], field=group+'.'+key, offer=selected?.fields[field];
      if(offer && offer.text!==value && !dismissed.has(journeyIndex+field)){
        const box=add(edit,'details');add(box,'summary','So sánh đề xuất theo hành trình mua');
        add(box,'strong','Nội dung hiện tại');const original=add(box,'p',input.value);
        box.ontoggle=()=>{if(box.open)original.textContent=input.value;};
        add(box,'strong',offer.kind==='hypothesis'?'Giả thuyết đề xuất':'Đề xuất biên tập');
        add(box,'p',offer.text);add(box,'p',selected.reason);
        add(box,'small',journeys.version+' · '+journeys.channel+' · '+selected.unit);
        for(const ref of view.references.filter(r=>journeys.source_handles.includes(r.handle)))add(box,'p',ref.handle+' · '+ref.text);
        button(box,'Dùng và biên tập',()=>{input.value=offer.text;input.dispatchEvent(new Event('input'));box.open=false;input.focus();});
        button(box,'Bỏ qua đề xuất',()=>{dismissed.add(journeyIndex+field);box.remove();input.focus();});
      }
      const segments=(view.segment_suggestions||[]).filter(s=>s.field==='studio.'+field);
      for(const s of segments){
        if(dismissed.has(s.finding))continue;
        const box=add(edit,'details');add(box,'summary',states[s.reason]||'Sửa câu theo căn cứ');
        add(box,'strong','Câu trong bản đã lưu');add(box,'p',s.original);
        add(box,'strong','Căn cứ '+(s.handles.join(', ')||'từ giả thuyết đã ghim'));add(box,'p',s.evidence);
        if(s.includes_brief_context)add(box,'p','Đề xuất giữ đủ điều kiện và thêm mô tả từ brief để tránh lặp nguyên phần lợi ích. Bạn có thể sửa trước khi lưu.');
        const label=add(box,'label','Câu thay thế có thể biên tập');const replacement=add(label,'textarea');replacement.value=s.proposed;
        if(s.includes_brief_context)replacement.rows=5;
        button(box,'Thay câu này',()=>{
          // Evidence offsets are Unicode code points. Re-anchor only a unique,
          // unchanged sentence if an earlier edit moved it within this draft.
          const saved=view.groups[group][key], points=Array.from(saved);
          if(s.includes_brief_context && input.value!==saved)throw new Error('Mô tả đã thay đổi. Lưu và kiểm tra lại trước khi thay cả mô tả.');
          if(points.slice(s.start,s.end).join('')!==s.original)throw new Error('Tải lại bản đã lưu để đối chiếu câu.');
          const start=input.value===saved?points.slice(0,s.start).join('').length:input.value.indexOf(s.original);
          if(start<0 || (input.value!==saved && start!==input.value.lastIndexOf(s.original)))throw new Error('Câu đã thay đổi hoặc lặp lại. Lưu và kiểm tra QA lại.');
          if(input.value!==saved && (saved.indexOf(s.original)!==saved.lastIndexOf(s.original) ||
             (input.value.slice(0,start)!==points.slice(0,s.start).join('') &&
              input.value.slice(start+s.original.length)!==points.slice(s.end).join(''))))throw new Error('Ngữ cảnh đã đổi. Lưu và kiểm tra QA lại.');
          input.setRangeText(replacement.value,start,start+s.original.length,'end');
          input.dispatchEvent(new Event('input'));dismissed.add(s.finding);box.remove();input.focus();
        });
        button(box,'Bỏ qua câu đề xuất',()=>{dismissed.add(s.finding);box.remove();input.focus();});
      }
      if(!segments.length && suggestion && suggestion!==value){
        const proposal=add(edit,'details');add(proposal,'summary','Xem đề xuất từ brief đã ghim');
        add(proposal,'p',suggestion);
        button(proposal,'Dùng đề xuất cho trường này',()=>{
          input.value=suggestion;input.dispatchEvent(new Event('input'));proposal.open=false;input.focus();
        });
      }
    }
    const side=add(layout,'aside');side.setAttribute('aria-label','Nguồn được duyệt');add(side,'h4','Nguồn được duyệt');
    for(const src of view.references){add(side,'strong',src.handle);add(side,'p',src.text);}
    const qa=add(side,'details');add(qa,'summary','QA của bản đã lưu');
    if(!problems.size)add(qa,'p',view.mode==='saved'?'Chưa có trường cần sửa trong kết quả hiện tại.':'Lưu nội dung để kiểm tra bằng chứng.');
    for(const [field,reason] of problems){
      const [g,k]=field.split('.');
      button(qa,name(g)+' · '+name(k)+' — '+reason,()=>{group=g;draw();editField(k);});
    }
    function editField(key){const e=Array.from(body.querySelectorAll('textarea')).find(x=>x.dataset.field===key);if(e)e.focus();}
    const publicView=add(side,'details');add(publicView,'summary','Bản xem trước dành cho khách');
    if(edition){
      const title=add(publicView,'h5');const content=add(publicView,'div');content.className='studio-edition-preview';
      const updatePreview=()=>{
        title.textContent=draft.copy?.headline||spec.title;
        content.replaceChildren();
        for(const [g,fields] of Object.entries(spec.fields)){
          const section=add(content,'section');add(section,'h6',spec.labels[g]);
          const list=add(section,'dl');
          for(const k of fields){add(list,'dt',spec.labels[k]);add(list,'dd',draft[g][k]||'—');}
        }
      };
      publicView.ontoggle=updatePreview;edit.addEventListener('input',updatePreview);updatePreview();
    }else{add(publicView,'h5',view.preview.title);add(publicView,'p',view.preview.body);}
    const history=add(side,'details');add(history,'summary','Lịch sử tài liệu ('+view.history.length+')');
    for(const entry of view.history){const row=add(history,'details');add(row,'summary','Lần lưu '+entry.revision);
      const previous=view.history.find(item=>item.revision<entry.revision);
      for(const [key,value] of Object.entries(entry.groups[group]||{})){
        add(row,'strong',name(key));const before=previous?.groups[group]?.[key];
        if(before!==undefined && before!==value){add(row,'small','Trước đó');add(row,'del',before);add(row,'small','Ở lần lưu này');}
        add(row,'p',value);
      }}
    const trace=add(side,'details');add(trace,'summary','Thông tin kiểm toán');add(trace,'p',view.version);add(trace,'code',view.asset_digests[group]);
    button(edit,'Lưu bản biên tập',async()=>{
      let v;
      body.inert=true;
      try{
        v=await api(path,'PATCH',{expected_revision:view.revision,groups:draft,...(edition?{delivery_version:spec.version}:{}),
          ...(spec.plan?{expected_plan_digest:spec.plan.plan_digest}:{}),
          ...(pin!==null || view.brand_image?{brand_image:pin}:{})});
      }catch(e){
        if(use() && refreshKit)await refreshKit();
        throw e;
      }finally{body.inert=false;}
      if(use()){install(v);if(afterSave)afterSave(v);}
    });
    if(['admin','owner'].includes(role) && view.status==='submitted' && !view.approvals[group]){
      if(view.requires_other_reviewer){
        add(edit,'p','Cần người duyệt độc lập khác với người tạo, người giao việc nội bộ và người sửa bản này.');
      }else{
        const rationale=add(edit,'label','Nhận xét về chất lượng và mức phù hợp');const reason=add(rationale,'textarea');reason.maxLength=500;
        const approve=button(edit,'Duyệt riêng phần '+name(group),async()=>{
          if(dirty)throw new Error('Hãy lưu các thay đổi trước khi duyệt.');
          body.inert=true;
          try{
            const v=await api(path+'/approvals','POST',{expected_revision:view.revision,expected_asset_digest:view.asset_digests[group],group,note:reason.value});
            if(use())install(v);
          }catch(e){
            if(use() && refreshKit)await refreshKit();
            throw e;
          }finally{body.inert=false;}
        });
        approve.disabled=blockers.length>0;
      }
    }
    if(dirty)note('Có thay đổi chưa lưu');
  }
  panel.addEventListener('toggle',async()=>{
    const ticket=++openRequest;
    if(!panel.open)return;
    if(view){if(refreshKit)await refreshKit();return;}
    body.textContent='Đang tải tài liệu…';
    try{const v=await api(path);if(use() && openRequest===ticket)install(v);}
    catch(e){if(use() && openRequest===ticket)body.textContent=e.message;}
  });
}

// Only the grant digest travels with edits. Refreshing a grant must never replace unsaved copy.
function mountBrandKit(host,api,path,role,add,saved,selected,select){
  const root=add(host,'section');
  root.className='brand-kit';
  root.setAttribute('aria-label','Quyền dùng ảnh Brand Kit');
  const box=add(root,'div'), info=add(box,'div'), actions=add(box,'div');
  const notice=add(info,'p');
  notice.setAttribute('role','status');
  const admin=['owner','admin'].includes(role);
  const names={lagoon:'Vòm xanh',orchid:'Nếp tím'};
  const endpoint=path+'/brand-kit';
  let attempt=0;

  function action(label,run){
    const button=add(actions,'button',label);
    button.type='button';
    button.onclick=async()=>{
      button.disabled=true;
      try{await run();}
      catch(e){
        if(root.isConnected){await refresh();notice.textContent=e.message;}
      }finally{button.disabled=false;}
    };
    return button;
  }
  function render(data){
    root.querySelector('img')?.remove();
    info.replaceChildren();
    actions.replaceChildren();
    const pin=selected();
    const attached=pin && data?.state==='approved' && data.digest===pin && data.preview;
    const invalid=pin && !attached;
    const kit=data?.kit;
    if(saved && !(data?.state==='approved' && data.digest===saved && data.preview)){
      for(const preview of host.querySelectorAll('.production-studio[data-kind="creative"]')){
        preview.replaceChildren();
        add(preview,'summary','Minh họa tạm ẩn · kiểm tra quyền ảnh rồi mở lại phần sáng tạo');
      }
    }
    root.dataset.state=invalid?'blocked':data?.state || 'unknown';
    const heading=add(info,'h5','Brand Kit');
    if(kit)add(heading,'span',names[kit.design]+' · v'+data.revision);
    info.append(notice);
    if(!data)notice.textContent='Chưa kiểm tra được quyền ảnh. Hãy thử lại trước khi lưu.';
    else if(invalid)notice.textContent='Quyền dùng ảnh đã bị rút hoặc thay đổi. Nội dung bạn nhập vẫn còn. Gỡ ảnh cũ rồi lưu lại.';
    else if(attached)notice.textContent='Đã gắn ảnh được duyệt · Chỉ dùng trong Studio thử nghiệm.';
    else notice.textContent=({empty:'Chưa có ảnh. Bạn vẫn có thể lưu phần chữ.',
      proposed:'Chờ quản trị viên khác kiểm tra và duyệt ảnh.',
      approved:data.preview?'Ảnh đã được duyệt, chưa gắn vào bản nháp.':'Không thể xác nhận ảnh. Cần duyệt lại.',
      withdrawn:'Quyền dùng ảnh đã bị rút. Có thể tiếp tục soạn phần chữ.'})[data.state];
    if(kit && !invalid && data.state!=='withdrawn'){
      add(info,'small','Hướng dẫn v'+kit.guidelines.revision+' · SHA-256 ảnh '+kit.image_sha256.slice(0,12));
      if(data.preview){
        const image=add(root,'img');
        image.alt='Minh họa hình học · '+names[kit.design];
        image.src='data:image/png;base64,'+data.preview;
      }
    }
    action('Kiểm tra quyền ảnh',refresh);
    if(pin)action('Gỡ ảnh khỏi bản nháp',()=>{select(null);render(data);});
    if(!data)return;
    if(data.state==='approved' && data.preview && !pin){
      action('Gắn ảnh vào bản nháp',()=>{select(data.digest);render(data);});
    }
    if(!admin)return;
    async function change(kind,design){
      await api(endpoint,'POST',{key:crypto.randomUUID(),action:kind,expected_revision:data.revision,
        ...(design?{design}:{expected_digest:data.digest})});
      await refresh();
    }
    if(['empty','withdrawn'].includes(data.state)){
      const pick=add(actions,'select');
      pick.setAttribute('aria-label','Minh họa cho Brand Kit');
      for(const [value,label] of Object.entries(names))pick.add(new Option(label,value));
      action('Đề xuất ảnh',()=>change('propose',pick.value));
    }else{
      if(!invalid && data.can_approve)action('Duyệt ảnh',()=>change('approve'));
      action('Rút quyền ảnh',async()=>{
        if(window.confirm('Dừng dùng ảnh này trong tài liệu và các bản sản xuất liên quan?'))await change('withdraw');
      });
    }
  }
  async function refresh(){
    const id=++attempt;
    let data;
    try{data=await api(endpoint);}catch{data=null;}
    if(id===attempt && root.isConnected)render(data);
  }
  notice.textContent='Đang kiểm tra quyền ảnh…';
  refresh();
  return refresh;
}
