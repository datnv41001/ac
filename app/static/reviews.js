/* This panel receives an authenticated API function from app.js. Keep bearer tokens in memory. */
function createReviewPanel(root, api, notify, attachPoints) {
  let context = null;
  let generation = 0;
  let reload = null;
  const labels = {
    pending:'Chờ khách duyệt', expired:'Đã hết hạn', approved:'Khách đã duyệt', rejected:'Khách từ chối',
    cancelled:'Đã hủy', superseded:'Đã có bản mới', changes_requested:'Khách yêu cầu sửa', comment:'Bình luận',
    draft:'Bản nháp', submitted:'Chờ QA', shared:'Đã bàn giao'
  };
  function el(tag, value, parent) {
    const n = document.createElement(tag);
    if (value !== null) n.textContent = value;
    if (parent) parent.append(n);
    return n;
  }
  function button(parent, label, action) {
    const b = el('button',label,parent);
    b.type = 'button';
    b.addEventListener('click',async () => {
      b.disabled = true;
      try { await action(); } catch (error) { notify(error.message, true); }
      finally { b.disabled = false; }
    });
    return b;
  }
  function field(parent, label, tag, value='') {
    const control = el(tag,null,el('label',label,parent));
    control.value = value;
    return control;
  }
  const url = (ctx,path) => '/api/tenants/'+encodeURIComponent(ctx.tenant)+'/'+path;
  const write = (ctx,path,method,body) => api(url(ctx,path),method,body);
  function setContext(next) {
    generation++;
    context = next;
    root.replaceChildren();
  }
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden) root.querySelectorAll('[data-claim-evidence]').forEach(panel=>{
      panel.open=false;
      panel.querySelector('[data-private-evidence]').replaceChildren();
    });
  });
  function claimDesk(parent, ctx, path, doc, dirty) {
    const panel=el('details',null,parent);
    panel.dataset.claimEvidence='';
    el('summary','Đối chiếu nội dung với bằng chứng',panel);
    const area=el('div',null,panel);
    area.dataset.privateEvidence='';
    const outcomes={verified:'Khớp công bố đã duyệt',editorial:'Nội dung biên tập',reviewed:'Chuyên gia đã xác minh',
      unresolved:'Cần chuyên gia xác minh',contradiction:'Cần sửa nội dung',needs_correction:'Cần đối chiếu định dạng'};
    const reasons={missing_qualifier:'Thiếu điều kiện áp dụng.',geography:'Địa bàn vượt phạm vi đã duyệt.',
      commercial_terms:'Đối chiếu lại số liệu, đơn vị và toàn bộ điều kiện.',channel:'Kênh khác phạm vi được phép.',
      wrong_handle:'Nguồn trích dẫn khác nguồn của câu.',unknown_handle:'Mã nguồn không có trong bản đã ghim.',
      prohibited:'Có nội dung bị cấm công bố.',product_identity:'Đối chiếu SKU và biến thể.',unsupported:'Nguồn chưa chứng minh nhận định này.',
      unsupported_format:'Chưa đối chiếu được cách viết với dữ kiện đã duyệt. Hãy dùng cách trình bày trong nguồn.',
      ambiguous_evidence:'Có nhiều nguồn phù hợp; cần xác định nguồn.',statement_limit:'Chia ngắn tài sản để có thể kiểm từng nhận định.'};
    let request=0;
    const visible=()=>panel.open && area.isConnected && context===ctx && !dirty() && !document.hidden;
    async function show() {
      const ticket=++request;
      area.replaceChildren();
      if(!visible()) return;
      el('p','Đang tải bằng chứng của lần lưu này…',area);
      try {
        const report=await api(url(ctx,path+'/content-evidence'));
        if(ticket!==request || !visible()) return;
        area.replaceChildren();
        if(report.qa_revision!==doc.qa_revision || report.content_digest!==doc.qa_evidence.content_digest){
          el('p','Bản làm việc đã thay đổi. Hãy tải lại trước khi quyết định.',area);return;
        }
        el('p','Lần lưu '+report.qa_revision+' · '+report.scope.product+' · '+report.scope.region+' · '+report.scope.channel,area);
        const records=report.statements.filter(s=>s.outcome!=='editorial' || s.reason==='signed_research_instruction');
        if(!records.length) el('p','Bản này chỉ có nội dung biên tập.',area);
        for(const row of records){
          const group=el('article',null,area);group.className='claim-comparison';
          const copy=el('div',null,group), proof=el('div',null,group);
          el('h5',row.instruction_review_available?'Chờ phân loại hướng dẫn':outcomes[row.outcome],copy);
          el('blockquote',row.text,copy);
          const key=row.field.split('.')[2];
          const fieldName=row.field.startsWith('studio.')?(studioLabels[key]||report.field_labels?.[key]||key):(row.field==='title'?'Tiêu đề':'Nội dung');
          el('small',fieldName+' · ký tự '+(row.start+1)+'–'+row.end,copy);
          if(!row.instruction_review_available && reasons[row.reason])el('p',reasons[row.reason],copy);
          if(row.reason==='signed_research_instruction'){
            el('p','Đã phân loại cho kế hoạch nghiên cứu nội bộ.',proof);
            continue;
          }
          if(row.instruction_review_available && doc.status==='submitted'){
            el('h5','Hướng dẫn nghiên cứu nội bộ',proof);
            el('p','Quyết định chỉ áp dụng cho câu này ở lần lưu hiện tại. Việc phỏng vấn và bàn giao cần được duyệt riêng.',proof);
            const mandates=report.qualifications.filter(q=>q.category==='unclassified');
            if(!mandates.length){el('p','Cần người có ủy quyền phù hợp.',proof);continue;}
            const mandate=field(proof,'Ủy quyền phân loại','select');
            for(const q of mandates)mandate.add(new Option('Đối chiếu nội dung · '+q.id.slice(0,8),q.id));
            const reason=field(proof,'Lý do phân loại','textarea');
            reason.maxLength=500;
            button(proof,'Xác nhận hướng dẫn nội bộ',async()=>{
              if(!visible() || reason.value.trim().length<10)throw new Error('Ghi lý do bằng ít nhất 10 ký tự.');
              await write(ctx,path+'/content-evidence/research-instructions','POST',{statement_id:row.id,
                qualification_revision:mandate.value,reason:reason.value.trim(),expected_content_digest:report.content_digest,
                expected_qa_revision:report.qa_revision});
              if(visible())await show();
            });
            continue;
          }
          el('h5','Bằng chứng đã ghim',proof);
          if(!row.sources?.length)el('p',row.handles.length?row.handles.join(', '):'Chưa xác định được nguồn hỗ trợ.',proof);
          for(const source of row.sources || []){
            el('p',source.handle+' · '+source.statement,proof);
            for(const qualifier of source.qualifiers)el('p',qualifier,proof);
            el('p',source.document+' · '+source.locator,proof);
            const trace=el('details',null,proof);el('summary','Mã đối chiếu nguồn',trace);el('small','SHA-256 '+source.source_digest,trace);
          }
          if(row.outcome==='unresolved' && report.references && doc.status==='submitted'){
            const mandates=report.qualifications.filter(q=>q.category===row.claim_type);
            if(!mandates.length){el('p','Cần người có ủy quyền nghiệp vụ phù hợp, hoặc biên tập lại câu.',proof);continue;}
            const select=field(proof,'Nguồn chứng minh nhận định','select');
            select.add(new Option('Chọn nguồn',''));
            for(const [id,ref] of Object.entries(report.references))if(/^F\d+$/.test(id))select.add(new Option(id+' · '+ref.statement,id));
            const mandate=field(proof,'Ủy quyền nghiệp vụ','select');
            const categories={unclassified:'Nội dung cần đối chiếu',comparison:'So sánh',regulated:'Lĩnh vực có quy định',performance:'Hiệu quả sản phẩm'};
            for(const q of mandates)mandate.add(new Option(categories[q.category]+' · '+q.id.slice(0,8),q.id));
            const reason=field(proof,'Giải thích nguồn hỗ trợ câu này như thế nào','textarea');
            reason.maxLength=500;
            button(proof,'Ghi quyết định xác minh',async()=>{
              if(!visible() || !select.value || reason.value.trim().length<10) throw new Error('Chọn nguồn và giải thích bằng ít nhất 10 ký tự.');
              await write(ctx,path+'/content-evidence/resolutions','POST',{statement_id:row.id,handle:select.value,qualification_revision:mandate.value,
                reason:reason.value.trim(),expected_content_digest:report.content_digest,expected_qa_revision:report.qa_revision});
              if(visible())await show();
            });
          }
        }
        if(report.revisions){
          const history=el('details',null,area);
          el('summary','Lịch sử phiên bản và quyết định',history);
          const archive=el('section',null,history);
          for(const r of report.revisions)button(history,'Lần lưu '+r.revision+' · '+r.content_digest.slice(0,12)+' · '+new Date(r.evaluated_at).toLocaleString('vi-VN'),async()=>{
            const old=await api(url(ctx,path+'/content-evidence/history/'+encodeURIComponent(r.id)));
            if(!visible() || !archive.isConnected)return;
            archive.replaceChildren();el('h5','Đánh giá đã lưu · phiên bản '+old.revision,archive);
            if(!old.assessment)el('p','Bản lịch sử này được đánh giá trước khi có kiểm chứng từng nhận định.',archive);
            for(const s of old.assessment?.statements || [])if(s.outcome!=='editorial')el('p',outcomes[s.outcome]+' · '+s.text,archive);
          });
          const labels={c3_resolve:'Xác minh nhận định',c3_qa:'Duyệt nội bộ',c3_share:'Bàn giao'};
          for(const d of report.decisions)el('p',(d.contract==='amc.research-instruction/1'?'Phân loại hướng dẫn nội bộ':labels[d.operation])+' · lần lưu '+d.qa_revision+(d.reason?' · '+d.reason:''),history);
        }
      }catch(error){if(ticket===request && visible()){area.replaceChildren(); el('p',error.message,area);}}
    }
    panel.addEventListener('toggle',show);
    return ()=>{request++;panel.open=false;area.replaceChildren();};
  }
  // The person who decides reads what differs from the version last decided on, next to the full text.
  async function changesSince(ctx, item, box) {
    let report;
    const wait=el('p','Đang tải phần thay đổi so với bản trước…',box);
    try { report = await api(url(ctx,'reviews/'+encodeURIComponent(item.id)+'/changes')); }
    catch (error) { wait.remove(); if (box.isConnected) el('p','Không tải được phần thay đổi so với bản trước. Hãy đọc toàn bộ nội dung.',box); return; }
    wait.remove();
    if (context !== ctx || !box.isConnected) return;
    if (!report.decided) { el('p','Chưa có bản nào trước đó được quyết định.',box); return; }
    const names={title:'Tiêu đề',preview:'Nội dung','plan.revision':'Bản kế hoạch','plan.digest':'Dấu của kế hoạch',
      'plan.objective':'Mục tiêu','plan.target_outcome':'Kết quả cần đạt','plan.duration_days':'Số ngày'};
    el('h4','Thay đổi so với phiên bản '+report.decided.version+' ('+labels[report.decided.decision]+')',box);
    if (report.decided.note) el('p','Ý kiến lần đó: '+report.decided.note,box);
    if (!report.fields.length) el('p','Không có thay đổi. Phiên bản này vẫn cần quyết định riêng.',box);
    // The seal of the plan says nothing to a reader; its revision number is shown with it.
    const shown=report.fields.filter(field=>field.field!=='plan.digest' || report.fields.length===1);
    for (const field of shown) for (const change of field.changes) {
      const row=el('div',null,box); row.className='claim-comparison';
      for (const [label,line,text] of [['Trước',change.before_line,change.before],['Sau',change.after_line,change.after]]) {
        const side=el('div',null,row);
        el('h5',names[field.field]+' · '+label+(field.field==='preview' && text.length?' · dòng '+line:''),side);
        el('pre',text.length?(text.some(part=>part.trim())?text.join('\n'):'(dòng trống)'):'(không có)',side).className='review-preview';
      }
    }
    const marks=el('details',null,box); el('summary','Dấu SHA-256 của hai phiên bản',marks);
    el('p','Phiên bản '+report.decided.version+': '+report.decided.digest,marks);
    el('p','Phiên bản '+report.version+': '+report.digest,marks);
  }
  // Only replace the selected receipt in this workspace's history entry.
  function remember(ctx,id) {
    const address=new URL(location.href);
    if(document.body.dataset.screen!=='reviews' || address.searchParams.get('workspace')!==ctx.tenant)return;
    if(id)address.searchParams.set('review',id);
    else address.searchParams.delete('review');
    if(address.href!==location.href)history.replaceState(history.state,'',address);
  }
  function clearReceipt(ctx){
    generation++;
    ctx.body?.replaceChildren();
    if(ctx.body)delete ctx.body.dataset.review;
    remember(ctx,null);
  }
  async function detail(ctx, id, parent) {
    const current = ++generation;
    parent.replaceChildren();
    delete parent.dataset.review;
    if(ctx.editor)ctx.editor.open=false;
    ctx.draftId=null;
    remember(ctx,id);
    let item;
    try { item = await api(url(ctx,'reviews/'+encodeURIComponent(id))); }
    catch (error) {
      if (context !== ctx || generation !== current) return;
      el('p','Không mở được bản bàn giao. Hãy kiểm tra đường dẫn và quyền truy cập.',parent);
      button(parent,'Thử lại',()=>detail(ctx,id,parent));
      return;
    }
    if (context !== ctx || generation !== current) return;
    if (item.id !== id) return;
    parent.dataset.review=id;
    el('h4',item.title+' · Phiên bản '+item.version,parent);
    el('small',ctx.scope.document(item),parent);
    el('p',labels[item.status]+' · Hạn '+new Date(item.expires_at).toLocaleString('vi-VN'),parent);
    // A document produced from an approved campaign plan names that revision, so the customer reads its
    // objective and horizon and can refer back to it without staff access.
    if (item.plan) {
      const plan=el('section',null,parent); plan.className='review-plan';
      el('h5','Kế hoạch đã duyệt',plan);
      el('p','Bản gốc '+item.plan.revision+' · '+item.plan.duration_days+' ngày',plan);
      el('p','Mục tiêu: '+item.plan.objective,plan);
      el('p','Kết quả cần đạt: '+item.plan.target_outcome,plan);
    }
    const preview=el('pre',item.preview,parent);
    preview.className='review-preview';
    attachPoints(preview,item);
    if (item.version > 1 && (item.can_decide || item.can_cancel)) {
      // The decision comes after the changes: late changes would push its buttons away under the pointer.
      await changesSince(ctx,item,el('section',null,parent));
      if (context !== ctx || generation !== current) return;
    }
    const proof = el('details',null,parent);
    el('summary','Dấu xác nhận nội dung SHA-256',proof);
    el('code',item.digest,proof);
    if (item.plan) {
      el('p','Dấu của kế hoạch đã duyệt (bản gốc '+item.plan.revision+') SHA-256',proof);
      el('code',item.plan.digest,proof);
    }
    const link = el('a','Liên kết bản này',parent);
    const address = new URL(location.pathname,location.origin);
    address.search = new URLSearchParams({workspace:ctx.tenant,review:item.id});
    link.href=address.href;
    link.className='review-link';
    el('h4','Lịch sử phản hồi',parent);
    if (!item.history.length) el('p','Chưa có phản hồi.',parent);
    for (const e of item.history) {
      el('p',new Date(e.at).toLocaleString('vi-VN')+' · '+labels[e.kind]+(e.note?' — '+e.note:''),parent);
    }
    if (item.status !== 'pending' || !(item.can_decide || item.can_comment || item.can_cancel)) return;
    const note=field(parent,'Ý kiến của bạn','textarea');
    if (item.can_decide) el('p','Khi từ chối hoặc yêu cầu sửa, ghi lý do cụ thể (ít nhất 5 ký tự).',parent);
    note.maxLength=2000;
    const actions=el('div',null,parent); actions.className='review-buttons';
    // Retrying an identical form after a lost response reuses the original key.
    const keys=new Map();
    for (const [kind,label,allowed] of [['comment','Gửi bình luận',item.can_comment],['approved','Duyệt phiên bản này',item.can_decide],
      ['changes_requested','Yêu cầu sửa',item.can_decide],['rejected','Từ chối',item.can_decide],['cancelled','Hủy yêu cầu',item.can_cancel]]) {
      if (allowed) button(actions,label,async()=>{
        if (['changes_requested','rejected'].includes(kind) && Array.from(note.value.trim()).length < 5) {
          note.focus();
          throw new Error('Vui lòng ghi lý do cụ thể (ít nhất 5 ký tự).');
        }
        const bodyKey=JSON.stringify([kind,note.value]);
        if (!keys.has(bodyKey)) keys.set(bodyKey,crypto.randomUUID());
        await write(ctx,'reviews/'+item.id+'/events','POST',{kind,note:note.value,digest:item.digest,request_key:keys.get(bodyKey)});
        if (context === ctx && generation===current) await reload(item.id);
      });
    }
  }
  function staff(ctx,panel,docs,campaigns) {
    const box=el('details',null,panel); el('summary','Soạn và bàn giao cho khách',box);
    ctx.editor=box;
    const pick=field(box,'Bản làm việc','select');
    pick.setAttribute('aria-label','Bản làm việc');
    pick.add(new Option('Tạo bản mới',''));
    docs.forEach(d=>pick.add(new Option(d.title+' · '+(d.status==='approved'?'QA đã duyệt':labels[d.status]||d.status)+' · '+ctx.scope.document(d),d.id)));
    if(ctx.draftId && docs.some(d=>d.id===ctx.draftId)){pick.value=ctx.draftId;box.open=true;}
    const form=el('div',null,box);
    function draw() {
      form.replaceChildren();
      const doc=docs.find(d=>d.id===pick.value);
      if(doc?.content?.product_guide){
        mountProductGuide(form,api,url(ctx,'deliverables/'+encodeURIComponent(doc.id)));
        return;
      }
      const campaign=field(form,'Chiến dịch','select');
      campaigns.forEach(c=>campaign.add(new Option(ctx.scope.campaign(c.id),c.id)));
      if(doc){campaign.value=doc.campaign_id;campaign.disabled=true;}
      const title=field(form,'Tiêu đề gửi khách','input',doc?.title||'');
      const preview=field(form,'Nội dung khách sẽ xem','textarea',doc?.content?.client_preview||'');
      const update=async(path,method,body)=>{
        const before=generation;
        const saved=await write(ctx,path,method,body);
        if(context!==ctx || before!==generation)return;
        ctx.draftId=doc?.id || saved?.id;
        if(context===ctx) await reload();
      };
      if(doc?.status==='shared') el('p','Lưu bản sửa sẽ hủy yêu cầu đang chờ của phiên bản đã chia sẻ.',form);
      const savePreview=button(form,doc?'Lưu bản sửa':'Tạo bản nháp',()=>{
        if(!title.value.trim() || !preview.value.trim() || !campaign.value) throw new Error('Chọn chiến dịch, nhập tiêu đề và nội dung.');
        return doc?update('deliverables/'+doc.id+'/draft','PATCH',{title:title.value,client_preview:preview.value})
          :update('deliverables','POST',{title:title.value,campaign_id:campaign.value,content:{client_preview:preview.value}});
      });
      if(!doc)return;
      const path='deliverables/'+doc.id;
      const report=doc.qa_evidence?.qa_revision===doc.qa_revision ? doc.qa_evidence : null;
      const evidence=el('section',null,form);
      let studioHost;
      if(report?.marketing_studio_available || doc.content?.studio){
        studioHost=el('div',null,form);
        form.insertBefore(studioHost,evidence);
        let refresh;
        const updated=view=>{
          title.value=view.preview.title;preview.value=view.preview.body;
          title.readOnly=true;preview.readOnly=true;savePreview.hidden=true;
          for(const sibling of Array.from(form.children).slice(Array.from(form.children).indexOf(evidence)))sibling.hidden=true;
          if(!refresh)refresh=button(studioHost,'Tải bản vừa lưu để tiếp tục phê duyệt',()=>reload());
        };
        mountMarketingStudio(studioHost,api,url(ctx,path+'/studio'),ctx.role,updated,()=>modifiedPreview());
        if(doc.content.studio?.groups.copy || doc.content.studio?.delivery_version){title.readOnly=true;preview.readOnly=true;savePreview.hidden=true;}
      }
      el('h4','Kiểm tra phiên bản đang xem',evidence);
      if(!report){
        el('p','Phiên bản cũ chưa được đánh giá.',evidence);
        button(evidence,'Đánh giá phiên bản này',()=>update(path+'/assessment','POST',{}));
      }else{
        if(!report.content_evidence && doc.content?.workforce_run_id)
          button(evidence,'Đánh giá lại bản đang lưu',()=>update(path+'/assessment','POST',{}));
        if(report.scope==='delivery_revision')el('p','Đánh giá tiêu đề và nội dung đang gửi khách. QA đầu ra AI được lưu ở từng checkpoint trong báo cáo run.',evidence);
        if(studioHost){
          el('p','Lần lưu '+doc.qa_revision,evidence);
          const trace=el('details',null,evidence);el('summary','Dấu kiểm toán phiên bản',trace);
          el('code',report.content_digest,trace);el('p',report.content_evidence?.version || report.ruleset_version,trace);
        }else el('p','Lần lưu '+doc.qa_revision+' · SHA-256 '+report.content_digest.slice(0,12)+' · '+(report.content_evidence?.version || report.ruleset_version),evidence);
        if(!report.content_evidence)el('p',report.state==='current'?'Đã đối chiếu với nguồn của Workforce.':'Chưa có nguồn liên kết để đối chiếu.',evidence);
        for(const f of report.content_evidence ? [] : report.findings){
          const status=f.status==='needs_evidence'?'Cần bổ sung bằng chứng':'Trùng câu trong nguồn '+f.matching_ids.join(', ');
          el('p',status+' · '+(f.field==='title'?'Tiêu đề':'Nội dung')+' · '+f.claim,evidence);
        }
        for(const [field,found] of Object.entries(report.hidden_characters || {})){
          const text=Array.from(field==='title'?doc.title:doc.content.client_preview), shown=found.items.slice(0,3), more=found.total-shown.length;
          const places=shown.map(i=>{
            const before=text.slice(Math.max(0,i.position-13),i.position-1).join('').replace(/[\p{Cf}\s]+/gu,' ').trim();
            return 'vị trí '+i.position+(before?' sau «'+before+'»':'')+' ('+i.name+')';
          }).join('; ');
          el('p','Có '+found.total+' ký tự ẩn trong '+(field==='title'?'Tiêu đề':'Nội dung')+', '+places+(more?' và '+more+' chỗ khác':'')+'. Hãy xóa hoặc gõ lại chỗ này.',evidence);
        }
        el('p','Người QA chịu trách nhiệm kiểm tra nguồn và ngữ cảnh.',evidence);
      }
      const originalTitle=title.value, originalPreview=preview.value;
      const modifiedPreview=()=>title.value!==originalTitle || preview.value!==originalPreview;
      const modified=()=>modifiedPreview() || studioHost?.dataset.studioDirty==='true';
      const closeClaims=report?.content_evidence ? claimDesk(evidence,ctx,path,doc,modified) : null;
      const dirty=el('p','Hãy lưu thay đổi trước khi gửi hoặc duyệt bản này.',form);
      dirty.hidden=true;
      const submit=doc.status==='draft' ? button(form,'Gửi QA',()=>{
        if(modified()) throw new Error(dirty.textContent);
        return update(path+'/submit','POST');
      }) : null;
      const updateDisplay=()=>{
        const unsaved=modified();
        if(unsaved && closeClaims) closeClaims();
        dirty.hidden=!unsaved;
        evidence.hidden=unsaved;
        if(studioHost)studioHost.hidden=!preview.readOnly && modifiedPreview();
        if(submit) submit.disabled=unsaved;
      };
      title.addEventListener('input',updateDisplay);
      preview.addEventListener('input',updateDisplay);
      studioHost?.addEventListener('studiochange',updateDisplay);
      if(!['owner','admin'].includes(ctx.role))return;
      if(report && (doc.status==='submitted' || (doc.status==='approved' && !doc.qa_approved_revision))){
        if(ctx.actor && [doc.created_by,doc.last_editor_id].includes(ctx.actor)){
          el('p','Cần người khác duyệt vì bạn đã tạo hoặc sửa bản này.',form);
          return;
        }
        const note=field(form,'Ghi chú QA nội bộ','textarea');
        for(const [kind,label] of [['approved','QA duyệt'],['rejected','Trả lại để sửa']])
          button(form,label,async()=>{
            if(modified()) throw new Error('Hãy lưu thay đổi rồi xem lại phiên bản trước khi duyệt.');
            try {
              await update(path+'/review','POST',{decision:kind,note:note.value,expected_content_digest:report.content_digest,expected_qa_revision:report.qa_revision});
            } catch(error) {
              if(error.status===409 && report.content_evidence)throw new Error('Chưa thể duyệt. Hãy mở đối chiếu bằng chứng và kiểm tra hiệu lực của nguồn.');
              if([409,412].includes(error.status)) throw new Error('Nội dung đã thay đổi. Hãy tải lại trước khi quyết định.');
              throw error;
            }
          });
      }
      if(doc.status==='approved' && doc.qa_approved_revision===doc.qa_revision && doc.qa_approved_digest){
        const deadline=field(form,'Hạn phản hồi (giờ địa phương)','input'); deadline.type='datetime-local';
        button(form,'Chia sẻ phiên bản đã duyệt',()=>{
          if(modified()) throw new Error('Hãy lưu và duyệt nội dung đã sửa trước khi chia sẻ.');
          if(!deadline.value) throw new Error('Chọn hạn phản hồi.');
          return update(path+'/share','POST',{expires_at:new Date(deadline.value).toISOString(),
            expected_qa_revision:doc.qa_revision,expected_content_digest:doc.qa_approved_digest});
        });
      }
      if(report?.content_evidence && ['approved','shared'].includes(doc.status) && doc.qa_approved_revision===doc.qa_revision && doc.qa_approved_digest){
        const key=crypto.randomUUID(); // pressing again after a lost answer finds the same sheet
        button(form,'Giao căn cứ cho Sales',async()=>{
          if(modified()) throw new Error('Hãy lưu và duyệt nội dung đã sửa trước khi giao cho Sales.');
          let sheet;
          try {
            sheet=await write(ctx,'campaigns/'+encodeURIComponent(doc.campaign_id)+'/claim-sheets','POST',{key,deliverable_id:doc.id,
              expected_qa_revision:doc.qa_revision,expected_content_digest:doc.qa_approved_digest});
          } catch(error) {
            if(error.status===412) throw new Error('Nội dung đã thay đổi. Hãy tải lại trước khi giao cho Sales.');
            if(error.status===409) throw new Error('Chưa giao được: phê duyệt hoặc nguồn của bài không còn hiệu lực. Hãy tải lại rồi mở đối chiếu bằng chứng.');
            throw error;
          }
          if(context!==ctx)return;
          // The same request again brings back the sheet it made: no longer the text in force when somebody edited it since.
          if(sheet.status!=='current')throw new Error('Nội dung đã có bản mới, phiếu đã giao trước đó không còn là bản đang dùng. Hãy tải lại.');
          if(sheet.claims.some(claim=>claim.evidence.some(item=>!item.in_force)))throw new Error('Phiếu đã giao có câu không còn căn cứ hiệu lực, Sales chưa in được. Hãy tải lại rồi mở đối chiếu bằng chứng.');
          notify('Đã giao căn cứ cho Sales. Nhân viên Sales đọc ở màn Chiến dịch.');
          document.dispatchEvent(new Event('amc-claim-sheet-issued'));
        }).className='secondary';
      }
    }
    pick.onchange=()=>{clearReceipt(ctx);ctx.draftId=pick.value;draw();};draw();
    return id=>{pick.value=id;pick.onchange();box.open=true;pick.focus();};
  }
  async function load(ctx,docs,campaigns,selected=null) {
    const ticket=++generation;
    root.replaceChildren();
    const heading=el('h2','Bàn giao và duyệt nội dung',root);
    const content=el('div',null,root);
    let rows;
    try {rows=await api(url(ctx,'reviews'),'GET',null,true);} catch(error) {
      if(context!==ctx || generation!==ticket)return;
      el('p','Không tải được danh sách bản bàn giao.',content);
      button(content,'Thử lại',()=>reload(selected));return;
    }
    if(context!==ctx || generation!==ticket)return;
    heading.tabIndex=-1;
    if(['owner','admin','editor'].includes(ctx.role)){
      const queue=el('section',null,content);
      const waiting=docs.filter(doc=>['Chờ QA','Cần sửa'].includes(deliverableStage(doc)));
      showWorkspaceDistribution(queue,'Tài liệu cần xử lý',waiting.map(deliverableStage));
      const openDraft=staff(ctx,content,docs,campaigns);
      if (!waiting.length) el('p','Chưa có tài liệu chờ QA hoặc cần sửa.',queue);
      for (const doc of waiting) {
        const jump=button(queue,doc.title,()=>openDraft(doc.id)); jump.className='workspace-row-link';
        labelCampaignRow(jump,doc.title,doc.campaign_id,campaigns,ctx.scope.document(doc));
        const badge=el('span',deliverableStage(doc),jump);
        badge.className='state-chip'; badge.dataset.tone='attention';
      }
    }
    const list=el('div',null,content); list.className='review-buttons';
    const body=el('article',null,content); body.setAttribute('aria-live','polite');
    ctx.body=body;
    const addRows = items => {
      for (const row of items) button(list,row.title+' · v'+row.version+' · '+labels[row.status]+' · '+ctx.scope.document(row),()=>detail(ctx,row.id,body));
    };
    if (!rows.items.length) el('p','Chưa có phiên bản nào được chia sẻ.',list);
    addRows(rows.items);
    let cursor=rows.next;
    if (cursor) {
      const more=button(content,'Xem thêm bản bàn giao',async()=>{
        const page=await api(url(ctx,'reviews?cursor='+encodeURIComponent(cursor)),'GET',null,true);
        if (context!==ctx || !content.isConnected) return;
        addRows(page.items);
        cursor=page.next;
        if (!cursor) more.remove();
      });
    }
    const query=new URLSearchParams(location.search);
    const id=selected || (query.get('workspace')===ctx.tenant ? query.get('review') : null);
    if(id)await detail(ctx,id,body);
  }
  document.addEventListener('amc-open-reviews',event=>{
    const ctx=context, query=new URLSearchParams(location.search);
    if(!ctx?.body?.isConnected || document.body.dataset.screen!=='reviews' || query.get('workspace')!==ctx.tenant)return;
    const id=query.get('review');
    if(!id && !event.detail.history && ctx.body.dataset.review)remember(ctx,ctx.body.dataset.review);
    else if(!id)clearReceipt(ctx);
    else if(ctx.body.dataset.review!==id)void detail(ctx,id,ctx.body);
  });
  return {setContext, async open(id){
    const ctx=context, body=ctx?.body;
    if(!body?.isConnected){notify('Hãy làm mới để mở bản bàn giao.',true);return;}
    await detail(ctx,id,body);
    if(body.isConnected && body.dataset.review===id){body.tabIndex=-1;body.focus();}
  }, show:async(docs,campaigns,refresh,scope)=>{
    const ctx=context;if(!ctx)return;
    ctx.scope=scope;
    reload=refresh;
    const selected=ctx.selected;
    ctx.selected=null;
    await load(ctx,docs,campaigns,selected);
  }, select(id){if(context)context.selected=id;}};
}
