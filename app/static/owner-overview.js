/* The screen of the business owner (AD-27): the month in four figures, then the decisions and the risks of today. The server derives
   every figure from the other screens and says null for what nobody recorded; that is written as "Chưa có số liệu", never as 0.
   Every text from the server is written with textContent. */
function createOwnerOverview(api,unsaved,openRun) {
  const section=document.getElementById('owner-overview');
  let tenant='', role='', user='', clients='', month='', client='', epoch=0, view=null;
  const node=(parent,tag,text,className)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(className)n.className=className;parent.append(n);return n;};
  const count=value=>value.toLocaleString('vi-VN'), vnd=value=>count(value)+' đ';
  const spoken=value=>'tháng '+Number(value.slice(5))+'/'+value.slice(0,4);
  const NONE='Chưa có số liệu', reads=()=>role==='owner' || role==='admin';
  const tiles=[
    {key:'money',title:'Tiền đã chi',hint:'Chi phí của các việc đã chạy, chưa gồm công sản xuất và phí AI',figure:'spent_vnd',show:vnd,
      line:d=>d.cap_vnd==null?'Chưa có trần chi được duyệt':'Trần '+vnd(d.cap_vnd)+', đã dùng '+vnd(d.used_vnd)+', còn '+vnd(d.remaining_vnd)+' (tính cho cả kế hoạch, không riêng tháng này)'},
    {key:'work',title:'Công việc',hint:'Việc trong kế hoạch đã duyệt',figure:'running',show:v=>count(v)+' đang làm',
      line:d=>(d.finished==null?'Xong: chưa có số liệu':count(d.finished)+' xong')+' · '+(d.late==null?'Trễ: chưa có số liệu':count(d.late)+' trễ')},
    {key:'customers',title:'Khách và yêu cầu',hint:'Yêu cầu báo giá và đặt lịch nhận trong tháng',figure:'requests',show:v=>count(v)+' yêu cầu',
      line:d=>d.customers==null?'Chưa ghi nhận khách mua hoặc dùng dịch vụ':count(d.customers)+' khách đã mua hoặc đã dùng dịch vụ (đếm theo đơn và lượt)'},
    {key:'revenue',title:'Doanh thu ghi nhận',hint:'Đơn đã xác nhận, trừ hoàn tiền và hủy trong tháng. Chưa đo hiệu quả đầu tư vì thiếu chi phí đầy đủ và căn cứ quy doanh thu cho chiến dịch.',figure:'revenue_vnd',show:vnd,
      line:d=>d.changed?count(d.changed)+' chiến dịch có đơn của tháng này được điều chỉnh ở tháng sau':''},
  ];
  const risks={
    over_cap:r=>'Đã dùng '+vnd(r.used_vnd)+', vượt trần '+vnd(r.cap_vnd), near_cap:r=>'Sắp hết trần chi: đã dùng '+r.percent+'% của '+vnd(r.cap_vnd),
    no_spend_lock:r=>count(r.count)+' việc cần tiền chưa chạy được vì chưa có khóa chi đang hiệu lực', failed_action:r=>count(r.count)+' việc chạy bị lỗi',
    late_work:r=>count(r.count)+' việc trễ, lâu nhất '+count(r.days)+' ngày: '+r.names.join(', '),
    stopped_work:r=>count(r.count)+' việc đã quá giới hạn của kế hoạch, cần quyết làm tiếp hay dừng: '+r.names.join(', '),
    unpaid_invoice:r=>count(r.count)+' hóa đơn thuê bao AMC chưa trả',
  };
  const decisions={
    plan:d=>'Duyệt kế hoạch «'+d.subject+'», ngân sách '+vnd(d.amount_vnd), spend_lock:d=>'Duyệt khóa chi với trần '+vnd(d.amount_vnd),
    action:d=>'Cho phép chạy việc «'+d.subject+'», chi phí '+vnd(d.amount_vnd), assign_request:d=>'Giao người phụ trách cho '+count(d.count)+' yêu cầu của khách',
    document:d=>'Duyệt tài liệu «'+d.subject+'»', refund:d=>'Quyết '+count(d.count)+' yêu cầu hoàn tiền thuê bao AMC', optimization:d=>'Duyệt đề xuất cải thiện: '+d.subject,
    brand_memory:d=>'Xem xét bộ nhớ thương hiệu · '+d.brand+' · '+count(d.count)+(d.more?'+':'')+' đề xuất',
    external_action:d=>'Yêu cầu hành động ra bên ngoài «'+d.subject+'» (AMC đang chặn mọi hành động ra ngoài)',
  };
  function link(parent,source,text,about) {
    const query=new URLSearchParams();
    for(const name of ['brand','campaign','area'])if(source[name])query.set(name,source[name]);
    const a=node(parent,'a',text,'owner-link');
    a.href='#/'+source.screen+(query.size?'?'+query:'');
    if(about)a.setAttribute('aria-label',text+': '+about);
    return a;
  }

  // The full row navigates to the source. Approval still happens on the destination screen.
  function action(row,item,text,status,grouped) {
    const a=link(row,item.source);
    const purpose=status==='Chờ bạn'?'Mở để quyết':'Mở để xem';
    a.setAttribute('aria-label',[status,text,item.campaign,purpose].filter(Boolean).join(' · '));
    if(status)node(a,'b',status);
    node(a,'span',text);
    if(item.campaign && !grouped)node(a,'small',item.campaign);
  }

  // Never reorder actions or join names across campaigns. Each link still announces its own scope.
  function actionList(parent,items,decision) {
    const labels=decision?decisions:risks;
    let list;
    for(let i=0;i<items.length;){
      const first=items[i], {campaign,brand}=first.source;
      let end=i+1;
      while(campaign && brand && first.campaign && end<items.length &&
        items[end].source.campaign===campaign && items[end].source.brand===brand &&
        items[end].campaign===first.campaign)end++;
      const grouped=end>i+1;
      if(grouped){
        const group=node(parent,'div',null,'owner-group');
        node(group,'h4',first.campaign);
        list=node(group,'ul',null,'owner-list');
      }else if(!list)list=node(parent,'ul',null,'owner-list');
      for(;i<end;i++){
        const item=items[i], row=node(list,'li');
        let status;
        if(decision){
          row.dataset.yours=String(item.yours);
          status=item.yours?'Chờ bạn':item.kind==='external_action'?'Chỉ xem':'Chờ người khác';
        }
        action(row,item,labels[item.kind]?.(item)||item.kind,status,grouped);
      }
      if(grouped)list=null;
    }
  }

  function translationQueue(parent,campaigns,empty) {
    const titles=new Map(campaigns.map(c=>[c.id,c.name]));
    const controls=node(parent,'div',null,'owner-translation-controls');
    const button=node(controls,'button','Bản dịch chờ duyệt','secondary');
    button.id='translation-queue-load';
    button.type='button';
    const desk=node(controls,'a','Đối chiếu bản dịch','owner-link');
    desk.href='#/deliverables?translations='+encodeURIComponent(client||'all');
    const language=node(controls,'select');
    language.hidden=true;
    language.setAttribute('aria-label','Ngôn ngữ bản dịch');
    const locales={'en-US':'Tiếng Anh','vi-VN':'Tiếng Việt'};
    language.add(new Option('Mọi ngôn ngữ',''));
    for(const [code,name] of Object.entries(locales))language.add(new Option(name,code));
    const box=node(parent,'div');
    box.id='translation-queue';
    button.setAttribute('aria-controls',box.id);
    const status=node(box,'p');
    status.setAttribute('role','status');
    status.tabIndex=-1;
    const results=node(box,'div');
    const names=new Map(JSON.parse(clients));
    const ownerEpoch=epoch;
    let request;
    async function read(offset=0,move=false) {
      if(ownerEpoch!==epoch || !button.isConnected)return;
      request?.abort();
      const current=request=new AbortController();
      const query=new URLSearchParams();
      if(client)query.set('client_id',client);
      if(language.value)query.set('locale',language.value);
      if(offset)query.set('offset',offset);
      const active=()=>ownerEpoch===epoch && request===current && button.isConnected && document.body.dataset.screen==='owner';
      results.replaceChildren();
      if(empty)empty.hidden=true;
      status.textContent='Đang kiểm tra bản nguồn…';
      box.setAttribute('aria-busy','true');
      button.disabled=true;
      try{
        const data=await api('/api/tenants/'+encodeURIComponent(tenant)+'/translation-queue?'+query,'GET',null,false,current.signal);
        if(!active())return;
        const paged=offset || data.next_offset;
        language.hidden=false;
        button.textContent='Kiểm tra lại';
        status.textContent=paged?'Trang '+(offset/data.page_size+1)+' · '+count(data.total)+' bản chờ bạn':
          data.total?count(data.total)+' bản dịch chờ bạn':'Không có bản dịch chờ bạn.';
        if(data.items.length){
          const list=node(results,'ul',null,'owner-list');
          for(const item of data.items){
            const row=node(list,'li');
            const a=node(row,'a',null,'owner-link');
            const params=new URLSearchParams({translations:item.client_id,document:item.deliverable_id,
              locale:item.locale,translation:item.translation_id});
            a.href='#/deliverables?'+params;
            node(a,'span',item.title);
            node(a,'small',[names.get(item.client_id),titles.get(item.campaign_id),item.deliverable_id.slice(0,8),
              locales[item.locale]||item.locale,'v'+item.revision].filter(Boolean).join(' · '));
          }
        }
        function page(label,start) {
          const control=node(results,'button',label,'secondary');
          control.type='button';
          control.onclick=()=>read(start,true);
        }
        if(offset)page('Trang trước',Math.max(0,offset-data.page_size));
        if(data.next_offset)page('Trang sau',data.next_offset);
        if(move)status.focus();
      }catch{
        if(active()){
          status.textContent='Chưa kiểm tra được bản dịch. Hãy thử lại.';
          if(move)status.focus();
        }
      }finally{
        if(request===current){box.removeAttribute('aria-busy');button.disabled=false;}
      }
    }
    button.onclick=()=>read();
    language.onchange=()=>read();
  }

  function build() {
    section.replaceChildren();
    const head=node(section,'header',null,'owner-head'), words=node(head,'div');
    node(words,'h2','Doanh nghiệp của bạn').id='owner-title';
    node(words,'p','Số liệu thử nghiệm · tiền mô phỏng (VND)');
    if(!reads()){node(section,'p','Chỉ chủ doanh nghiệp và quản trị viên xem được màn này.');view=null;return;}
    const pick=(label,current,change)=>{
      const s=node(node(head,'label',label),'select');
      s.setAttribute('aria-label',label);
      s.onchange=async()=>{
        const before=epoch, next=s.value;
        s.value=current();
        if(view.decisions.querySelector('form[aria-busy=true]'))return;
        if(await unsaved.mayLeave({within:view.decisions}) && before===epoch && s.isConnected){
          s.value=next;
          change(next);
        }
      };
      return s;
    };
    const months=pick('Tháng',()=>month,value=>{month=value;load();});
    const customers=pick('Xem số của',()=>client,value=>{client=value;lists(null);load();});
    customers.append(new Option('Tất cả khách hàng',''),...JSON.parse(clients).map(([id,name])=>new Option(name,id)));
    customers.value=client;
    const status=node(section,'p','','owner-status');status.setAttribute('role','status');
    const grid=node(section,'div',null,'owner-tiles');
    const boxes=['revenue','customers','money','work'].map(key=>{
      const tile=tiles.find(t=>t.key===key);
      const box=node(grid,'section',null,'panel owner-tile');box.dataset.figure=tile.key;
      const id='owner-'+key+'-';
      node(box,'h3',tile.title).id=id+'title';
      const from=node(box,'details'), summary=node(from,'summary');
      const value=node(summary,'strong'), brief=node(summary,'span',null,'owner-brief');
      value.id=id+'value';brief.id=id+'brief';
      const line=node(brief,'span',null,'owner-line'), gap=node(brief,'small',null,'owner-gap');
      node(summary,'span','Nguồn số liệu','owner-source-title').id=id+'source';
      // The name follows the live figure and the description includes any coverage warning.
      summary.setAttribute('aria-labelledby',[id+'title',value.id,id+'source'].join(' '));
      summary.title='Nguồn số liệu · '+tile.title;
      node(from,'p',tile.hint);
      const explanation=node(from,'p');
      return {tile,summary,briefNode:brief,value,line,gap,explanation,rows:node(from,'ul'),rest:node(from,'div')};
    });
    const now=node(section,'div',null,'owner-now'), counters={};
    function list(title,id){
      const box=node(now,'section',null,'panel');
      const heading=node(box,'h3',title);
      counters[id]=node(heading,'span','','owner-count');
      const body=node(box,'div');body.id=id;return body;
    }
    view={months,status,boxes,counters,decisions:list('Đang chờ quyết định','owner-decisions'),risks:list('Rủi ro lúc này','owner-risks')};
    figures(null);lists(null);
  }

  function brief(key,values,changed) {
    switch(key){
      case 'revenue': return changed?count(changed)+' chiến dịch điều chỉnh ở kỳ sau':'Sau hoàn tiền và hủy đơn';
      case 'customers': return values.customers==null?'Báo giá và đặt lịch':count(values.customers)+' đơn và lượt phục vụ';
      case 'money': return values.remaining_vnd==null?'Chưa có trần chi được duyệt':
        (values.remaining_vnd<0?'Vượt trần ':'Còn ')+vnd(Math.abs(values.remaining_vnd))+' cả kế hoạch';
      case 'work': return [values.finished==null?'':count(values.finished)+' xong',values.late==null?'':count(values.late)+' trễ'].filter(Boolean).join(' · ');
    }
  }

  // Only identical campaign sets can share one warning. Equal totals can hide different gaps.
  function sharedGap(data) {
    const rows=data.campaigns;
    if(!rows.length)return 'Chưa có chiến dịch nào.';
    const missing=data.totals.revenue_vnd.missing;
    if(!missing || !tiles.every(t=>data.totals[t.figure].missing===missing))return '';
    if(!rows.every(c=>tiles.every(t=>(c[t.figure]==null)===(c.revenue_vnd==null))))return '';
    return count(missing)+' trên '+count(rows.length)+' chiến dịch thiếu cả 4 chỉ số chính.';
  }

  // A zero, a budget cap or a later adjustment still tells the owner something.
  const extraFields={
    revenue:['later_changes'], money:['cap_vnd','used_vnd','remaining_vnd'],
    work:['finished','late'], customers:['customers'],
  };
  function figures(data,shared='') {
    const changed=data?.campaigns.filter(c=>c.later_changes).length;
    const flat=data && Object.fromEntries(Object.entries(data.totals).map(([name,t])=>[name,t.value]));
    for(const {tile,summary,briefNode,value,line,gap,explanation,rows,rest} of view.boxes) {
      summary.setAttribute('aria-describedby',briefNode.id+(shared?' owner-coverage':''));
      explanation.textContent='';
      line.after(gap);
      rows.replaceChildren();
      rest.replaceChildren();
      if(!data){value.textContent='Đang tải…';value.dataset.empty='true';line.textContent=gap.textContent='';continue;}
      const total=data.totals[tile.figure];
      value.textContent=total.value==null?NONE:tile.show(total.value);value.dataset.empty=String(total.value==null);
      line.textContent=data.campaigns.length?brief(tile.key,flat,changed):'';
      if(tile.key==='money' || tile.key==='customers')explanation.textContent=tile.line(flat);
      gap.textContent=!data.campaigns.length?'Chưa có chiến dịch nào.':total.missing?count(total.missing)+' trên '+count(data.campaigns.length)+' chiến dịch chưa có số liệu':'';
      if(shared)rows.before(gap);
      const blank=new Set(data.campaigns.filter(c=>c[tile.figure]==null && extraFields[tile.key].every(key=>c[key]==null)));
      let other;
      if(blank.size>1){
        const more=node(rest,'details',null,'owner-empty-sources');
        const label=node(more,'summary');
        if(shared && blank.size===total.missing)label.append(gap);
        else label.textContent='Xem '+count(blank.size)+' chiến dịch chưa có số liệu';
        other=node(more,'ul');
      }
      for(const c of data.campaigns) {
        const row=node(other && blank.has(c)?other:rows,'li');
        link(row,c.sources[tile.key],c.name,tile.title);
        node(row,'span',c[tile.figure]==null?NONE:tile.show(c[tile.figure]));
        const more=tile.line({...c,changed:c.later_changes?1:0});if(more && tile.key!=='revenue')node(row,'small',more);
        if(tile.key==='revenue' && c.later_changes)node(row,'small','Có điều chỉnh ghi ở '+c.later_changes.months.map(spoken).join(', '));
      }
    }
  }

  function lists(data) {
    view.decisions.replaceChildren();view.risks.replaceChildren();
    const waitingCount=view.counters['owner-decisions'], riskCount=view.counters['owner-risks'];
    waitingCount.textContent=riskCount.textContent='';
    if(!data){node(view.decisions,'p','Đang tải…');node(view.risks,'p','Đang tải…');return;}
    const {items,total,yours}=data.decisions;
    if(total)waitingCount.textContent=count(yours)+' chờ bạn';
    if(data.risks.length)riskCount.textContent=count(data.risks.length)+' cảnh báo';
    const empty=total?null:node(view.decisions,'p','Không có việc nào chờ quyết định.');
    actionList(view.decisions,items.filter(d=>d.yours),true);
    const other=items.filter(d=>!d.yours);
    if(other.length){
      const more=node(view.decisions,'details',null,'owner-other');
      node(more,'summary','Chờ người khác hoặc bị chặn · '+count(other.length));
      actionList(more,other,true);
    }
    if(total>items.length)node(view.decisions,'p','Còn '+count(total-items.length)+' việc nữa trên các màn hình chi tiết.');
    if(reads() && data.campaigns.length){
      const snapshot=epoch;
      ownerToolQueue({api,node,parent:view.decisions,empty,tenant,user,unsaved,client,customers:new Map(JSON.parse(clients)),
        campaigns:data.campaigns,active:()=>epoch===snapshot});
      translationQueue(view.decisions,data.campaigns,empty);
    }
    const scope=node(view.decisions,'details',null,'owner-scope');
    node(scope,'summary','Phạm vi danh sách');
    node(scope,'p','Mỗi thương hiệu có chiến dịch trong danh sách được tính một lần nếu có đề xuất bộ nhớ chờ bạn. Danh sách này chưa gồm việc duyệt hồ sơ doanh nghiệp, bản định vị và câu trả lời khám phá. Bản dịch và đề xuất công cụ AI được kiểm riêng theo khách hàng, tối đa 10 mục mỗi trang.');
    const noRisks=data.risks.length?null:node(view.risks,'p',data.campaigns.some(c=>c.cap_vnd!=null)?'Chưa thấy rủi ro trong số liệu đã ghi.':'Chưa có kế hoạch được duyệt nên chưa đánh giá được rủi ro.');
    actionList(view.risks,data.risks,false);
    if(reads() && data.campaigns.length){
      const snapshot=epoch;
      view.closeWait=ownerModelWaits({api,node,parent:view.risks,empty:noRisks,tenant,client,customers:new Map(JSON.parse(clients)),
        active:()=>epoch===snapshot,openRun});
    }
  }

  async function load() {
    if(!view || !tenant || document.body.dataset.screen!=='owner')return;
    const ticket=++epoch, shown=view, query=new URLSearchParams();
    if(month)query.set('month',month);
    if(client)query.set('client_id',client);
    figures(null);lists(null);section.setAttribute('aria-busy','true');shown.status.textContent='Đang tải số liệu…';
    try {
      const data=await api('/api/tenants/'+encodeURIComponent(tenant)+'/owner-overview'+(query.size?'?'+query:''));
      if(ticket!==epoch || shown!==view)return;
      const last=new Date(Date.parse(data.as_of)+7*3600e3);  // the server counts months in Viet Nam time
      const names=Array.from({length:24},(_,n)=>new Date(Date.UTC(last.getUTCFullYear(),last.getUTCMonth()-n,1)).toISOString().slice(0,7));
      view.months.replaceChildren(...names.map(name=>new Option(spoken(name),name)));
      view.months.value=month=data.month;
      const shared=sharedGap(data);
      figures(data,shared);lists(data);
      view.status.textContent=(data.status==='running'?'Số tháng này tạm tính.':'Số liệu '+spoken(data.month)+'.')+
        ' Quyết định và rủi ro theo hiện tại.';
      if(shared)node(view.status,'span',shared,'owner-gap owner-shared').id='owner-coverage';
      if(data.campaigns_left_out)node(view.status,'span','Còn '+count(data.campaigns_left_out)+
        ' chiến dịch chưa tính trong cả ba phần. Chọn từng khách hàng để kiểm tra.','owner-gap');
    } catch(error) {
      if(ticket!==epoch || shown!==view)return;
      for(const {value} of view.boxes)value.textContent='Chưa tải được';
      view.decisions.replaceChildren();view.risks.replaceChildren();
      for(const counter of Object.values(view.counters))counter.textContent='';
      view.status.textContent='Chưa tải được số liệu. '+error.message+' ';
      const again=node(view.status,'button','Tải lại');again.type='button';again.onclick=()=>{lists(null);load();};
    } finally {if(ticket===epoch)section.removeAttribute('aria-busy');}
  }

  function scope(t,r,u,list) {
    const names=JSON.stringify(list.map(c=>[c.id,c.name]));
    if(t!==tenant || r!==role || u!==user){month='';client='';clients='';}
    const same=names===clients && view;
    tenant=t;role=r;user=u;clients=names;epoch++;
    section.hidden=!t || r==='client_viewer';
    document.getElementById('business-owner-link').hidden=!t || !reads();
    if(!list.some(c=>c.id===client))client='';
    if(!same)build();
    load();
  }
  new MutationObserver(()=>{
    if(document.body.dataset.screen!=='owner')view?.closeWait?.();
    else if(!view || !unsaved.hasPending(view.decisions))load();
  }).observe(document.body,{attributes:true,attributeFilter:['data-screen']});
  return {scope};
}
