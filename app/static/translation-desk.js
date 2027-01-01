/* AD-27. A draft marked ready can lose its source. Only the server can admit a translation. */
function createTranslationDesk(api,params) {
  const by=id=>document.getElementById('translation-'+id);
  const panel=by('desk'), picker=by('document'), locale=by('locale'), review=by('review');
  const notice=by('notice'), reload=by('reload'), submit=by('handover');
  const language=tag=>({'vi-VN':'Tiếng Việt','en-US':'Tiếng Anh'})[tag]||tag;
  let tenant='', documents=[], generation=0, request, rows=[];
  function add(parent,tag,text,cls) {
    const el=document.createElement(tag);
    if(text!=null)el.textContent=text;
    if(cls)el.className=cls;
    parent.append(el);
    return el;
  }
  function reset() {
    generation++;
    request?.abort();
    rows=[];
    notice.textContent='';
    locale.replaceChildren(new Option('Chọn ngôn ngữ',''));
    locale.disabled=reload.disabled=submit.disabled=submit.hidden=true;
    picker.disabled=false;
    submit.onclick=null;
    review.replaceChildren();
    panel.removeAttribute('aria-busy');
  }
  function show() {
    reset();
    picker.replaceChildren(new Option('Chọn tài liệu',''));
    panel.hidden=!tenant || document.body.dataset.screen!=='deliverables';
    if(panel.hidden)return;
    const route=params(), filter=route.get('translations');
    for(const d of documents){
      if(filter!==null && filter!=='all' && d.client!==filter)continue;
      picker.add(new Option(d.label,d.id));
    }
    picker.disabled=picker.options.length===1;
    if(filter && filter!=='all' && !picker.disabled){
      picker.options[0].text='Chọn tài liệu · '+documents.find(d=>d.client===filter).clientName;
    }
    if(picker.disabled)notice.textContent='Chưa có tài liệu đã duyệt trong phạm vi này.';
    if(filter!==null && ['document','locale','translation'].some(key=>route.has(key))){
      picker.value=route.get('document')||'';
      if(picker.value && route.get('locale') && route.get('translation')){
        load({id:route.get('translation'),locale:route.get('locale')});
      }else{
        picker.value='';
        notice.textContent='Bản dịch đã thay đổi hoặc không còn trong phạm vi này.';
      }
    }
    if(filter!==null && !document.getElementById('workspace').hasAttribute('data-loading')){
      (picker.disabled?notice:picker).focus();
    }
  }
  function scope(id,role,docs,campaigns,brands,customers) {
    tenant=['owner','admin'].includes(role)?id:'';
    documents=[];
    if(tenant){
      const names=new Map(customers.map(c=>[c.id,c.name]));
      const clients=new Map(brands.map(b=>[b.id,b.client_id]));
      const known=new Map(campaigns.map(c=>[c.id,c]));
      for(const d of docs){
        const c=known.get(d.campaign_id);
        if(!c || !clients.has(c.brand_id) || !['approved','shared'].includes(d.status) || d.content?.product_guide)continue;
        documents.push({id:d.id,client:clients.get(c.brand_id),clientName:names.get(clients.get(c.brand_id))||'Khách đã chọn',
          label:d.title+' · '+c.name+' · '+d.id.slice(0,8)});
      }
      documents.sort((a,b)=>a.label.localeCompare(b.label,'vi'));
    }
    show();
  }
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/deliverables/'+encodeURIComponent(picker.value)+'/localizations';
  async function load(expected=null) {
    reset();
    if(!picker.value || !tenant)return;
    const ticket=generation, did=picker.value;
    request=new AbortController();
    panel.setAttribute('aria-busy','true');
    notice.textContent='Đang kiểm tra bản nguồn…';
    try{
      const data=await api(root()+'/handover-candidates','GET',null,false,request.signal);
      if(ticket!==generation)return;
      rows=data.filter(row=>row.deliverable_id===did);
      if(expected){
        rows=rows.filter(row=>row.id===expected.id && row.target.locale===expected.locale);
        if(!rows.length){
          notice.textContent='Bản dịch đã thay đổi hoặc không còn chờ bạn. Tải lại để xem bản hiện tại.';
          return;
        }
      }
      for(const row of rows)locale.add(new Option(language(row.target.locale),row.target.locale));
      locale.disabled=!rows.length;
      notice.textContent=rows.length?'':'Không có bản dịch đủ điều kiện để bạn bàn giao.';
      if(rows.length===1){locale.selectedIndex=1;render();}
    }catch{
      if(ticket===generation)notice.textContent='Không thể kiểm tra bản dịch. Tải lại tài liệu hoặc kiểm tra quyền truy cập.';
    }finally{
      if(ticket===generation){panel.removeAttribute('aria-busy');reload.disabled=false;}
    }
  }
  function render() {
    review.replaceChildren();
    submit.disabled=submit.hidden=true;
    submit.onclick=null;
    notice.textContent='';
    const row=rows.find(item=>item.target.locale===locale.value);
    if(!row)return;
    const ticket=generation, key=crypto.randomUUID(), path=root()+'/'+encodeURIComponent(row.id)+'/handover';
    const pair=add(review,'div',null,'translation-pair');
    function copy(label,tag,revision,title,text) {
      const card=add(pair,'div',null,'translation-copy');
      add(card,'span',label+' · '+language(tag)+' · v'+revision,'state-chip');
      add(card,'h3',title).lang=tag;
      add(card,'p',text).lang=tag;
    }
    copy('Gốc đã duyệt',row.source.locale,row.source.qa_revision,row.source_title,row.source_preview);
    copy('Bản dịch',row.target.locale,row.revision,row.target.title,row.target.text);
    for(const item of row.compare_by_hand){
      add(review,'p','Đối chiếu thủ công · Dòng '+item.line+' · '+item.approved+' → '+item.found);
    }
    if(row.conversions.length){
      const details=add(review,'details');
      add(details,'summary','Quy đổi đơn vị · '+row.conversions.length);
      for(const item of row.conversions)add(details,'p','Dòng '+item.line+' · '+item.written+' → '+item.value+' '+item.unit);
    }
    if(row.unstated.length)add(review,'strong','Xác nhận từng điều kiện chưa nêu trong nội dung');
    const boxes=row.unstated.map(term=>{
      const label=add(review,'label',null,'translation-check');
      const box=add(label,'input');
      box.type='checkbox';
      add(label,'span',term);
      box.onchange=()=>{submit.disabled=boxes.some(b=>!b.checked);};
      return box;
    });
    submit.hidden=false;
    submit.disabled=boxes.length>0;
    submit.onclick=async()=>{
      if(submit.disabled || ticket!==generation || boxes.some(b=>!b.checked))return;
      picker.disabled=locale.disabled=reload.disabled=submit.disabled=true;
      boxes.forEach(b=>{b.disabled=true;});
      notice.textContent='Đang bàn giao…';
      try{
        const receipt=await api(path,'POST',{key,expected_digest:row.digest,confirm_unstated:row.unstated});
        if(receipt.id!==row.id || receipt.deliverable_id!==row.deliverable_id || receipt.translation_digest!==row.digest ||
            receipt.source_digest!==row.source.digest || receipt.locale!==row.target.locale)throw new Error('Missing matching receipt');
        if(ticket!==generation)return;
        reset();
        reload.disabled=false;
        notice.textContent='Đã bàn giao bản dịch '+language(row.target.locale)+' · v'+row.revision+'.';
        notice.focus();
      }catch(error){
        if(ticket!==generation)return;
        if([401,403,404,409,412,422].includes(error.status)){
          reset();
          reload.disabled=false;
          notice.textContent='Chưa bàn giao. Tải lại để kiểm tra quyền, bản dịch và bản nguồn hiện tại.';
        }else{
          // Reuse the same command key if the response was lost.
          picker.disabled=locale.disabled=reload.disabled=submit.disabled=false;
          boxes.forEach(b=>{b.disabled=false;});
          notice.textContent='Chưa nhận được xác nhận. Thử lại hoặc tải lại để kiểm tra.';
        }
        notice.focus();
      }
    };
  }
  picker.onchange=reload.onclick=()=>{
    // A manual selection leaves the pinned link. A refreshed link must never silently select a replacement.
    const query=params();
    if(query.has('translation') || query.has('document') || query.has('locale')){
      for(const key of ['translation','document','locale'])query.delete(key);
      history.replaceState(history.state,'','#/deliverables?'+query);
    }
    load();
  };
  locale.onchange=render;
  new MutationObserver(show).observe(document.body,{attributes:true,attributeFilter:['data-screen']});
  return {scope};
}
