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
    reschedule:'Đổi lịch',cancel:'Hủy',complete:'Xác nhận hoàn thành',accept:'Tiếp nhận',reject:'Từ chối',
    review_feedback:'Gửi nhận xét',refer:'Giao tư vấn',consulting:'Đang tư vấn',awaiting_assignment:'Đủ điều kiện, chờ giao Sales',consultation:'Ghi nhận tư vấn'};
  let salesOptions=[], serviceOptions=null;
  const reached={phone:'Điện thoại',zalo:'Zalo',showroom:'Cửa hàng',website:'Trang web',other:'Khác',unknown:'Chưa rõ'};
  const sold={piece:'cái',box:'hộp',tonne:'tấn',service:'dịch vụ',machine:'máy',visit:'lượt',participant:'người',subscription_month:'tháng',subscription_year:'năm'};
  let tenant='', actor='', membership='', cid='', active='', epoch=0;
  const node=(parent,tag,text)=>{const n=document.createElement(tag); if(text!=null)n.textContent=text; parent.append(n);return n;};
  function field(form,label,type,options) {
    const wrapper=node(form,'label',label), el=node(wrapper,options?'select':'input');
    if(options)for(const [value,name] of options)el.add(new Option(name,value));
    else {el.type=type;el.required=true;}
    return el;
  }
  function colleague(form,label,without='') {
    const el=amcStaff.pick(form,label,{who:Object.keys(amcStaff.roles),without:without || ''});
    node(form,'small','Người nhận phải được cấp vai trò trong chiến dịch này. Hệ thống kiểm tra lại khi ghi.');
    return el;
  }
  const campaignPath=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/campaigns/'+encodeURIComponent(cid);
  const root=()=>campaignPath()+'/business-desk';
  function clear() {epoch++;salesOptions=[];serviceOptions=null;controls.replaceChildren();cases.replaceChildren();notice.textContent='';}
  function scope(t,r,rows,user,manualRefresh) {
    const same=t===tenant && r===membership && user===actor && rows.some(x=>x.id===cid);
    if(!same){clear();cid='';active='';}
    tenant=t;actor=user;membership=r;
    panel.hidden=!t || r==='client_viewer' || !rows.length;
    campaign.replaceChildren(new Option('Chọn chiến dịch',''),...rows.map(c=>new Option(c.name,c.id)));campaign.value=cid;
    // A workspace refresh can keep the membership but lose a campaign grant.
    if(same && cid && manualRefresh)load();
  }
  async function post(form,path,payload,advice=null) {
    const generation=epoch;
    const button=form.querySelector('button[type=submit]') || form.querySelector('button');button.disabled=true;
    try {await api(path,'POST',payload);if(generation===epoch)await load();}
    catch(e){
      if(generation!==epoch)return;
      if([401,403,404].includes(e.status)){
        await load();
        if(generation+1===epoch && cases.children.length)notice.textContent=e.message;
        return;
      }
      if(e.status===409 && ['sales','consultation','quotation'].includes(payload.kind)){
        if(payload.kind==='quotation')form.closest('article')?.dispatchEvent(new Event('quote-conflict'));
        // Another session may have withdrawn permission while this decision was open.
        try{
          const fresh=await api(root()+'/'+active+'/inbox');
          if(generation!==epoch)return;
          const item=fresh.items.find(x=>x.entity==='leads' && x.value.id===payload.rfq_id);
          if(!item || item.quote_blocked || item.value.revision!==payload.expected_revision){
            form.closest('article')?.dispatchEvent(new CustomEvent('rfq-evidence',{detail:'stale'}));
          }
          if((!item || item.quote_blocked) && await allowRedraw(form)){
            await load();return;
          }
          if(advice){
            await advice.refresh();
            if(generation!==epoch || !form.isConnected)return;
          }
        }catch{
          if(generation!==epoch)return;
          await load();return;
        }
      }
      notice.textContent=e.message;button.disabled=false;
      if(payload.kind==='quotation'){
        const box=form.closest('.rfq-quote');
        box.querySelector('[role=status]').textContent=e.status===409?
          'Không thể ghi. Đọc lại bàn giao, kiểm tra phiên bản và nguồn trước khi thử lại.':e.message;
        if(e.status===409)for(const btn of box.querySelectorAll('button'))btn.disabled=true;
      }
    }
  }
  async function allowRedraw(except) {
    const before=epoch;
    const ok=await mayLeave({within:panel,except});
    if(before!==epoch)return false;
    if(!ok){
      const filter=controls.querySelector('[data-desk-filter]');
      const lookup=controls.querySelector('[data-support-search]');
      if(filter && (filter.value!=='all' || lookup?.value)){
        if(lookup)lookup.value='';
        // The draft guard cannot focus a field while its card is hidden.
        const draft=[...cases.querySelectorAll('article[hidden] form input,article[hidden] form select')]
          .find(el=>!except?.contains(el) && (el.options ? el.selectedIndex>0 : el.type==='checkbox'?el.checked!==el.defaultChecked:el.value!==el.defaultValue));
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
  const factors={price:'Giá',timing:'Thời điểm',fit:'Mức độ phù hợp',supply:'Khả năng cung ứng',other:'Khác'};
  function feedbackFactor(form){
    return field(form,'Nhóm phản hồi cho Marketing',null,[['','Không phân loại (tùy chọn)'],...Object.entries(factors)]);
  }

  function showFeedback(content,feedback){
    if(!feedback?.length)return;
    const section=node(content,'section');section.className='report-feedback';
    node(section,'h4','Phản hồi cho Marketing');
    node(section,'p','Tính theo lần đóng đầu tiên. Phân loại của Sales chưa chứng minh nguyên nhân.');
    const list=node(section,'div');list.className='report-columns';
    for(const row of feedback){
      const item=node(list,'div');item.dataset.factor=row.code;
      node(item,'strong',factors[row.code]||'Chưa phân loại');
      node(item,'span',row.won+' thắng · '+row.lost+' thua');
      node(item,'p',row.next_check);
    }
  }

  function reconcile(sources,rows,money){
    if(!rows?.length)return;
    const issues={
      missing_session:['Thiếu phiên truy cập','Kiểm tra liên kết giữa yêu cầu và phiên truy cập.'],
      missing_action:['Thiếu hoạt động nguồn','Kiểm tra mã hoạt động ghi nhận trong phiên truy cập.'],
      plan_mismatch:['Khác kế hoạch','Đối chiếu kế hoạch của yêu cầu với kế hoạch của hoạt động.'],
      not_executed:['Hoạt động chưa chạy','Kiểm tra nhật ký thực hiện hoạt động.'],
      invalid_timeline:['Mốc thời gian không hợp lệ','Kiểm tra thứ tự chạy hoạt động, truy cập và gửi yêu cầu.']
    };
    const details=node(sources,'details');details.className='report-reconciliation';
    const count=rows.reduce((total,row)=>total+row.entry_count,0);
    node(details,'summary','Đối chiếu theo nguồn · '+count+' giao dịch');
    node(details,'p','Ròng = xác nhận + điều chỉnh − hoàn − hủy. Chỉ hiện nhóm có giao dịch trong kỳ.');
    for(const row of rows){
      const group=node(details,'div');group.dataset.gap=row.gap||'attributed';
      const issue=issues[row.gap];
      node(group,'strong',issue?issue[0]:'Hoạt động '+row.action_id);
      node(group,'span',row.entry_count+' giao dịch');
      if(issue)node(group,'p',issue[1]);
      const totals=node(group,'dl');totals.className='report-split';
      for(const [key,label] of [['sales_vnd','Đơn đã xác nhận'],['corrections_vnd','Điều chỉnh'],
        ['refunds_vnd','Hoàn tiền'],['cancellations_vnd','Hủy đơn'],['net_vnd','Doanh thu ròng']]){
        const cell=node(totals,'div');cell.dataset.amount=key;
        node(cell,'dt',label);node(cell,'dd',money(row.figures[key]));
      }
    }
  }

  const forecastBases={pipeline:'Cơ hội đang theo đuổi',contracts:'Hợp đồng',trend:'Xu hướng doanh thu'};
  const forecastAmount=n=>Number.isSafeInteger(n) && n>=0 && n<=9000000000000;
  const forecastMonth=month=>month.split('-').reverse().join('/');
  const forecastTime=s=>typeof s==='string' && Number.isFinite(Date.parse(s));
  function validForecast(data){
    if(!data || !/^[0-9]{4}-(0[1-9]|1[012])$/.test(data.month) || !forecastTime(data.cutoff_at) ||
       Date.parse(data.cutoff_at)!==Date.parse(data.month+'-01T00:00:00+07:00') ||
       !Number.isSafeInteger(data.revision) || data.revision<0 ||
       !['empty','pending','rejected','approved'].includes(data.status) ||
       typeof data.can_propose!=='boolean' || typeof data.can_review!=='boolean' ||
       (data.can_review && data.status!=='pending') ||
       (data.can_propose && !['empty','rejected'].includes(data.status)))return false;
    if(data.status==='empty')return data.revision===0 && data.proposal_id===null &&
      data.amount_vnd===null && data.basis===null && data.proposed_at===null && data.approved_at===null;
    return data.revision>0 && typeof data.proposal_id==='string' && !!data.proposal_id.trim() &&
      forecastAmount(data.amount_vnd) && Object.hasOwn(forecastBases,data.basis) &&
      forecastTime(data.proposed_at) && Date.parse(data.proposed_at)<Date.parse(data.cutoff_at) &&
      (data.status==='approved'?forecastTime(data.approved_at) && Date.parse(data.approved_at)>=Date.parse(data.proposed_at) &&
        Date.parse(data.approved_at)<Date.parse(data.cutoff_at):
        data.approved_at===null);
  }

  // The server determines next month and whether an independent decision is still possible.
  function openingForecast(){
    const generation=epoch, target=campaignPath()+'/revops/forecast';
    const box=node(controls,'details');box.id='desk-forecast';
    const heading=node(box,'summary','Dự báo doanh thu tháng tới');
    const output=node(box,'div');output.className='forecast-content';
    const status=node(box,'p');status.setAttribute('role','status');
    const refresh=node(box,'button','Đọc lại dự báo');refresh.type='button';refresh.className='secondary';
    let serial=0, busy=false;
    const live=id=>id===serial && generation===epoch && box.isConnected && box.open;
    const message=(text,error=false)=>{
      status.textContent=text;status.className=error?'forecast-error':'';
    };
    function reset(){
      serial++;output.replaceChildren();message('');
      box.dataset.state='idle';delete box.dataset.month;delete box.dataset.revision;
    }
    heading.onclick=async e=>{
      if(!box.open)return;
      e.preventDefault();
      if(!busy && await mayLeave({within:box}) && generation===epoch)box.open=false;
    };
    box.ontoggle=()=>{if(box.open)read();else reset();};
    refresh.onclick=async ()=>{
      if(!busy && await mayLeave({within:box}) && generation===epoch)read('reload');
    };
    async function denied(){
      reset();await load();
      if(epoch===generation+1)notice.textContent='Không còn quyền xem dự báo. '+notice.textContent;
    }
    async function read(reason,savedMonth){
      reset();
      const id=serial;
      box.dataset.state='loading';message('Đang đọc dự báo…');
      refresh.disabled=true;
      const abort=new AbortController(), timer=setTimeout(()=>abort.abort(),15000);
      try{
        const data=await api(target,'GET',null,false,abort.signal);
        if(!live(id))return;
        if(!validForecast(data))throw new Error();
        draw(data,id);
        box.dataset.state=data.status;box.dataset.month=data.month;box.dataset.revision=data.revision;
        const conflict=reason==='conflict';
        const changed=reason==='saved' && data.month!==savedMonth;
        message(changed?'Đã ghi nhận lệnh cho tháng '+forecastMonth(savedMonth)+'. Kỳ đã chuyển. Mở đối soát tháng đó để kiểm tra dự báo đã duyệt.':
          conflict?'Kỳ hoặc đề xuất đã thay đổi. Hãy kiểm tra lại trước khi tiếp tục.':
          reason==='saved'?'Đã ghi nhận. Đây là trạng thái mới nhất.':'',conflict);
        if(reason && document.activeElement===document.body)output.querySelector('h4').focus();
      }catch(e){
        if(!live(id))return;
        if([401,403,404].includes(e.status))return denied();
        output.replaceChildren();box.dataset.state='error';
        message((reason==='saved'?'Đã ghi nhận. ':'')+'Chưa tải được dự báo. Kiểm tra kết nối rồi chọn “Đọc lại dự báo”.',true);
      }finally{
        clearTimeout(timer);
        if(live(id))refresh.disabled=false;
      }
    }

    function draw(data,id){
      const pending=data.status==='pending', approved=data.status==='approved', rejected=data.status==='rejected';
      const top=node(output,'div');top.className='forecast-head';
      const scope=node(top,'div');
      node(scope,'span','Tài chính · Mô phỏng').className='amc-kicker';
      node(scope,'h4','Tháng '+forecastMonth(data.month)).tabIndex=-1;
      node(scope,'p',approved?'Đã khóa dự báo đầu kỳ.':'Duyệt trước '+quoteTime(data.cutoff_at));
      const steps=node(top,'ol');steps.setAttribute('aria-label','Tiến trình dự báo');
      const phase=approved?2:pending?1:0;
      ['Đề xuất','Xét duyệt','Đã chốt'].forEach((label,index)=>{
        const step=node(steps,'li',label);
        if(index===phase)step.setAttribute('aria-current','step');
        if(index<=phase)step.className='reached';
      });
      const body=node(output,'div');body.className='forecast-body';
      const copy=node(body,'div');
      const title=approved?'Dự báo đã duyệt':pending?'Đề xuất chờ duyệt':rejected?'Đề xuất đã bị từ chối':'Chưa có đề xuất';
      node(copy,'h5',title);
      if(data.status!=='empty'){
        node(copy,'strong',data.amount_vnd.toLocaleString('vi-VN')+' VND');
        node(copy,'p','Căn cứ · '+forecastBases[data.basis]);
        node(copy,'small','Lần cập nhật '+data.revision+' · Đề xuất lúc '+quoteTime(data.proposed_at));
      }
      if(approved){
        node(body,'p','Duyệt lúc '+quoteTime(data.approved_at)+'. Sang tháng, xem chênh lệch tại “Đối soát doanh thu theo tháng”.');
        return;
      }
      if(!data.can_propose && !data.can_review){
        node(body,'p','Chờ chủ không gian hoặc quản trị viên khác duyệt trước hạn.');
        return;
      }
      const editor=node(body,'form');editor.noValidate=true;
      let amount,basis,validate;
      if(data.can_propose){
        node(copy,'p',rejected?'Kiểm tra số tiền và căn cứ trước khi gửi lại.':'Nhập doanh thu ròng dự kiến. Người khác có quyền tài chính sẽ duyệt.');
        const amountError='forecast-amount-error', basisError='forecast-basis-error';
        amount=field(editor,'Doanh thu dự báo (VND)','text');
        amount.inputMode='numeric';amount.autocomplete='off';amount.required=true;
        amount.setAttribute('aria-describedby','forecast-limit '+amountError);
        node(editor,'small','Bắt buộc · Số nguyên từ 0 đến 9.000.000.000.000.').id='forecast-limit';
        const err=node(editor,'p');err.className='forecast-error';err.id=amountError;
        basis=field(editor,'Căn cứ dự báo',null,[['','Chọn căn cứ'],['pipeline','Cơ hội'],['contracts','Hợp đồng'],['trend','Xu hướng']]);
        basis.required=true;basis.setAttribute('aria-describedby','forecast-basis-detail '+basisError);
        const detail=node(editor,'small','Bắt buộc · Chọn nguồn đối chiếu.');
        detail.id='forecast-basis-detail';
        const reason=node(editor,'p');reason.className='forecast-error';reason.id=basisError;
        function check(control,warning,valid,text){
          warning.textContent=valid?'':text;
          if(valid)control.removeAttribute('aria-invalid');
          else control.setAttribute('aria-invalid','true');
          return valid;
        }
        const validAmount=()=>check(amount,err,/^[0-9]+$/.test(amount.value) && forecastAmount(Number(amount.value)),
          'Nhập số nguyên từ 0 đến 9.000.000.000.000, không có dấu phân cách.');
        const validBasis=()=>check(basis,reason,Object.hasOwn(forecastBases,basis.value),'Chọn căn cứ cho dự báo này.');
        amount.oninput=()=>{if(err.textContent)validAmount();};
        basis.onchange=()=>{
          detail.textContent=validBasis()?'Căn cứ đã chọn · '+forecastBases[basis.value]:'Bắt buộc';
        };
        validate=()=>{
          const ok=validAmount(), selected=validBasis();
          if(!ok || !selected)(ok?basis:amount).focus();
          return ok && selected;
        };
        node(editor,'button','Gửi đề xuất dự báo').value='propose';
      }else{
        node(editor,'p','Kiểm tra kỳ, số tiền và căn cứ. Duyệt xong không thể sửa.');
        node(editor,'button','Duyệt dự báo').value='approve';
        const reject=node(editor,'button','Từ chối đề xuất');reject.value='reject';reject.className='secondary';
      }
      let previous, request;
      editor.onsubmit=async e=>{
        e.preventDefault();
        if(!live(id) || busy || !e.submitter || (validate && !validate()))return;
        const step=e.submitter.value;
        const payload={month:data.month,expected_revision:data.revision,step};
        if(step==='propose'){
          payload.amount_vnd=Number(amount.value);payload.basis=basis.value;
        }else payload.proposal_id=data.proposal_id;
        const fingerprint=JSON.stringify(payload);
        if(previous!==fingerprint){
          previous=fingerprint;request={key:crypto.randomUUID(),...payload};
        }
        busy=true;editor.inert=true;refresh.disabled=true;message('Đang ghi dự báo…');
        const abort=new AbortController(), timer=setTimeout(()=>abort.abort(),15000);
        let reason='saved';
        try{
          const receipt=await api(target,'POST',request,false,abort.signal);
          if(!live(id))return;
          if(receipt.month!==data.month || receipt.step!==step || receipt.revision!==data.revision+1 ||
             receipt.status!==({propose:'pending',approve:'approved',reject:'rejected'})[step] ||
             !receipt.proposal_id || (step!=='propose' && receipt.proposal_id!==data.proposal_id))reason='conflict';
        }catch(e){
          if(!live(id))return;
          if([401,403,404].includes(e.status))return denied();
          if(e.status!==409){
            message(e.status===422?'Kiểm tra lại kỳ, số tiền và căn cứ trước khi gửi.':
              'Chưa rõ kết quả. Thử lại với cùng nội dung hoặc chọn “Đọc lại dự báo”.',true);
            return;
          }
          reason='conflict';
        }finally{
          clearTimeout(timer);busy=false;editor.inert=false;
          if(live(id))refresh.disabled=false;
        }
        if(live(id))read(reason,data.month);
      };
    }
  }

  // Monthly reports are read on demand. A campaign role alone never requests financial data.
  function monthlyReport(financial) {
    const generation=epoch, selected=cid;
    const path=financial?campaignPath()+'/revops':root()+'/'+active+'/revops';
    const box=node(controls,'details');box.className='desk-report';
    box.id=financial?'desk-revops':'desk-outcomes';
    const heading=node(box,'summary',financial?'Đối soát doanh thu theo tháng':'Kết quả cơ hội');
    const form=node(box,'form');form.dataset.unsaved='never';
    const year=field(form,'Năm đối soát',null,[]);
    const month=field(form,'Tháng đối soát',null,[]);
    const button=node(form,'button','Xem báo cáo');button.type='submit';
    const message=node(box,'p');message.setAttribute('role','status');
    const content=node(box,'div');content.className='report-content';
    let revision=0, latest='', writing=false, historyRequest=null, traceRequest=null, peakRequest=null;
    let orderView=null;
    year.disabled=month.disabled=true;

    function closeOrder(restore=false){
      if(!orderView)return;
      const {trigger,view,request}=orderView;
      orderView=null;request.abort();view.remove();
      trigger.setAttribute('aria-expanded','false');
      trigger.removeAttribute('aria-controls');
      if(restore)trigger.focus();
    }

    function chooseMonth(){
      for(const option of month.options)option.disabled=year.value+'-'+option.value>latest;
      if(month.selectedOptions[0]?.disabled)month.value=latest.slice(-2);
    }
    function updateCalendar(data){
      // Reopening last month's report after midnight must offer the new month without changing the selection.
      const parts=new Intl.DateTimeFormat('en',{timeZone:'Asia/Ho_Chi_Minh',year:'numeric',month:'2-digit'})
        .formatToParts(new Date(data.as_of));
      const date=Object.fromEntries(parts.map(p=>[p.type,p.value]));
      latest=date.year+'-'+date.month;
      if(year.options[0]?.value!==date.year){
        year.replaceChildren();
        for(let y=Number(date.year);y>=2000;y--)year.add(new Option(y,y));
      }
      if(!month.options.length){
        for(let m=1;m<=12;m++){
          const key=String(m).padStart(2,'0');
          month.add(new Option(key,key));
        }
      }
      year.value=data.month.slice(0,4);month.value=data.month.slice(-2);
      year.disabled=month.disabled=false;
      chooseMonth();
    }
    function clearReport(){
      revision++;
      historyRequest?.abort();historyRequest=null;peakRequest?.abort();peakRequest=null;
      traceRequest?.abort();traceRequest=null;closeOrder();
      content.replaceChildren();
      delete box.dataset.month;
      box.dataset.state='idle';
      message.textContent='';
    }
    function protectClose(details,title){
      title.onclick=async e=>{
        if(!details.open || !details.querySelector('.service-order form'))return;
        e.preventDefault();
        if(!writing && await mayLeave({within:details}) && details.isConnected)details.open=false;
      };
    }
    protectClose(box,heading);
    form.onchange=async ()=>{
      if(writing)return;
      const previous=box.dataset.month;
      if(previous && !await mayLeave({within:content})){
        year.value=previous.slice(0,4);month.value=previous.slice(-2);chooseMonth();return;
      }
      clearReport();chooseMonth();
      message.textContent='Chọn “Xem báo cáo” để đọc kỳ đã chọn.';
    };
    form.onsubmit=async e=>{
      e.preventDefault();
      if(!writing && await mayLeave({within:content}) && box.isConnected)read();
    };
    box.ontoggle=()=>{if(box.open)read();else clearReport();};

    async function denied(){
      await load();
      if(epoch===generation+1)notice.textContent='Không còn quyền xem báo cáo. '+notice.textContent;
    }
    async function read(restore){
      clearReport();
      const current=revision, period=latest?year.value+'-'+month.value:'';
      const valid=()=>generation===epoch && revision===current && box.open && box.isConnected;
      box.dataset.state='loading';
      message.textContent='Đang đọc báo cáo…';
      try{
        const data=await api(path+(period?'?month='+encodeURIComponent(period):''));
        if(!valid())return;
        if(data.campaign_id!==selected || (period && data.month!==period))throw new Error();
        updateCalendar(data);
        draw(data,restore);
        message.textContent=(data.status==='running'?'Kỳ đang diễn ra':'Kỳ đã kết thúc')+' · Dữ liệu mô phỏng đến '+quoteTime(data.as_of);
        box.dataset.month=data.month;box.dataset.state='ready';
      }catch(e){
        if(!valid())return;
        clearReport();box.dataset.state='error';
        if([401,403,404].includes(e.status))return denied();
        message.textContent=e.status===422?'Chọn tháng không muộn hơn tháng hiện tại.':
          'Chưa đọc được báo cáo. Kiểm tra kết nối rồi chọn “Xem báo cáo” để thử lại.';
      }
    }

    function draw(data,restore){
      const money=n=>Number.isSafeInteger(n)?n.toLocaleString('vi-VN')+' VND':'—';
      const rate=data.win_rate==null?'—':(100*data.win_rate).toLocaleString('vi-VN',{maximumFractionDigits:2})+'%';
      const grid=node(content,'dl');grid.className='report-totals';
      function metric(parent,key,title,value){
        const row=node(parent,'div');row.dataset.metric=key;
        node(row,'dt',title);node(node(row,'dd'),'span',value);return row;
      }
      if(financial){
        const net=metric(grid,'net_vnd','Doanh thu ròng',money(data.figures.net_vnd));
        if(data.figures.net_vnd==null)node(net.querySelector('dd'),'small','Chưa có giao dịch');
        if(data.recorded_late)node(net.querySelector('dd'),'small',data.recorded_late+' chứng từ ghi muộn');
      }
      metric(grid,'closed','Cơ hội đã đóng',data.closed);
      const share=metric(grid,'win_rate','Tỷ lệ thắng',rate);
      node(share.querySelector('dd'),'small',data.closed?data.won+' thắng · '+data.lost+' thua':'Chưa có cơ hội đóng');
      if(financial){
        forecastHistory(data,money);
        const ledger=node(content,'details');
        node(ledger,'summary','Giao dịch, dự báo và mốc tham chiếu');
        const columns=node(ledger,'div');columns.className='report-columns';
        function group(title){
          const section=node(columns,'section');
          node(section,'h4',title);
          return node(section,'dl');
        }
        const cash=group('Giao dịch trong tháng');
        for(const [key,label] of [['sales_vnd','Đơn đã xác nhận'],['corrections_vnd','Điều chỉnh'],
          ['refunds_vnd','Hoàn tiền'],['cancellations_vnd','Hủy đơn']]){
          metric(cash,key,label,money(data.figures[key]));
        }
        node(cash.parentElement,'p',data.figures.net_vnd==null?'Chưa ghi nhận giao dịch trong tháng.':
          'Trừ hoàn và hủy vào tháng phát sinh.');
        const forecast=data.forecast, prior=forecast.previous_month.split('-').reverse().join('/');
        const opening=data.opening_forecast;
        const approved=group('Dự báo đầu kỳ đã duyệt');
        const verified=opening?.status==='approved' && forecastAmount(opening.amount_vnd) &&
          Object.hasOwn(forecastBases,opening.basis) && forecastTime(opening.approved_at);
        const delta=metric(grid,'opening_variance_vnd','Thực tế trừ dự báo',money(verified?opening.variance_vnd:null));
        node(delta.querySelector('dd'),'small',verified?'Đã duyệt · '+money(opening.amount_vnd):
          opening?.status==='missing'?'Chưa có dự báo được duyệt':'Chưa xác minh được dự báo');
        if(verified){
          metric(approved,'opening_vnd','Doanh thu dự báo',money(opening.amount_vnd));
          node(approved.parentElement,'p',forecastBases[opening.basis]+' · Duyệt lúc '+quoteTime(opening.approved_at));
          if(opening.variance_vnd==null)node(approved.parentElement,'p','Chưa có doanh thu để tính chênh lệch.');
        }else node(approved.parentElement,'p',opening?.status==='missing'?
          'Kỳ này chưa có dự báo được duyệt trước hạn.':'Chưa xác minh được dự báo đã duyệt cho kỳ này.');
        const compare=group('Mốc tham chiếu');
        for(const [key,label] of [['forecast_vnd','Mốc đầu kỳ'],['variance_vnd','Thực tế trừ mốc'],
          ['previous_forecast_vnd','Mốc '+prior],['previous_actual_vnd','Thực tế '+prior]]){
          metric(compare,key,label,money(forecast[key]));
        }
        node(compare.parentElement,'p','Tự tính từ doanh thu ròng tháng trước đã ghi nhận khi mở kỳ.');
        const sources=node(content,'section');
        const sourceTotals=node(sources,'details');
        const gaps=data.unattributed_entries;
        node(sourceTotals,'summary','Nguồn doanh thu và chi phí'+(gaps?' · '+gaps+' giao dịch chưa rõ nguồn':''));
        const split=node(sourceTotals,'dl');split.className='report-split';
        metric(split,'attributed_vnd','Doanh thu ròng có nguồn',money(data.attributed_vnd));
        metric(split,'unattributed_vnd','Ròng chưa rõ nguồn',money(data.unattributed_vnd));
        metric(split,'unattributed_entries','Số giao dịch chưa rõ nguồn',data.unattributed_entries);
        metric(split,'cost_vnd','Chi phí hoạt động mô phỏng',money(data.cost_vnd));
        if(data.sources.length){
          const details=node(sourceTotals,'details');
          node(details,'summary','Theo từng hoạt động · '+data.sources.length);
          const list=node(details,'ul');
          for(const entry of data.sources){
            const li=node(list,'li');
            node(li,'strong','Hoạt động '+entry.action_id);
            node(li,'p','Doanh thu ròng '+money(entry.net_vnd)+' · Chi phí '+money(entry.cost_vnd));
          }
        }
        reconcile(sources,data.reconciliation,money);
        node(sourceTotals,'p','Chỉ tính hoạt động đã chạy, chưa gồm nhân công. Nguồn chưa chứng minh tác động của Marketing. “—” là thiếu dữ liệu.');
        if(data.service_cost)serviceCosts(data,metric,money,restore);
      }
      if(financial && data.feedback?.length){
        const feedback=node(content,'details');
        node(feedback,'summary','Phản hồi cho Marketing · '+data.feedback.length+' nhóm');
        showFeedback(feedback,data.feedback);
      }else showFeedback(content,data.feedback);
      if(data.recommendations.length){
        const next=node(content,'section');next.className='report-next';
        node(next,'h4','Việc cần xem xét');
        const [first,...more]=data.recommendations;
        node(next,'p',first);
        if(more.length){
          const details=node(next,'details');
          node(details,'summary','Xem thêm '+more.length+' đề xuất');
          const list=node(details,'ul');
          for(const suggestion of more)node(list,'li',suggestion);
        }
      }
    }

    function forecastHistory(data,money){
      const current=revision, end=data.month;
      const section=node(content,'details');section.className='forecast-history';
      const title=node(section,'summary','Lịch sử dự báo đến '+forecastMonth(end));
      const note=node(section,'p');note.setAttribute('role','status');
      const body=node(section,'div');
      const states={approved:'Đã duyệt',rejected:'Từ chối',expired:'Quá hạn',missing:'Chưa đề xuất'};
      const amounts=[['amount_vnd','Đề xuất'],['net_vnd','Doanh thu ròng'],['variance_vnd','Chênh lệch']];
      const valid=()=>generation===epoch && current===revision && box.open && section.open && section.isConnected;

      // Require consecutive campaign periods and keep an unapproved amount out of the variance.
      function verified(result,anchor=end){
        const [y,m]=anchor.split('-').map(Number), count=Math.min(6,(y-2000)*12+m);
        return result?.campaign_id===selected && result.month===anchor && Array.isArray(result.months) && result.months.length===count &&
          result.months.every((row,index)=>{
            const period=new Date(Date.UTC(y,m-1-index,1)).toISOString().slice(0,7);
            if(row?.month!==period || typeof row.status!=='string' || !Object.hasOwn(states,row.status) || !Number.isSafeInteger(row.revision) ||
              !(row.net_vnd===null || Number.isSafeInteger(row.net_vnd)))return false;
            if(row.status==='missing')return row.revision===0 && row.amount_vnd===null && row.basis===null &&
              row.proposed_at===null && row.approved_at===null && row.variance_vnd===null;
            if(row.revision<1 || !forecastAmount(row.amount_vnd) || typeof row.basis!=='string' || !Object.hasOwn(forecastBases,row.basis) ||
              !forecastTime(row.proposed_at))return false;
            if(row.status!=='approved')return row.approved_at===null && row.variance_vnd===null;
            return forecastTime(row.approved_at) && (row.net_vnd===null?row.variance_vnd===null:
              Number.isSafeInteger(row.variance_vnd) && row.variance_vnd===row.net_vnd-row.amount_vnd);
          });
      }

      // The history request can cross midnight. Match the report's period and recompute
      // from the returned rows before showing a total, including the most recent tie.
      function verifiedAnalysis({analysis,months}){
        if(!analysis || !['running','ended'].includes(data.status))return false;
        const closed=months.slice(data.status==='running'?1:0);
        const compared=closed.filter(row=>row.variance_vnd!==null);
        const values=compared.map(row=>row.variance_vnd);
        const above=values.filter(v=>v>0).length, below=values.filter(v=>v<0).length;
        const absolute=values.reduce((sum,v)=>sum+Math.abs(v),0);
        const peak=Math.max(0,...values.map(Math.abs));
        const largest=peak?compared.find(row=>Math.abs(row.variance_vnd)===peak).month:null;
        return Number.isSafeInteger(absolute) && analysis.closed_count===closed.length &&
          analysis.compared_count===values.length && analysis.above_count===above && analysis.below_count===below &&
          analysis.on_target_count===values.length-above-below && analysis.largest_month===largest &&
          analysis.net_variance_vnd===(values.length?values.reduce((sum,v)=>sum+v,0):null) &&
          analysis.absolute_error_vnd===(values.length?absolute:null);
      }

      function summarize(rows,a){
        if(!a.compared_count){
          node(body,'p',a.closed_count?'Chưa có tháng đã kết thúc đủ dữ liệu để so sánh.':
            'Chưa có tháng nào kết thúc.').className='variance-empty';
          return 0;
        }
        const list=node(body,'dl');list.className='variance-summary';
        list.setAttribute('aria-label','Sai lệch dự báo các tháng đã kết thúc');
        function figure(label,value,hint){
          const pair=node(list,'div');
          node(pair,'dt',label);
          const amount=node(pair,'dd');
          node(amount,'bdi',value);
          if(hint)node(amount,'small',hint);
        }
        const signed=n=>(n>0?'+':'')+money(n);
        figure('Chênh lệch ròng',signed(a.net_variance_vnd),
          'So '+a.compared_count+'/'+a.closed_count+' tháng đã kết thúc');
        figure('Tổng sai lệch tuyệt đối',money(a.absolute_error_vnd),
          a.above_count+' vượt · '+a.below_count+' hụt · '+a.on_target_count+' khớp');
        if(!a.largest_month)return 0;
        const largest=rows.find(row=>row.month===a.largest_month);
        figure('Lệch nhiều nhất · '+forecastMonth(largest.month),signed(largest.variance_vnd));
        return Math.abs(largest.variance_vnd);
      }

      // The signed amount remains the accessible value. The common scale excludes the running month.
      function bar(cell,variance,peak){
        const graphic=document.createElementNS('http://www.w3.org/2000/svg','svg');
        graphic.setAttribute('aria-hidden','true');
        graphic.setAttribute('viewBox','0 0 100 10');
        graphic.setAttribute('preserveAspectRatio','none');
        const width=Math.abs(variance)/peak*50;
        const mark=document.createElementNS(graphic.namespaceURI,'rect');
        mark.setAttribute('x',variance<0?50-width:50);
        mark.setAttribute('width',width);
        mark.setAttribute('y',2);
        mark.setAttribute('height',6);
        mark.setAttribute('rx',1);
        const zero=document.createElementNS(graphic.namespaceURI,'path');
        zero.setAttribute('d','M50 0V10');
        graphic.append(mark,zero);
        cell.append(graphic);
      }

      const kinds={sale:'Xác nhận đơn',correction:'Điều chỉnh',refund:'Hoàn tiền',cancellation:'Hủy đơn'};
      const ref=id=>typeof id==='string' && /^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$/.test(id);
      const localMonth=iso=>forecastTime(iso) && /(Z|[+-]\d\d:\d\d)$/.test(iso) &&
        new Date(Date.parse(iso)+7*3600000).toISOString().slice(0,7);

      // Check every page against the visible decision. Never join two revisions of a ledger.
      function tracePage(page,item,last,seen){
        const count=page?.entry_count, rows=page?.entries;
        if(!page || page.campaign_id!==selected || page.month!==item.month || page.revision!==item.revision ||
          page.amount_vnd!==item.amount_vnd || page.net_vnd!==item.net_vnd || page.variance_vnd!==item.variance_vnd ||
          !Number.isSafeInteger(count) || count<1 || page.offset!==seen.size ||
          !Number.isSafeInteger(page.late_count) || page.late_count<0 || page.late_count>count ||
          typeof page.snapshot!=='string' || !/^[0-9a-f]{64}$/.test(page.snapshot) ||
          (last && (last.snapshot!==page.snapshot || last.entry_count!==count || last.late_count!==page.late_count)) ||
          !Array.isArray(rows) || rows.length!==Math.min(10,count-seen.size))return false;
        let balance=last?.balance??-item.amount_vnd;
        let late=last?.lateSeen??0;
        for(const entry of rows){
          const amount=entry?.amount_vnd, recorded=localMonth(entry?.recorded_at);
          if(!ref(entry?.receipt_id) || seen.has(entry.receipt_id) || !ref(entry.rfq_id) ||
            typeof entry.kind!=='string' || !Object.hasOwn(kinds,entry.kind) || !amount || !Number.isSafeInteger(amount) ||
            (entry.kind!=='correction' && (entry.kind==='sale')!==(amount>0)) ||
            typeof entry.sale_month!=='string' || !/^\d{4}-(0[1-9]|1[0-2])$/.test(entry.sale_month) ||
            entry.sale_month>item.month || (entry.kind==='sale' && entry.sale_month!==item.month) ||
            localMonth(entry.occurred_at)!==item.month || !recorded || entry.late!==(recorded>item.month))return false;
          balance+=amount;
          if(!Number.isSafeInteger(balance) || entry.running_variance_vnd!==balance)return false;
          seen.add(entry.receipt_id);
          if(entry.late)late++;
        }
        if(late>page.late_count || (seen.size<count?page.next_offset!==seen.size:
          page.next_offset!==null || balance!==item.variance_vnd || late!==page.late_count))return false;
        return {snapshot:page.snapshot,entry_count:count,late_count:page.late_count,next_offset:page.next_offset,
          balance,lateSeen:late};
      }

      // Keep the monthly drill-down and the six-month comparison on the same exact arithmetic.
      const wireAmount=x=>Number.isSafeInteger(Number(x))?Number(x):String(x);
      function orderMetrics(n0,s0,n1,s1){
        const round=(x,n)=>(x+(x<0n?-n:n)/2n)/n;
        const both=n0>0n && n1>0n;
        const volume=both?round((n1-n0)*s0,n0):null;
        return {
          previous_count:Number(n0),count:Number(n1),count_delta:Number(n1-n0),
          previous_average_vnd:n0?Number(round(s0,n0)):null,average_vnd:n1?Number(round(s1,n1)):null,
          average_delta_vnd:both?Number(round(s1*n0-s0*n1,n0*n1)):null,
          volume_effect_vnd:both?wireAmount(volume):null,average_effect_vnd:both?wireAmount(s1-s0-volume):null
        };
      }

      const adjustmentNames={refund:'Hoàn tiền',cancellation:'Hủy đơn',
        correction_down:'Sửa giá giảm',correction_up:'Sửa giá tăng'};

      let resetPeakOrders;
      function openTrace(item,trigger,host,prior,windowPair=null){
        const previous=body.querySelector('.trace-trigger[aria-expanded=true]');
        traceRequest?.abort();traceRequest=null;closeOrder();
        previous?.setAttribute('aria-expanded','false');
        host.replaceChildren();
        if(previous===trigger)return;
        trigger.setAttribute('aria-expanded','true');
        const panel=node(host,'section');panel.className='forecast-trace';
        const head=node(panel,'div');head.className='trace-head';
        const heading=node(head,'h4','Bút toán · '+forecastMonth(item.month));heading.tabIndex=-1;
        const close=node(head,'button','Đóng');close.className='secondary';close.type='button';
        close.onclick=()=>{openTrace(item,trigger,host,prior);trigger.focus();};
        panel.onkeydown=e=>{
          if(e.key!=='Escape')return;
          e.preventDefault();
          if(orderView?.trigger.parentElement.contains(e.target))closeOrder(true);
          else close.click();
        };
        const figures=node(panel,'dl'), summaries=node(panel,'div'), entries=node(panel,'ol');
        summaries.className='trace-summaries';
        const status=node(panel,'p');status.setAttribute('role','status');status.tabIndex=-1;
        const next=node(panel,'button');next.className='secondary';next.type='button';
        const signed=n=>(n>0?'+':'')+money(n);
        const seen=new Set(), grouped=new Map();
        let last=null, ranking=null;
        const byReduction=(a,b)=>a.net_vnd-b.net_vnd || (a.rfq_id===b.rfq_id?0:a.rfq_id<b.rfq_id?-1:1);

        const categories={sale:'Bán hàng',...adjustmentNames};
        const totals=Object.fromEntries(Object.keys(categories).map(k=>[k,{count:0,net:0}]));
        let adjustments, comparison;

        function matchesWindow(period){
          const point=windowPair.recent.months.concat(windowPair.previous.months).find(p=>p.month===period.month);
          if(!point)return true; // The adjacent baseline may predate both windows.
          const expected=windowPair.impact.adjustments,groups=period.adjustments;
          return groups.sale.entry_count===point.count && groups.sale.net_vnd===point.sales_vnd &&
            Object.keys(adjustmentNames).every(k=>groups[k].net_vnd===expected[k].by_month_vnd[period.month]);
        }

        function verifiedAdjustments(page){
          for(const row of page.entries){
            const kind=row.kind==='correction'?(row.amount_vnd>0?'correction_up':'correction_down'):row.kind;
            const group=totals[kind];
            group.count++;group.net+=row.amount_vnd;
            if(!Number.isSafeInteger(group.net))return false;
          }
          return validGroups(page,adjustments,totals);
        }

        function validGroups(period,groups,loadedGroups){
          if(!groups || Object.keys(groups).length!==Object.keys(categories).length)return false;
          let count=0,net=0;
          for(const key of Object.keys(categories)){
            const loaded=loadedGroups?.[key] || {count:0,net:0};
            const part=groups[key];
            if(!Number.isSafeInteger(part?.entry_count) || !Number.isSafeInteger(part.net_vnd))return false;
            const remaining=part.entry_count-loaded.count;
            const sign=key==='sale' || key==='correction_up'?1:-1;
            const pending=(part.net_vnd-loaded.net)*sign;
            // Unseen receipts have the same sign and contribute at least one đồng each.
            if(remaining<0 || pending < remaining || (!remaining && pending!==0))return false;
            count+=part.entry_count;net+=part.net_vnd;
            if(!Number.isSafeInteger(net))return false;
          }
          return count===period.entry_count && net===period.net_vnd && Number.isSafeInteger(net-groups.sale.net_vnd);
        }

        const compareKeys=Object.keys(categories).filter(key=>key!=='sale');
        function verifiedOrders(c){
          const metrics=c.order_metrics;
          if(!metrics)return false;
          // The groups have safe integer inputs, but their cross-products can exceed 2^53.
          const n0=BigInt(c.adjustments.sale.entry_count),n1=BigInt(adjustments.sale.entry_count);
          const s0=BigInt(c.adjustments.sale.net_vnd),s1=BigInt(adjustments.sale.net_vnd);
          const expected=orderMetrics(n0,s0,n1,s1);
          return Object.entries(expected).every(([key,value])=>metrics[key]===value);
        }

        function verifiedComparison(c){
          // The oldest visible row can have a predecessor outside the six-month window.
          if(c===null)return !prior || prior.variance_vnd===null;
          const [y,m]=item.month.split('-').map(Number);
          const month=new Date(Date.UTC(y,m-2,1)).toISOString().slice(0,7);
          if(!c || month < '2000-01' || c.month!==month || !Number.isSafeInteger(c.revision) || c.revision<1 ||
            !forecastAmount(c.amount_vnd) || !Number.isSafeInteger(c.entry_count) || c.entry_count<1 ||
            !validGroups(c,c.adjustments) || !c.changes || Object.keys(c.changes).length!==compareKeys.length)return false;
          if(prior && (prior.variance_vnd===null ||
            ['month','revision','net_vnd','amount_vnd'].some(key=>prior[key]!==c[key])))return false;
          if(!Number.isSafeInteger(c.sales_delta_vnd) || c.sales_delta_vnd!==adjustments.sale.net_vnd-c.adjustments.sale.net_vnd ||
            !Number.isSafeInteger(c.net_delta_vnd) || c.net_delta_vnd!==item.net_vnd-c.net_vnd ||
            !Number.isSafeInteger(c.delta_vnd) || c.sales_delta_vnd+c.delta_vnd!==c.net_delta_vnd)return false;
          return verifiedOrders(c) && compareKeys.every(key=>Number.isSafeInteger(c.changes[key]) &&
            c.changes[key]===adjustments[key].net_vnd-c.adjustments[key].net_vnd) &&
            c.delta_vnd===(item.net_vnd-adjustments.sale.net_vnd)-(c.net_vnd-c.adjustments.sale.net_vnd);
        }

        function showNetChange(c){
          if(!c)return;
          const block=node(summaries,'details');block.className='trace-net-change';
          const title=node(block,'summary');
          node(title,'strong','Doanh thu ròng so với '+forecastMonth(c.month));
          node(title,'bdi',signed(c.net_delta_vnd));
          const peak=Math.max(Math.abs(c.sales_delta_vnd),Math.abs(c.delta_vnd));
          for(const [name,value] of [['Bán hàng',c.sales_delta_vnd],['Điều chỉnh',c.delta_vnd]]){
            const row=node(block,'div');row.className='comparison-row';
            node(row,'span',name);node(row,'bdi',signed(value));
            if(peak)bar(row,value,peak);
          }
          const m=c.order_metrics;
          const count=n=>n.toLocaleString('vi-VN');
          const average=n=>n===null?'—':money(n);
          const grid=node(block,'div');grid.className='order-metrics';
          function metric(key,label,previous,current,delta,effect){
            const cell=node(grid,'div');cell.dataset.metric=key;
            const row=node(cell,'div');row.className='adjustment-row';
            node(row,'span',label);node(row,'bdi',delta);
            node(cell,'small',previous+' → '+current);
            if(effect!==null && m.count_delta!==0){
              const value=BigInt(effect);
              node(cell,'small','Tác động bán hàng '+(value>0n?'+':'')+value.toLocaleString('vi-VN')+' VND');
            }
          }
          metric('orders','Số đơn bán',count(m.previous_count),count(m.count),
            (m.count_delta>0?'+':'')+count(m.count_delta),m.volume_effect_vnd);
          metric('average','Bình quân/đơn',average(m.previous_average_vnd),average(m.average_vnd),
            m.average_delta_vnd===null?'—':signed(m.average_delta_vnd),m.average_effect_vnd);
          if(m.average_delta_vnd!==null && m.average_vnd-m.previous_average_vnd!==m.average_delta_vnd)
            node(grid.lastElementChild,'small','Chênh lệch tính trước khi làm tròn.');
        }

        function showComparison(c){
          if(!c)return;
          const keys=compareKeys.filter(k=>adjustments[k].entry_count || c.adjustments[k].entry_count);
          if(!keys.length)return;
          const size=k=>Math.abs(c.changes[k]);
          keys.sort((a,b)=>size(b)-size(a));
          const block=node(summaries,'details');block.className='trace-comparison';
          const title=node(block,'summary');
          node(title,'strong','Điều chỉnh so với '+forecastMonth(c.month));
          node(title,'bdi',signed(c.delta_vnd));
          title.setAttribute('aria-label','Điều chỉnh ròng so với '+forecastMonth(c.month)+' · '+signed(c.delta_vnd));
          node(block,'small','Tác động đến doanh thu');
          for(const k of keys){
            const row=node(block,'div');row.className='comparison-row';row.dataset.kind=k;
            row.title=forecastMonth(c.month)+' · '+signed(c.adjustments[k].net_vnd)+' → '+forecastMonth(item.month)+' · '+signed(adjustments[k].net_vnd);
            const peak=size(k)>0 && size(k)===size(keys[0]);
            node(row,peak?'strong':'span',categories[k]);
            node(row,'bdi',signed(c.changes[k]));
            if(size(keys[0]))bar(row,c.changes[k],size(keys[0]));
          }
        }

        function showAdjustments(page){
          if(adjustments.sale.entry_count===page.entry_count)return;
          const block=node(summaries,'details');block.className='trace-adjustments';
          const title=node(block,'summary');node(title,'strong','Điều chỉnh ròng');
          node(title,'bdi',signed(item.net_vnd-adjustments.sale.net_vnd));
          for(const [key,label] of Object.entries(categories)){
            const part=adjustments[key];
            if(!part.entry_count)continue;
            const row=node(block,'div');row.className='adjustment-row';row.dataset.kind=key;
            node(row,'span',label+' · '+part.entry_count);
            node(row,'bdi',signed(part.net_vnd));
          }
        }

        // The first page ranks the entire month. An order's anchor can be on a later page.
        function verifiedReductions(page){
          if(!ranking || !Array.isArray(ranking.orders))return false;
          const {order_count:count,largest_count:ties,net_vnd:total,orders}=ranking;
          if(![count,ties,total].every(Number.isSafeInteger) || count<0 || count>page.entry_count ||
            orders.length!==Math.min(count,3) || ties>count || total>item.net_vnd ||
            (count?ties<1 || total>=0:ties!==0 || total!==0))return false;
          // Every negative order needs at least one decrease, even beyond the first page.
          const decreases=[adjustments.refund,adjustments.cancellation,adjustments.correction_down];
          if(count>decreases.reduce((n,r)=>n+r.entry_count,0) || total<decreases.reduce((n,r)=>n+r.net_vnd,0))return false;
          const ids=new Set(), receipts=new Set();
          let slots=page.entry_count-seen.size, late=page.late_count-page.lateSeen, sum=0, pendingNet=0;
          for(const [index,row] of orders.entries()){
            if(!ref(row?.rfq_id) || ids.has(row.rfq_id) || receipts.has(row.receipt_id) ||
              !ref(row.receipt_id) || !/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(row.receipt_id) ||
              typeof row.sale_month!=='string' || !/^\d{4}-(0[1-9]|1[0-2])$/.test(row.sale_month) || row.sale_month>=item.month ||
              ![row.net_vnd,row.entry_count,row.late_count].every(Number.isSafeInteger) || row.net_vnd>=0 ||
              row.entry_count<1 || row.entry_count>page.entry_count || row.late_count<0 || row.late_count>row.entry_count ||
              (index && byReduction(orders[index-1],row)>=0) || (index<ties)!==(row.net_vnd===orders[0].net_vnd))return false;
            ids.add(row.rfq_id);receipts.add(row.receipt_id);sum+=row.net_vnd;
            const known=grouped.get(row.rfq_id) || [];
            if(known.length?known[0].receipt_id!==row.receipt_id || known.some(r=>r.sale_month!==row.sale_month):
              seen.has(row.receipt_id))return false;
            const pending=row.entry_count-known.length, delayed=row.late_count-known.filter(r=>r.late).length;
            const difference=row.net_vnd-known.reduce((n,r)=>n+r.amount_vnd,0);
            if(delayed<0 || delayed>pending || (pending===0 && difference) || (pending===1 && !difference) ||
              (pending && known.at(-1)?.kind==='cancellation'))return false;
            slots-=pending;late-=delayed;pendingNet+=difference;
          }
          if(late<0 || late>slots || adjustments.sale.entry_count-totals.sale.count>slots)return false;
          const unlisted=[...grouped].filter(([id,rows])=>!ids.has(id) && rows[0].sale_month<item.month);
          if(count>orders.length+unlisted.length+slots)return false;
          const extra=count-orders.length, tied=Math.max(0,ties-orders.length);
          if(extra){
            const rest=total-sum-tied*orders[0].net_vnd;
            const floor=orders.at(-1).net_vnd+(ties>=orders.length?1:0);
            if(rest>-(extra-tied) || rest<(extra-tied)*floor)return false;
          }else if(sum!==total)return false;
          if(slots)return true;

          // All remaining receipts belong to ranked orders. Unlisted order totals are already final.
          if(page.balance+pendingNet!==item.variance_vnd)return false;
          const negative=[...orders];
          for(const [rfq_id,rows] of unlisted){
            const net_vnd=rows.reduce((n,r)=>n+r.amount_vnd,0);
            if(net_vnd<0)negative.push({rfq_id,net_vnd});
          }
          negative.sort(byReduction);
          return negative.length===count && negative.reduce((n,r)=>n+r.net_vnd,0)===total &&
            negative.filter(r=>r.net_vnd===negative[0].net_vnd).length===ties &&
            orders.every((r,i)=>byReduction(r,negative[i])===0);
        }

        function showReductions(){
          const {orders,order_count:count,largest_count:ties}=ranking;
          if(!count)return;
          const list=node(summaries,'details');list.className='trace-reductions';
          const label=node(list,'summary');
          node(label,'strong','Giảm ròng lớn nhất'+(ties>1?' · '+ties+' đơn đồng mức':''));
          node(label,'bdi',signed(orders[0].net_vnd));
          if(count>1)node(list,'small','Tổng '+count+' đơn · '+signed(ranking.net_vnd)+
            (count>orders.length?' · Hiện '+orders.length+'/'+count:''));
          const short=id=>id.length>20?id.slice(0,8)+'…'+id.slice(-6):id;
          for(const row of orders){
            const line=node(list,'div');line.className='reduction-row';
            const button=node(line,'button');button.className='reduction-trigger';button.type='button';
            button.dataset.rfqId=row.rfq_id;
            button.setAttribute('aria-expanded','false');
            const amount=signed(row.net_vnd);
            button.setAttribute('aria-label','Đối chiếu đơn '+row.rfq_id+' · '+amount);
            const id=row.rfq_id;
            const unique=orders.every(other=>other===row || short(other.rfq_id)!==short(id));
            node(button,'span','Đơn '+(unique?short(id):id)).title=id;
            node(button,'bdi',amount);
            if(orders.length>1){
              // Relative to the largest decline, not the campaign net (which may be zero).
              const bar=document.createElementNS('http://www.w3.org/2000/svg','svg');
              bar.setAttribute('aria-hidden','true');
              const fill=document.createElementNS(bar.namespaceURI,'rect');
              fill.setAttribute('width',row.net_vnd/orders[0].net_vnd*100+'%');
              fill.setAttribute('height','100%');
              bar.append(fill);button.append(bar);
            }
            button.onclick=()=>orderView?.trigger===button?closeOrder(true):readOrder(list,button,row);
          }
          list.ontoggle=()=>{if(!list.open && orderView && list.contains(orderView.trigger))closeOrder();};
        }

        // The order can start before the visible forecast window. Only months with receipts are returned.
        function verifiedOrder(result,entry){
          if(!result || result.campaign_id!==selected || result.month!==item.month || result.snapshot!==last.snapshot ||
            result.receipt_id!==entry.receipt_id || result.rfq_id!==entry.rfq_id || result.sale_month!==entry.sale_month ||
            result.current_month!==latest || !Array.isArray(result.months) || result.months[0]?.month!==entry.sale_month)return false;
          let prior='', balance=0, count=0, late=0, selectedMonth;
          for(const row of result.months){
            if(typeof row?.month!=='string' || !/^\d{4}-(0[1-9]|1[0-2])$/.test(row.month) ||
              row.month<=prior || row.month>latest)return false;
            const {sales_vnd:sale,corrections_vnd:delta,refunds_vnd:refund,cancellations_vnd:cancel}=row;
            if(![sale,delta,refund,cancel,row.net_vnd,row.entry_count,row.late_count].every(Number.isSafeInteger) ||
              (prior?sale!==0:sale<=0) || refund<0 || cancel<0 || sale+delta-refund-cancel!==row.net_vnd ||
              row.entry_count<1 || (row.entry_count===1 && !row.net_vnd) ||
              row.entry_count<[sale,delta,refund,cancel].filter(Boolean).length ||
              row.late_count<0 || row.late_count>row.entry_count || (row.month===latest && row.late_count))return false;
            balance+=row.net_vnd;count+=row.entry_count;late+=row.late_count;
            if(!Number.isSafeInteger(balance) || balance<0 || row.running_net_vnd!==balance ||
              (cancel && (balance!==0 || row!==result.months.at(-1))))return false;
            if(row.month===comparison?.month){
              const groups=comparison.adjustments;
              if(row.entry_count>comparison.entry_count || sale>groups.sale.net_vnd || refund> -groups.refund.net_vnd ||
                cancel> -groups.cancellation.net_vnd || delta < groups.correction_down.net_vnd || delta>groups.correction_up.net_vnd)return false;
            }
            if(row.month===item.month)selectedMonth=row;
            prior=row.month;
          }
          if(!selectedMonth || !Number.isSafeInteger(count) || result.entry_count!==count ||
            result.late_count!==late || result.net_vnd!==balance)return false;
          // Check the selected month against all visible receipts, allowing a partially loaded journal.
          const ranked=ranking.orders.find(row=>row.rfq_id===entry.rfq_id);
          if(ranked){
            if(selectedMonth.net_vnd!==ranked.net_vnd || selectedMonth.entry_count!==ranked.entry_count ||
              selectedMonth.late_count!==ranked.late_count)return false;
          }else if(selectedMonth.net_vnd<0 && (ranking.order_count===ranking.orders.length ||
            byReduction({rfq_id:entry.rfq_id,net_vnd:selectedMonth.net_vnd},ranking.orders.at(-1))<0))return false;
          const rows=grouped.get(entry.rfq_id) || [];
          const remaining=last.entry_count-seen.size, pendingLate=last.late_count-last.lateSeen;
          const missing=selectedMonth.entry_count-rows.length;
          const missingLate=selectedMonth.late_count-rows.filter(r=>r.late).length;
          if(missingLate<0 || missingLate>pendingLate || missingLate>missing ||
            missing-missingLate>remaining-pendingLate)return false;
          const sum=kind=>rows.reduce((n,r)=>n+(r.kind===kind?r.amount_vnd:0),0);
          // The first visible movement of this order already includes the sale if sold this month.
          const refund=selectedMonth.refunds_vnd+sum('refund'), cancel=selectedMonth.cancellations_vnd+sum('cancellation');
          const correction=selectedMonth.corrections_vnd-sum('correction');
          if(selectedMonth.sales_vnd!==sum('sale') || refund<0 || cancel<0 ||
            (sum('cancellation') && (missing || cancel)))return false;
          // This order can only claim adjustments still unaccounted for on unseen pages.
          const pending=key=>adjustments[key].net_vnd-totals[key].net;
          if(refund> -pending('refund') || cancel> -pending('cancellation') ||
            correction<pending('correction_down') || correction>pending('correction_up'))return false;
          const changed=[refund,cancel,correction].filter(Boolean).length;
          return changed<=missing && !(missing===1 && !changed);
        }

        function showOrder(view,result,focus){
          const title=node(view,'h5','Ròng đến '+forecastMonth(result.current_month)+' · '+money(result.net_vnd));
          title.tabIndex=-1;
          node(view,'small',result.entry_count+' bút toán'+(result.late_count?' · '+result.late_count+' ghi muộn':''));
          for(const row of result.months){
            const line=node(view,'details');line.className='order-month';line.dataset.month=row.month;
            const label=node(line,'summary');
            node(label,'strong',forecastMonth(row.month)+(row.month===latest?' · Tạm tính':row.month===item.month?' · Đang xem':''));
            node(label,'bdi',signed(row.net_vnd));
            node(label,'small','Lũy kế '+money(row.running_net_vnd)+(row.late_count?' · '+row.late_count+' ghi muộn':''));
            const list=node(line,'dl');
            for(const [kind,value] of [['sale',row.sales_vnd],['correction',row.corrections_vnd],
              ['refund',-row.refunds_vnd],['cancellation',-row.cancellations_vnd]]){
              if(!value && !(kind==='correction' && !row.sales_vnd && !row.refunds_vnd && !row.cancellations_vnd))continue;
              const pair=node(list,'div');node(pair,'dt',kinds[kind]);node(pair,'dd',signed(value));
            }
            node(line,'small',row.entry_count+' bút toán');
          }
          view.dataset.state='ready';
          if(focus)title.focus();
        }

        async function readOrder(detail,button,entry){
          closeOrder();
          const view=document.createElement('section');view.className='order-trace';view.id='forecast-order';
          button.after(view);
          button.setAttribute('aria-controls',view.id);button.setAttribute('aria-expanded','true');
          const request=new AbortController(), timer=setTimeout(()=>request.abort(),15000);
          orderView={trigger:button,view,request,entry};
          const live=()=>valid() && detail.open && view.isConnected && orderView?.request===request;
          view.dataset.state='loading';
          const state=node(view,'p','Đang đối chiếu đơn…');state.setAttribute('role','status');state.tabIndex=-1;
          state.focus();
          try{
            const query=new URLSearchParams({month:item.month,snapshot:last.snapshot,receipt_id:entry.receipt_id,compare:true});
            const result=await api(path+'/forecast/trace/order?'+query,'GET',null,false,request.signal);
            if(!live())return;
            if(!verifiedOrder(result,entry))return stale();
            const focus=document.activeElement===state;
            orderView.result=result;
            state.remove();
            if(button.classList.contains('reduction-trigger'))node(view,'small','Đơn '+entry.rfq_id);
            showOrder(view,result,focus);
          }catch(error){
            if(!live())return;
            if([401,403,404].includes(error.status))return denied();
            if([409,422].includes(error.status))return stale();
            view.dataset.state='error';state.textContent='Chưa tải được đơn. Kiểm tra kết nối rồi thử lại.';
            const retry=node(view,'button','Thử lại');retry.type='button';retry.className='secondary';
            retry.onclick=()=>readOrder(detail,button,entry);
            if(document.activeElement===state)retry.focus();
          }finally{clearTimeout(timer);}
        }

        function append(page){
          if(!last){
            for(const [name,value] of [['Dự báo',money(item.amount_vnd)],['Ròng',money(item.net_vnd)],
              ['Chênh lệch',signed(item.variance_vnd)]]){
              const pair=node(figures,'div');
              node(pair,'dt',name);node(pair,'dd',value);
            }
          }
          for(const entry of page.entries){
            const detail=node(node(entries,'li'),'details'), summary=node(detail,'summary');
            node(summary,'strong',kinds[entry.kind]+(entry.late?' · Ghi muộn':''));
            node(summary,'bdi',signed(entry.amount_vnd));
            node(summary,'small','Lệch lũy kế '+signed(entry.running_variance_vnd));
            node(detail,'small','Phát sinh '+quoteTime(entry.occurred_at));
            node(detail,'small','Ghi sổ '+quoteTime(entry.recorded_at));
            node(detail,'small','Đơn tháng '+forecastMonth(entry.sale_month)+' · '+entry.rfq_id);
            const receipt=node(detail,'small','Chứng từ '+entry.receipt_id);
            receipt.id='trace-receipt-'+entry.receipt_id;
            const button=node(detail,'button','Đối chiếu đơn');button.type='button';button.className='order-trigger secondary';
            button.setAttribute('aria-expanded','false');
            button.setAttribute('aria-describedby',receipt.id);
            button.onclick=()=>orderView?.trigger===button?closeOrder(true):readOrder(detail,button,entry);
            detail.ontoggle=()=>{if(!detail.open && orderView?.trigger===button)closeOrder();};
          }
          status.textContent=seen.size+'/'+page.entry_count+' bút toán'+(page.late_count?' · '+page.late_count+' ghi muộn':'');
          next.textContent='Xem thêm';next.hidden=page.next_offset===null;
          if(document.activeElement===status)entries.children[page.offset].querySelector('summary').focus();
        }

        function stale(){
          resetPeakOrders?.();
          const restore=entries.contains(document.activeElement) || summaries.contains(document.activeElement);
          traceRequest?.abort();traceRequest=null;closeOrder();
          figures.replaceChildren();summaries.replaceChildren();entries.replaceChildren();next.hidden=true;
          panel.dataset.state='error';
          status.textContent='Không thể đối chiếu bút toán. Chọn “Xem báo cáo” để cập nhật.';
          if(restore)status.focus();
        }

        async function readPage(fromButton=false){
          const request=new AbortController(), timer=setTimeout(()=>request.abort(),15000);
          traceRequest=request;
          const live=()=>valid() && panel.isConnected && request===traceRequest;
          panel.dataset.state='loading';next.hidden=true;status.textContent='Đang đọc bút toán…';
          // Keep focus in the panel without pulling it back if the user moves while waiting.
          if(fromButton)status.focus({preventScroll:true});
          try{
            // A peak may be outside the six visible forecasts. Resolve its own approval on demand.
            if(windowPair && !last){
              if(!item.status){
                const history=await api(path+'/forecast/history?month='+item.month,'GET',null,false,request.signal);
                if(!live())return;
                if(!verified(history,item.month))return stale();
                const ledger=windowPair.impact.net_by_month_vnd;
                if(history.months.some(r=>Object.hasOwn(ledger,r.month) && ledger[r.month]!==r.net_vnd))return stale();
                [item,prior]=history.months;
              }
              if(item.net_vnd!==windowPair.impact.net_by_month_vnd[item.month])return stale();
              if(item.status!=='approved'){
                resetPeakOrders?.();
                panel.dataset.state='unavailable';
                status.textContent='Tháng này chưa có dự báo được duyệt để xem bút toán.';
                return;
              }
            }
            const cursor=last?'&offset='+last.next_offset+'&snapshot='+last.snapshot:'&reductions=true&adjustments=true';
            const page=await api(path+'/forecast/trace?month='+item.month+cursor+'&compare=true','GET',null,false,request.signal);
            if(!live())return;
            const checked=tracePage(page,item,last,seen);
            if(!checked || (last && (page.reductions!==undefined || page.adjustments!==undefined || page.comparison!==undefined)))return stale();
            if(!last){ranking=page.reductions;adjustments=page.adjustments;}
            if(!verifiedAdjustments(page) || (!last && !verifiedComparison(page.comparison)))return stale();
            if(windowPair && !last && (!matchesWindow(page) || (page.comparison && !matchesWindow(page.comparison))))return stale();
            for(const row of page.entries){
              if(!grouped.has(row.rfq_id))grouped.set(row.rfq_id,[]);
              grouped.get(row.rfq_id).push(row);
            }
            if(!verifiedReductions(checked))return stale();
            if(!last){
              comparison=page.comparison;
              showNetChange(comparison);showAdjustments(page);showComparison(comparison);showReductions();
            }
            panel.dataset.state='ready';append(page);last=checked;
            if(orderView?.result && !verifiedOrder(orderView.result,orderView.entry))return stale();
          }catch(error){
            if(!live())return;
            if([401,403,404].includes(error.status))return denied();
            if([409,422].includes(error.status))return stale();
            panel.dataset.state='error';
            status.textContent='Chưa tải được bút toán. Kiểm tra kết nối rồi thử lại.';
            next.textContent='Thử lại';next.hidden=false;
            if(document.activeElement===status)next.focus();
          }finally{
            clearTimeout(timer);
            if(request===traceRequest)traceRequest=null;
          }
        }
        next.onclick=()=>readPage(true);
        heading.focus();readPage();
      }

      // Fit the same calendar window as the forecasts. Never turn missing receipts into zero orders.
      function checkedWindow(window,expected,skip=0){
        if(!Array.isArray(window?.months) || window.months.length!==expected.length)return null;
        let count=0n,gross=0n,covered=0;
        const mean=(sum,n)=>n?Number((sum+n/2n)/n):null;
        for(const [i,point] of window.months.entries()){
          if(point?.month!==expected[i])return null;
          const {count:n,sales_vnd:sales,average_vnd:average}=point;
          if(n===null && sales===null && average===null)continue;
          if(!Number.isSafeInteger(n) || n<0 || !Number.isSafeInteger(sales) || sales < n ||
            (!n && sales!==0) || average!==mean(BigInt(sales),BigInt(n)))return null;
          if(i<skip)continue;
          covered++;count+=BigInt(n);gross+=BigInt(sales);
        }
        if(covered!==window.covered_months || count>BigInt(Number.MAX_SAFE_INTEGER) ||
          window.count!==(covered?Number(count):null) || window.average_vnd!==mean(gross,count))return null;
        return {gross,count,covered};
      }

      function isWireAmount(value){
        return Number.isSafeInteger(value) || (typeof value==='string' && /^-?[1-9][0-9]{15,31}$/.test(value) &&
          wireAmount(BigInt(value))===value);
      }

      function verifiedAdjustmentsByPeriod(pair,calendar,ledger){
        const groups=pair.impact.adjustments;
        const keys=Object.keys(adjustmentNames);
        if(!groups || Object.keys(groups).length!==keys.length)return false;
        const totals=Array(calendar.length).fill(0n);
        let change=0n;
        for(const key of keys){
          const group=groups[key],amounts=group?.by_month_vnd;
          if(!amounts || Object.keys(amounts).length!==calendar.length)return false;
          let previous=0n,recent=0n;
          for(const [i,month] of calendar.entries()){
            if(!isWireAmount(amounts[month]))return false;
            const amount=BigInt(amounts[month]);
            if(key==='correction_up'?amount<0n:amount>0n)return false;
            totals[i]+=amount;
            if(i<6)recent+=amount;else previous+=amount;
          }
          if(group.previous_vnd!==wireAmount(previous) || group.recent_vnd!==wireAmount(recent) ||
            group.delta_vnd!==wireAmount(recent-previous))return false;
          change+=recent-previous;
        }
        // Calendar is newest first. Recompute the winner from the four signed groups.
        const deltas=totals.slice(0,6).map((amount,i)=>amount-totals[i+6]);
        const sizes=deltas.map(n=>n<0n?-n:n);
        const largest=sizes.reduce((a,b)=>a>b?a:b);
        const i=sizes.indexOf(largest),peak=pair.impact.peak_adjustment;
        if(largest===0n?peak!==null:(
          peak?.recent_month!==calendar[i] || peak.previous_month!==calendar[i+6] ||
          peak.previous_vnd!==wireAmount(totals[i+6]) || peak.recent_vnd!==wireAmount(totals[i]) ||
          peak.delta_vnd!==wireAmount(deltas[i]) || peak.tie_count!==sizes.filter(n=>n===largest).length
        ))return false;
        const points=pair.recent.months.concat(pair.previous.months);
        if(peak && (typeof pair.peak_snapshot!=='string' || !/^[0-9a-f]{64}$/.test(pair.peak_snapshot)))return false;
        return pair.impact.adjustments_delta_vnd===wireAmount(change) &&
          points.every((point,i)=>BigInt(point.sales_vnd)+totals[i]===BigInt(ledger[point.month]));
      }

      function verifiedTrend({months,order_trend:trend}){
        const skip=data.status==='running'?1:0;
        if(!checkedWindow(trend,months.map(row=>row.month),skip) ||
          trend.months[0].sales_vnd!==data.figures.sales_vnd ||
          months.some((row,i)=>(row.net_vnd===null)!==(trend.months[i].count===null)))return false;

        const pair=trend.comparison;
        const [y,m]=end.split('-').map(Number);
        const calendar=Array.from({length:12},(_,i)=>new Date(Date.UTC(y,m-1-skip-i,1)).toISOString().slice(0,7));
        if(calendar[11]<'2000-01')return pair===null;
        const last=checkedWindow(pair?.recent,calendar.slice(0,6));
        const prior=checkedWindow(pair?.previous,calendar.slice(6));
        if(!last || !prior || trend.months.slice(skip).some((point,i)=>
          ['count','sales_vnd','average_vnd'].some(key=>point[key]!==pair.recent.months[i][key])))return false;
        const impact=pair.impact;
        if(last.covered!==6 || prior.covered!==6)
          return pair.count_delta===null && pair.average_delta_vnd===null && impact===null;
        const metrics=orderMetrics(prior.count,prior.gross,last.count,last.gross);
        const ledger=impact?.net_by_month_vnd;
        if(!ledger || Object.keys(ledger).length!==12 || pair.count_delta!==metrics.count_delta ||
          pair.average_delta_vnd!==metrics.average_delta_vnd ||
          impact.volume_effect_vnd!==metrics.volume_effect_vnd ||
          impact.average_effect_vnd!==metrics.average_effect_vnd)return false;

        // The provisional month is outside both windows. Match the overlapping closed months first.
        if(months.slice(skip).some(row=>ledger[row.month]!==row.net_vnd))return false;
        let net=0n;
        for(const [i,month] of calendar.entries()){
          const value=ledger[month];
          if(!isWireAmount(value))return false;
          net+=i<6?BigInt(value):-BigInt(value);
        }
        const sales=last.gross-prior.gross;
        return impact.sales_delta_vnd===wireAmount(sales) && impact.net_delta_vnd===wireAmount(net) &&
          impact.adjustments_delta_vnd===wireAmount(net-sales) && verifiedAdjustmentsByPeriod(pair,calendar,ledger);
      }

      function verifiedLeaders(data,pair){
        const peak=pair.impact.peak_adjustment,keys=Object.keys(adjustmentNames);
        if(!data || data.campaign_id!==selected || data.month!==end || data.snapshot!==pair.peak_snapshot ||
          Object.keys(peak).some(key=>data.peak?.[key]!==peak[key]) ||
          !Number.isSafeInteger(data.order_count) || data.order_count<1 || !Array.isArray(data.orders) ||
          data.orders.length!==Math.min(data.order_count,3) ||
          ![data.increase_vnd,data.decrease_vnd,data.other_delta_vnd].every(isWireAmount))return false;
        const gain=BigInt(data.increase_vnd),loss=BigInt(data.decrease_vnd);
        // Rebuild each month's four signed groups, including orders with zero net change.
        const months=[peak.previous_month,peak.recent_month];
        const totals=months.map(()=>Object.fromEntries(keys.map(k=>[k,0n])));
        function journal(groups){
          if(!groups || Object.keys(groups).length!==2)return null;
          const sums=[0n,0n];
          for(const [index,month] of months.entries()){
            const row=groups[month];
            if(!row || Object.keys(row).length!==keys.length)return null;
            for(const key of keys){
              if(!isWireAmount(row[key]))return null;
              const amount=BigInt(row[key]);
              if(key==='correction_up'?amount<0n:amount>0n)return null;
              totals[index][key]+=amount;sums[index]+=amount;
            }
          }
          return sums;
        }
        const seen=new Set();
        let positive=0n,negative=0n,limit=null,lastId='';
        for(const order of data.orders){
          const id=order?.rfq_id;
          if(!ref(id) || seen.has(id) || !order.changes || Object.keys(order.changes).length!==keys.length ||
            ![order.previous_vnd,order.recent_vnd,order.delta_vnd,...keys.map(k=>order.changes[k])].every(isWireAmount))return false;
          const delta=BigInt(order.delta_vnd),amount=delta<0n?-delta:delta;
          if(!delta || BigInt(order.recent_vnd)-BigInt(order.previous_vnd)!==delta ||
            keys.reduce((sum,k)=>sum+BigInt(order.changes[k]),0n)!==delta ||
            (limit!==null && (amount>limit || (amount===limit && id<=lastId))))return false;
          const groups=order.by_month_vnd,sums=journal(groups);
          if(!sums || sums[0]!==BigInt(order.previous_vnd) || sums[1]!==BigInt(order.recent_vnd) ||
            keys.some(k=>BigInt(groups[months[1]][k])-BigInt(groups[months[0]][k])!==BigInt(order.changes[k])))return false;
          seen.add(id);lastId=id;limit=amount;
          if(delta>0n)positive+=delta;else negative+=delta;
        }
        const rest=BigInt(data.order_count-seen.size),up=gain-positive,down=negative-loss;
        const remainder=data.other_by_month_vnd,sums=journal(remainder);
        if(!sums || sums[1]-sums[0]!==BigInt(data.other_delta_vnd) ||
          months.some((month,i)=>keys.some(k=>totals[i][k]!==BigInt(pair.impact.adjustments[k].by_month_vnd[month]))))return false;
        // Opposite movements cannot exceed the remaining journal on either side.
        let available=0n;
        for(const k of keys)available+=k==='correction_up'?BigInt(remainder[months[1]][k]):-BigInt(remainder[months[0]][k]);
        if(up>available)return false;
        // Each unseen order can contribute in only one direction, up to the third largest magnitude.
        const needed=n=>(n+limit-1n)/limit;
        return gain>=positive && loss<=negative && gain+loss===BigInt(peak.delta_vnd) &&
          positive+negative+BigInt(data.other_delta_vnd)===gain+loss &&
          up+down>=rest && needed(up)+needed(down)<=rest;
      }

      function peakOrders(section,pair,signedAmount){
        const list=node(section,'details');list.className='peak-orders';
        node(list,'summary','Đơn ảnh hưởng lớn nhất');
        const content=node(list,'div');
        const status=node(list,'p');status.setAttribute('role','status');
        const peak=pair.impact.peak_adjustment;
        function effect(target,label,value){
          const line=node(target,'div');line.className='adjustment-row';
          node(line,'span',label);node(line,'bdi',signedAmount(value));
        }
        function reset(){
          peakRequest?.abort();peakRequest=null;
          content.replaceChildren();status.textContent='';list.open=false;
        }
        list.ontoggle=async ()=>{
          if(!list.open)return reset();
          const request=new AbortController(),timer=setTimeout(()=>request.abort(),15000);
          peakRequest?.abort();peakRequest=request;
          const live=()=>valid() && list.open && list.isConnected && peakRequest===request;
          content.replaceChildren();status.textContent='Đang đối chiếu đơn…';
          try{
            const url=path+'/forecast/peak-orders?month='+end+'&snapshot='+pair.peak_snapshot;
            const result=await api(url,'GET',null,false,request.signal);
            if(!live())return;
            if(!verifiedLeaders(result,pair)){
              status.textContent='Không thể đối chiếu đơn. Mở lại báo cáo.';
              return;
            }
            status.textContent='';
            if(result.increase_vnd && result.decrease_vnd){
              effect(content,'Tổng tăng',result.increase_vnd);
              effect(content,'Tổng giảm',result.decrease_vnd);
            }
            for(const [i,order] of result.orders.entries()){
              const item=node(content,'details');
              const head=node(node(item,'summary'),'span');
              node(head,'span',(i+1)+'. '+order.rfq_id);
              node(head,'bdi',signedAmount(order.delta_vnd));
              effect(item,forecastMonth(peak.previous_month),order.previous_vnd);
              effect(item,forecastMonth(peak.recent_month),order.recent_vnd);
              for(const [k,label] of Object.entries(adjustmentNames)){
                if(order.changes[k])effect(item,label,order.changes[k]);
              }
            }
            const groups=result.other_by_month_vnd;
            const others=Object.entries(adjustmentNames).map(([k,label])=>
              [label,BigInt(groups[peak.recent_month][k])-BigInt(groups[peak.previous_month][k])]);
            if(result.order_count>3 || others.some(([,change])=>change)){
              const rest=node(content,'details');
              const head=node(node(rest,'summary'),'span');
              node(head,'span','Phần còn lại');
              node(head,'bdi',signedAmount(result.other_delta_vnd));
              if(result.order_count>3)node(rest,'small',(result.order_count-3)+' đơn thay đổi tổng điều chỉnh');
              for(const [label,change] of others)if(change)effect(rest,label,change);
            }
          }catch(error){
            if(!live())return;
            if([401,403,404].includes(error.status))return denied();
            // A trace may also include a comparison with a month in the invalidated pair.
            if(error.status===409)body.querySelector('.trace-trigger[aria-expanded=true]')?.click();
            status.textContent=error.status===409?'Kiểm tra phê duyệt cả hai tháng và mở lại báo cáo.':
              'Chưa tải được đơn. Đóng và mở lại để thử lại.';
          }finally{
            clearTimeout(timer);
            if(peakRequest===request)peakRequest=null;
          }
        };
        return reset;
      }

      function showPeriods(block,pair,format,rows,host){
        if(!pair)return;
        const region=node(block,'div');region.className='trend-comparison';
        region.setAttribute('role','group');region.setAttribute('aria-label','So sánh hai kỳ 6 tháng');
        node(region,'strong','So sánh hai kỳ 6 tháng');
        for(const period of [pair.previous,pair.recent]){
          const range=node(region,'div');range.className='adjustment-row';
          node(range,'span',forecastMonth(period.months[5].month)+' – '+forecastMonth(period.months[0].month));
          node(range,'span',period.covered_months+'/6').title='Tháng có chứng từ';
        }
        if(pair.count_delta===null){
          node(region,'small','Cần đủ chứng từ cả 12 tháng để so sánh.');
          return;
        }
        const grid=node(region,'div');grid.className='order-metrics';
        const impact=pair.impact;
        const signedAmount=value=>(BigInt(value)>0n?'+':'')+format(BigInt(value))+' đ';
        function change(label,key,delta,effect){
          const cell=node(grid,'div');
          const row=node(cell,'div');row.className='adjustment-row';
          node(row,'span',label);node(row,'bdi',(delta>0?'+':'')+format(delta));
          node(cell,'small',format(pair.previous[key])+' → '+format(pair.recent[key]));
          if(effect!==null)node(cell,'small','Tác động '+signedAmount(effect)).className='sales-effect';
        }
        change('Số đơn bán','count',pair.count_delta,impact.volume_effect_vnd);
        change('Bình quân (đ)','average_vnd',pair.average_delta_vnd,impact.average_effect_vnd);
        if(pair.average_delta_vnd!==null && pair.average_delta_vnd!==pair.recent.average_vnd-pair.previous.average_vnd)
          node(region,'small','Chênh lệch tính trước khi làm tròn.');
        if(impact.volume_effect_vnd===null)
          node(region,'small','Có kỳ không bán được đơn nào nên chưa tách được tác động.');
        const totals=node(region,'div');totals.className='period-totals';
        for(const [label,value] of [['Tiền bán',impact.sales_delta_vnd],['Điều chỉnh',impact.adjustments_delta_vnd],
          ['Doanh thu ròng',impact.net_delta_vnd]]){
          const row=node(totals,'div');row.className='adjustment-row';
          node(row,'span',label);node(row,'bdi',signedAmount(value));
        }
        const groups=impact.adjustments;
        const active=Object.keys(adjustmentNames).filter(key=>groups[key].previous_vnd!==0 || groups[key].recent_vnd!==0);
        if(!active.length)return;
        const magnitude=key=>{
          const change=BigInt(groups[key].delta_vnd);
          return change<0n?-change:change;
        };
        active.sort((a,b)=>magnitude(a)===magnitude(b)?0:magnitude(a)>magnitude(b)?-1:1);
        const details=node(region,'details');details.className='period-adjustments';
        node(details,'summary','Chi tiết điều chỉnh');
        for(const key of active){
          const group=groups[key];
          const row=node(details,'div');row.className='adjustment-row';row.dataset.kind=key;
          node(row,'span',adjustmentNames[key]);
          node(row,'bdi',signedAmount(group.delta_vnd));
          node(row,'small',signedAmount(group.previous_vnd)+' → '+signedAmount(group.recent_vnd));
        }
        const peak=impact.peak_adjustment;
        if(!peak)return;
        const section=node(details,'div');section.className='peak-adjustment';
        const label=node(section,'strong','Biến động lớn nhất');
        node(label,'span',signedAmount(peak.delta_vnd));
        if(peak.tie_count>1)node(section,'span',peak.tie_count+' cặp đồng hạng · Cặp gần nhất');
        for(const side of ['previous','recent']){
          const month=peak[side+'_month'],index=rows.findIndex(row=>row.month===month);
          const line=node(section,'div');
          const button=node(line,'button',forecastMonth(month));button.type='button';button.className='trace-trigger';
          button.setAttribute('aria-label','Xem bút toán '+forecastMonth(month));
          button.setAttribute('aria-expanded','false');button.setAttribute('aria-controls',host.id);
          button.onclick=()=>openTrace(rows[index] || {month},button,host,index<0?null:rows[index+1],pair);
          node(line,'span',signedAmount(peak[side+'_vnd']));
        }
        for(const key of active){
          const months=groups[key].by_month_vnd;
          const delta=BigInt(months[peak.recent_month])-BigInt(months[peak.previous_month]);
          if(!delta)continue;
          const line=node(section,'div');
          node(line,'span',adjustmentNames[key]);node(line,'span',signedAmount(delta));
        }
        resetPeakOrders=peakOrders(section,pair,signedAmount);
        const closePeak=()=>{
          if(!details.open || !block.open)resetPeakOrders();
          const trigger=section.querySelector('[aria-expanded=true]');
          if(trigger && (!details.open || !block.open))trigger.click();
        };
        block.addEventListener('toggle',closePeak);
        details.addEventListener('toggle',closePeak);
      }

      function showTrend(trend,rows,host){
        const points=trend.months;
        const pair=trend.comparison;
        if(points.every(p=>p.count===null) && !pair?.previous.covered_months && !pair?.recent.covered_months)return;
        const block=node(body,'details');block.className='order-trend';
        const title=node(block,'summary');
        node(title,'strong','Đơn bán theo tháng');
        const format=n=>n===null?'—':n.toLocaleString('vi-VN');
        if(trend.covered_months){
          const hint=trend.average_vnd===null?'':' · '+money(trend.average_vnd)+'/đơn';
          const closed=points.length-(data.status==='running'?1:0);
          node(title,'small',format(trend.count)+' đơn'+hint+' · '+trend.covered_months+'/'+closed+' tháng đã kết thúc');
        }
        const list=node(block,'div');list.className='trend-list';
        list.setAttribute('role','table');list.setAttribute('aria-label','Số đơn bán và bình quân mỗi đơn');
        const labels=node(list,'div');labels.setAttribute('role','row');
        for(const label of ['Tháng','Đơn','Bình quân (đ)'])node(labels,'span',label).setAttribute('role','columnheader');
        const peak=key=>Math.max(...points.map(p=>p[key] || 0));
        const maxCount=peak('count'),maxMean=peak('average_vnd');
        function plot(row,label,value,text,max){
          const cell=node(row,'div');cell.setAttribute('role','cell');
          node(cell,'bdi',text);
          cell.setAttribute('aria-label',label+' '+(value===null?'chưa có dữ liệu':text));
          if(!value)return;
          const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
          svg.setAttribute('aria-hidden','true');
          const rect=document.createElementNS(svg.namespaceURI,'rect');
          rect.setAttribute('width',value/max*100+'%');rect.setAttribute('height','100%');
          svg.append(rect);cell.append(svg);
        }
        for(const point of points){
          const row=node(list,'div');row.dataset.month=point.month;
          row.setAttribute('role','row');
          const period=node(row,'span',forecastMonth(point.month));period.setAttribute('role','rowheader');
          if(point.month===end && data.status==='running')node(period,'small','Tạm tính');
          plot(row,'Số đơn',point.count,format(point.count),maxCount);
          plot(row,'Bình quân mỗi đơn',point.average_vnd,format(point.average_vnd),maxMean);
        }
        showPeriods(block,pair,format,rows,host);
      }

      function show(rows,analysis,trend){
        const peak=summarize(rows,analysis);
        const table=node(body,'table'), host=node(body,'div');
        host.id='forecast-trace';
        const first=forecastMonth(rows.at(-1).month), last=forecastMonth(end);
        node(table,'caption','Dự báo đầu kỳ · '+(first===last?last:first+' – '+last)+' · VND');
        const heading=node(node(table,'thead'),'tr');
        for(const label of ['Tháng','Quyết định',...amounts.map(pair=>pair[1])]){
          node(heading,'th',label).scope='col';
        }
        const list=node(table,'tbody');
        for(const item of rows){
          const row=node(list,'tr');row.dataset.month=item.month;row.dataset.status=item.status;
          const period=node(row,'th',forecastMonth(item.month));period.scope='row';
          if(item.month===end && data.status==='running')node(period,'small','Tạm tính');
          const decision=node(row,'td');
          if(item.status==='missing')node(decision,'span',states.missing);
          else{
            const info=node(decision,'details');
            const label=node(info,'summary',states[item.status]);
            label.setAttribute('aria-label',states[item.status]+' · '+forecastMonth(item.month)+' · Xem căn cứ');
            node(info,'strong',forecastBases[item.basis]);
            node(info,'small','Lần cập nhật '+item.revision);
            node(info,'small','Đề xuất lúc '+quoteTime(item.proposed_at));
            if(item.approved_at)node(info,'small','Duyệt lúc '+quoteTime(item.approved_at));
          }
          for(const [key,label] of amounts){
            const cell=node(row,'td');cell.dataset.value=key;
            node(cell,'span',label).setAttribute('aria-hidden','true');
            const comparable=key==='variance_vnd' && item[key]!==null && !(item.month===end && data.status==='running');
            const value=comparable?node(cell,'button'):cell;
            const display=(key==='variance_vnd' && item[key]>0?'+':'')+money(item[key]);
            node(value,'bdi',display);
            if(comparable){
              value.className='trace-trigger';value.type='button';
              value.title='Xem bút toán '+forecastMonth(item.month);
              value.setAttribute('aria-label',value.title+' · '+display);
              value.setAttribute('aria-controls',host.id);
              value.setAttribute('aria-expanded','false');
              value.onclick=()=>openTrace(item,value,host,rows[rows.indexOf(item)+1],
                trend.comparison?.impact?trend.comparison:null);
            }
            if(comparable && peak){
              bar(cell,item[key],peak);
            }
          }
        }
        showTrend(trend,rows,host);
        node(body,'p','Chênh lệch = doanh thu ròng − dự báo đã duyệt. Chọn số gạch chân để xem bút toán.');
      }

      async function fetchRows(){
        if(!valid())return;
        historyRequest?.abort();
        const request=new AbortController(), timer=setTimeout(()=>request.abort(),15000);
        historyRequest=request;
        body.replaceChildren();section.dataset.state='loading';
        note.textContent='Đang đọc lịch sử dự báo…';
        try{
          const result=await api(path+'/forecast/history?analysis=true&trend=true&compare_periods=true&month='+encodeURIComponent(end),'GET',null,false,request.signal);
          if(!valid() || request!==historyRequest)return;
          if(!verified(result)){
            section.dataset.state='error';
            note.textContent='Không thể xác minh lịch sử. Mở lại báo cáo của đúng chiến dịch và kỳ.';
            return;
          }
          if(result.months[0].net_vnd!==data.figures.net_vnd){
            section.dataset.state='error';
            note.textContent='Doanh thu đã thay đổi. Chọn “Xem báo cáo” để cập nhật trước khi đối soát.';
            return;
          }
          if(!verifiedAnalysis(result)){
            section.dataset.state='error';
            note.textContent='Không thể xác minh sai lệch. Chọn “Xem báo cáo” để cập nhật.';
            return;
          }
          if(!verifiedTrend(result)){
            section.dataset.state='error';
            note.textContent='Không thể xác minh số đơn. Chọn “Xem báo cáo” để cập nhật.';
            return;
          }
          show(result.months,result.analysis,result.order_trend);
          note.textContent='';section.dataset.state='ready';
        }catch(e){
          if(!valid() || request!==historyRequest)return;
          if([401,403,404].includes(e.status))return denied();
          body.replaceChildren();section.dataset.state='error';
          note.textContent=e.status===409?'Không thể xác minh lịch sử. Kiểm tra bản dự báo của chiến dịch.':
            'Chưa đọc được lịch sử dự báo. Kiểm tra kết nối rồi thử lại.';
          const retry=node(body,'button','Thử lại');retry.type='button';retry.className='secondary';
          retry.onclick=()=>{title.focus();fetchRows();};
        }finally{
          clearTimeout(timer);
          if(request===historyRequest)historyRequest=null;
        }
      }

      section.ontoggle=()=>{
        if(current!==revision || !section.isConnected)return;
        if(section.open)return fetchRows();
        historyRequest?.abort();historyRequest=null;peakRequest?.abort();peakRequest=null;
        traceRequest?.abort();traceRequest=null;closeOrder();
        section.dataset.state='idle';note.textContent='';body.replaceChildren();
      };
    }

    function serviceCosts(data,metric,money,restore){
      const totals=data.service_cost, target=path+'/service-costs';
      const referencePattern='(?!.*[0-9]{9})[A-Z](?:[A-Z0-9_]|-){2,47}';
      const reference=new RegExp('^'+referencePattern+'$');
      const id=s=>typeof s==='string' && /^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$/.test(s);
      function validOrder(item){
        if(!id(item?.order_id) || !id(item.ticket_id) || !Number.isFinite(Date.parse(item.resolved_at)) ||
           !['missing','rejected','pending','approved'].includes(item.status) ||
           typeof item.can_review!=='boolean' || typeof item.can_propose!=='boolean' ||
           (item.can_review && item.status!=='pending') ||
           (item.can_propose && !['missing','rejected'].includes(item.status)))return false;
        if(item.status==='missing')return item.proposal_id===null && item.source_ref===null &&
          item.amount_vnd===null && item.approved_at===null;
        return id(item.proposal_id) && typeof item.source_ref==='string' && reference.test(item.source_ref) &&
          Number.isSafeInteger(item.amount_vnd) && item.amount_vnd>=0 && item.amount_vnd<=1000000000 &&
          (item.status==='approved'?Number.isFinite(Date.parse(item.approved_at)):item.approved_at===null);
      }
      const section=node(content,'section');section.className='report-service-costs';
      node(section,'h4','Chi phí phục vụ theo đơn');
      if(!totals.resolved_orders){
        node(section,'p','Chưa có phiếu hỗ trợ xử lý xong trong tháng.');return;
      }
      const grid=node(section,'dl');grid.className='report-split';
      metric(grid,'approved_vnd',totals.complete?'Tổng đã duyệt':'Phần đã duyệt',money(totals.approved_vnd));
      metric(grid,'approved_orders','Đơn đã duyệt chi phí',totals.approved_orders+' / '+totals.resolved_orders);
      metric(grid,'pending_orders','Chờ duyệt',totals.pending_orders);
      metric(grid,'missing_orders','Cần đề xuất',totals.missing_orders);
      node(section,'p','Theo tháng đóng phiếu (giờ Việt Nam), tách khỏi doanh thu và chi phí hoạt động.');
      if(!totals.complete)node(section,'p','Chưa đủ chứng từ. Khoản 0 VND cũng cần xác nhận.');
      if(totals.late_approvals)node(section,'p','Số đơn được duyệt sau khi hết tháng · '+totals.late_approvals);
      // Fetch full references on demand. Discard them on close, date change or lost access.
      const details=node(section,'details'), title=node(details,'summary','Đối chiếu chi phí từng đơn');
      protectClose(details,title);
      const note=node(details,'p');note.setAttribute('role','status');
      const list=node(details,'div');list.className='service-orders';
      let request=0;
      const live=()=>generation===epoch && details.isConnected && details.open && box.open;
      details.ontoggle=async ()=>{
        const current=++request;
        list.replaceChildren();note.textContent='';
        if(!live())return;
        note.textContent='Đang đọc phiếu hỗ trợ…';
        try{
          const result=await api(target+'?month='+encodeURIComponent(data.month));
          if(!live() || current!==request)return;
          if(result.month!==data.month || !Array.isArray(result.items))throw new Error();
          const items=result.items;
          if(!items.every(validOrder))throw new Error();
          for(const key of ['order_id','ticket_id','proposal_id','source_ref']){
            const ids=items.map(i=>i[key]).filter(v=>v!==null);
            if(new Set(ids).size!==ids.length)throw new Error();
          }
          const approved=items.filter(i=>i.status==='approved');
          // A second manager may have reviewed a proposal after the monthly summary was opened.
          if(items.length!==totals.resolved_orders || approved.length!==totals.approved_orders ||
             items.filter(i=>i.status==='pending').length!==totals.pending_orders ||
             (approved.length && approved.reduce((n,i)=>n+i.amount_vnd,0)!==totals.approved_vnd)){
            if(!restore?.retried)return read({retried:true,notice:'Số liệu vừa thay đổi. Kiểm tra lại trước khi tiếp tục.'});
            clearReport();box.dataset.state='error';message.textContent='Các số liệu chưa khớp. Chọn “Xem báo cáo” để kiểm tra lại.';return;
          }
          note.textContent=restore?.notice||'Chỉ ghi nhận chi phí mô phỏng. Duyệt không tạo lệnh chi tiền.';
          for(const item of items)drawOrder(item);
          if(restore){
            const row=[...list.children].find(el=>el.dataset.order===restore.order);
            if(document.activeElement===document.body)(row?.querySelector('h5')||title).focus();
            restore=null;
          }
        }catch(e){
          if(!live() || current!==request)return;
          list.replaceChildren();
          if([401,403,404].includes(e.status))return denied();
          note.textContent='Chưa đọc được chi phí từng đơn. Đóng rồi mở lại mục này để thử lại.';
        }
      };
      if(restore)details.open=true;

      function drawOrder(item){
        const labels={missing:'Cần đề xuất',pending:'Chờ duyệt',approved:'Đã duyệt',rejected:'Đã từ chối'};
        const row=node(list,'section');row.className='service-order';
        row.dataset.order=item.order_id;row.dataset.status=item.status;
        node(row,'h5','Đơn '+item.order_id).tabIndex=-1;
        node(row,'small','Phiếu '+item.ticket_id+' · Xử lý xong lúc '+quoteTime(item.resolved_at));
        node(row,'strong',labels[item.status]);
        if(item.status!=='missing'){
          node(row,'p','Chứng từ '+item.source_ref+' · '+money(item.amount_vnd));
          if(item.approved_at)node(row,'small','Duyệt lúc '+quoteTime(item.approved_at));
        }
        if(item.status==='pending' && !item.can_review){
          node(row,'p','Cần một chủ không gian hoặc quản trị viên khác duyệt.');return;
        }
        if(['missing','rejected'].includes(item.status) && item.can_propose===true){
          node(row,'p','Dùng mã chứng từ riêng trong thương hiệu, dài 3–48 ký tự, bắt đầu bằng chữ hoa A–Z. Chỉ dùng chữ hoa, số, dấu gạch ngang hoặc gạch dưới. Không nhập thông tin cá nhân hay 9 chữ số liên tiếp.');
          const proposal=node(row,'form');
          const ref=field(proposal,'Mã chứng từ','text');
          ref.maxLength=48;ref.pattern=referencePattern;ref.autocomplete='off';ref.spellcheck=false;
          const amount=field(proposal,'Chi phí phục vụ (VND)','number');
          amount.min='0';amount.max='1000000000';amount.step='1';amount.inputMode='numeric';
          command(proposal,'propose','Gửi đề xuất',()=>({source_ref:ref.value,amount_vnd:amount.valueAsNumber}));
        }else if(item.status==='pending' && item.can_review===true && item.proposal_id){
          node(row,'p','Đối chiếu chứng từ với đúng đơn và số tiền. Không thể sửa chi phí đã duyệt.');
          const review=node(row,'form');
          for(const [step,label] of [['approve','Duyệt chi phí'],['reject','Từ chối đề xuất']]){
            command(review,step,label,()=>({proposal_id:item.proposal_id}));
          }
        }
        function command(editor,step,label,values){
          const button=node(editor,'button',label);button.type='submit';
          if(step==='reject')button.className='secondary';
          let prior, body;
          editor.addEventListener('submit',async event=>{
            event.preventDefault();
            if(event.submitter!==button || writing || !live() || !editor.reportValidity())return;
            if(!await mayLeave({within:content,except:editor}) || !live() || writing)return;
            const input=values(), fingerprint=JSON.stringify(input);
            if(prior!==fingerprint){
              prior=fingerprint;
              body={key:crypto.randomUUID(),step,order_id:item.order_id,ticket_id:item.ticket_id,...input};
            }
            writing=true;list.inert=true;form.inert=true;note.textContent='Đang ghi nhận…';
            let notice='Đã ghi nhận. Kiểm tra trạng thái mới của đơn.';
            try{
              await api(target,'POST',body);
            }catch(e){
              if(!live())return;
              if([401,403,404].includes(e.status))return denied();
              if(e.status!==409){
                note.textContent=e.status?e.message:'Chưa rõ kết quả. Thử lại với cùng nội dung để kiểm tra.';
                return;
              }
              notice='Đề xuất không còn phù hợp hoặc mã chứng từ đã dùng. Kiểm tra lại trước khi tiếp tục.';
            }finally{
              writing=false;list.inert=false;form.inert=false;
            }
            if(live())read({order:item.order_id,notice});
          });
        }
      }
    }
  }

  function manager(grants) {
    const group=node(controls,'details');node(group,'summary','Phân quyền theo chiến dịch');
    const form=node(group,'form'),subject=amcStaff.pick(form,'Đồng nghiệp',{who:Object.keys(amcStaff.roles)});
    const role=field(form,'Vai trò được giao',null,Object.entries(roles));
    const mode=field(form,'Thay đổi quyền',null,[['grant','Cấp quyền'],['withdraw','Thu hồi']]);
    const key=crypto.randomUUID();
    submit(form,'Lưu phân quyền',()=>{
      const current=grants.find(g=>g.subject===subject.value && g.role===role.value);
      post(form,root()+'/grants',{key,subject:subject.value,role:role.value,enabled:mode.value==='grant',expected_revision:current?.revision||0});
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
      if(active==='sales_recipient')result=({consulting:['consultation','reject'],assigned:['accept','reject'],accepted:['reject'],quoted:['reject']})[state]||[];
    }
    if(['reviewer','business_owner'].includes(active))result=[...result,'review_feedback'];
    return result;
  }
  const quoteTime=iso=>new Date(iso).toLocaleString('vi-VN',{
    timeZone:'Asia/Ho_Chi_Minh',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit'
  })+' (giờ Việt Nam)';
  const localTime=iso=>new Date(iso).toLocaleString('vi-VN',{
    timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'
  })+' (giờ Việt Nam)';
  function waitLabel(seconds) {
    if(seconds==null)return 'Chưa rõ thời gian';
    if(seconds<60)return 'Dưới 1 phút';
    const days=Math.floor(seconds/86400), hours=Math.floor(seconds/3600)%24, minutes=Math.floor(seconds/60)%60;
    return [days && days+' ngày',hours && hours+' giờ',minutes && minutes+' phút'].filter(Boolean).join(' ');
  }
  function contactReview(card,value){
    const box=node(card,'details');box.className='rfq-link';
    const summary=node(box,'summary','Đối chiếu liên hệ');
    const body=node(box,'div'), info=node(box,'p');info.setAttribute('role','status');
    const generation=epoch, source=value.landing_source;
    const path='/api/tenants/'+encodeURIComponent(tenant);
    const url=path+'/campaigns/'+encodeURIComponent(cid)+'/rfq-links/'+encodeURIComponent(value.id);
    const current=()=>generation===epoch && box.isConnected;
    let busy=false;
    function action(parent,title,handler){
      const button=node(parent,'button',title);button.type='button';
        if(title==='Kiểm tra lại')button.className='secondary';
      button.onclick=()=>{if(!busy && current())handler();};
    }
    async function refresh(destination,payload){
      if(busy || !current())return;
      const restore=box.contains(document.activeElement);
      busy=true;body.inert=true;
      info.textContent=destination?'Đang ghi quyết định…':'Đang kiểm tra phiếu…';
      try{
        if(destination)await api(destination,'POST',payload);
        if(!current())return;
        const data=await api(url);
        if(current()){info.textContent='';draw(data);}
      }catch(e){
        if(!current())return;
        // A revoked role or stale decision must not leave contact inputs and stale controls active.
        body.replaceChildren();box.dataset.state='unknown';
        info.textContent=[401,403,404].includes(e.status)?'Không còn quyền đối chiếu phiếu này.':
          e.status===409?'Thông tin không khớp hoặc phiếu đã đổi. Kiểm tra lại trước khi xác nhận.':
          'Chưa xác nhận được kết quả. Kiểm tra lại phiếu trước khi thử tiếp.';
        action(body,'Kiểm tra lại',()=>refresh());
      }finally{
        body.inert=false;busy=false;
        if(restore && current() && document.activeElement===document.body)summary.focus({preventScroll:true});
      }
    }
    function draw(data){
      body.replaceChildren();box.dataset.state=data.state;
      const state=data.state, pending=state==='pending', proposedByMe=pending && data.proposal.actor===actor;
      const blocked=data.blocked || (pending || state==='suspended' || !data.form_key?data.reason:null);
      const labels={separate:'Chưa liên kết',pending:'Chờ duyệt độc lập',approved:'Đã đối chiếu',
        suspended:'Tạm dừng liên kết',rejected:'Đã từ chối liên kết',revoked:'Đã thu hồi liên kết'};
      node(body,'strong',labels[state]+' · Phiên bản '+data.revision);
      const reason={inactive_request:'Phiếu đã đóng.',no_quote_permission:'Không còn đồng ý nhận báo giá.',
        revision_changed:'Phiếu hoặc hồ sơ đã thay đổi. Từ chối đề xuất cũ trước khi lập lại.',
        placement_changed:'Biểu mẫu đã chuyển hồ sơ.',ambiguous_contact:'Liên hệ còn mâu thuẫn. Cần kiểm tra lại hồ sơ.'};
      if(blocked)node(body,'p',reason[blocked]||'Chưa đủ căn cứ từ phiếu gốc. Giữ riêng yêu cầu.');
      if(blocked==='no_quote_permission' && !card.dataset.quoteBlocked){
        card.dataset.quoteBlocked='true';
        const routing=card.querySelector(':scope > form');
        if(routing){
          for(const el of routing.elements)el.disabled=true;
          node(body,'p','Đọc lại bàn giao để cập nhật các thao tác còn được phép.');
        }
        card.querySelector('.desk-wait')?.remove();
        card.querySelector('.rfq-due')?.remove();
        card.dispatchEvent(new Event('rfq-stop'));
      }
      if(state==='approved')node(body,'p','Hồ sơ '+data.lead_id+' · Chỉ đối chiếu nội bộ. Không cấp quyền gửi tin.');
      if(proposedByMe)node(body,'p','Cần quản trị viên khác đối chiếu biểu mẫu gốc.');
      const decision=kind=>({key:crypto.randomUUID(),synthetic:true,decision:kind,expected_revision:data.revision,
        proposal_id:data.proposal_id,expected_digest:data.digest});
      const capture=!data.contact_fields && data.form_key && !pending && !['approved','suspended'].includes(state);
      const canReview=!blocked && (capture || data.candidate || (pending && !proposedByMe));
      let form;
      if(canReview){
        node(body,'p',capture?'Chưa có biểu mẫu. Chỉ ghi dữ liệu thử đã được đồng ý cho đúng phiếu này.':
          'Nhập lại liên hệ trên biểu mẫu gốc của phiếu này. Chỉ dùng dữ liệu thử.');
        form=node(body,'form');form.autocomplete='off';
        const inputs={}, purposes=[];
        if(capture)inputs.name=field(form,'Họ tên mẫu','text');
        for(const key of data.contact_fields||['phone']){
          const input=field(form,key==='phone'?'Số điện thoại':'Email',key==='phone'?'tel':'email');
          input.autocomplete='off';inputs[key]=input;
        }
        if(capture){
          inputs.name.maxLength=200;
          const confirm=field(form,'Đã đối chiếu đồng ý nhận báo giá cho đúng phiếu thử','checkbox');
          confirm.required=true;
          node(form,'small','Chỉ chọn thêm mục đích đã được đồng ý riêng trên phiếu thử. Không gửi tin.');
          for(const [purpose,wording] of [['offers','Đồng ý nhận ưu đãi'],['service_follow_up','Đồng ý hỗ trợ sau bán']]){
            const input=field(form,wording,'checkbox');input.required=false;
            purposes.push({input,purpose,wording});
          }
        }
        const send=node(form,'button',capture?'Ghi biểu mẫu thử':pending?'Duyệt liên kết':'Đề xuất liên kết');
        send.type='submit';
        form.onsubmit=e=>{
          e.preventDefault();
          if(!current() || busy || !form.reportValidity())return;
          const evidence=Object.fromEntries(Object.entries(inputs).map(([key,input])=>[key,input.value.trim()]));
          if(capture){
            refresh(path+'/clients/'+encodeURIComponent(source.client_id)+'/leads/forms',{
              key:data.form_key,synthetic:true,brand_id:source.brand_id,form:'Phiếu báo giá',page:'/bao-gia',
              received_at:value.occurred_at,need:'Yêu cầu báo giá mẫu',email:null,...evidence,
              consents:[{purpose:'quote_request',wording:'Đã đối chiếu đồng ý nhận báo giá trên phiếu thử'},
                ...purposes.filter(p=>p.input.checked).map(({purpose,wording})=>({purpose,wording}))]});
          }else if(pending)refresh(url+'/decisions',{...decision('approve'),...evidence});
          else refresh(url+'/proposals',{key:crypto.randomUUID(),synthetic:true,expected_revision:data.revision,
            source_id:data.source_id,rfq_revision:data.rfq_revision,...data.candidate,...evidence});
        };
      }
      const controls=node(body,'div');controls.className='rfq-actions';
      if(pending || ['approved','suspended'].includes(state)){
        const title=pending?'Từ chối liên kết':'Thu hồi liên kết';
        action(controls,title,()=>{
          if(window.confirm(title+' cho riêng phiếu này?'))refresh(url+'/decisions',decision(pending?'reject':'revoke'));
        });
      }
      action(controls,'Kiểm tra lại',async()=>{
        if(!form || await mayLeave({within:form}))refresh();
      });
    }
    box.ontoggle=()=>{
      if(box.open && !busy && !body.querySelector('input'))refresh();
    };
  }

  // Only a current, assigned landing inquiry may carry a commercial recommendation.
  // The read panel is a sibling of the action form: checking a source never redraws a draft.
  function salesAdvice(card,value,step){
    const generation=epoch, path=root()+'/sales_recipient/rfqs/'+encodeURIComponent(value.id)+'/advice';
    const current=()=>generation===epoch && active==='sales_recipient' && card.isConnected;
    const box=node(card,'details');box.className='rfq-advice';
    card.insertBefore(box,step.form);
    node(box,'summary','Gợi ý tư vấn');
    const area=node(box,'div'), status=node(area,'p'), content=node(area,'div');
    status.setAttribute('role','status');
    const retry=node(area,'button','Kiểm tra lại nguồn');retry.type='button';retry.className='secondary';
    let digest=null, ticket=0, placeholder;

    function state(kind,message){
      digest=null;content.replaceChildren();status.textContent=message;
      box.dataset.state=kind;
      if(['stale','source_unavailable'].includes(kind)){
        card.dispatchEvent(new CustomEvent('rfq-evidence',{detail:kind}));
      }
      if(kind==='blocked' || kind==='stale'){
        // Leave unsaved notes intact. A stale revision requires a new inbox read.
        for(const option of step.options)option.disabled=kind==='stale' || option.value!=='reject';
        if(kind==='stale')step.disabled=true;
        else if(step.value!=='reject'){
          if(!placeholder){
            placeholder=new Option('Chọn từ chối hoặc đọc lại','',true,true);
            placeholder.disabled=true;step.prepend(placeholder);
          }
          step.value='';step.required=true;
        }
      }
    }

    function questions(items){
      if(!items?.length)return;
      const groups=node(content,'div');groups.className='rfq-questions';
      for(const required of [true,false]){
        const rows=items.filter(item=>item.required===required);
        if(!rows.length)continue;
        const group=node(groups,'section');group.className=required?'rfq-required':'rfq-optional';
        node(group,'h5',required?'Cần xác minh trước khi chuyển bước':'Hỏi thêm nếu phù hợp');
        const list=node(group,'ul');
        for(const row of rows)node(list,'li',row.text);
        if(!required)node(group,'small','Không ghi ngân sách hoặc danh tính người quyết định vào ghi chú.');
      }
    }

    const modes={adjust_quantity:'Xác minh mức đặt tối thiểu',clarify:'Làm rõ nhu cầu',
      review_terms:'Rà soát điều kiện bán',check_quote:'Đối chiếu bản báo giá'};
    function validAlternatives(data,pin){
      if(!Object.hasOwn(data,'alternatives'))return true;
      const {draft,alternatives}=data;
      if(draft.mode!=='adjust_quantity' || !Array.isArray(alternatives) ||
         !alternatives.length || alternatives.length>3)return false;
      const text=s=>typeof s==='string' && !!s.trim();
      const lines=list=>Array.isArray(list) && list.every(text);
      const amount=n=>typeof n==='string' && /^\d+(?:\.\d+)?$/.test(n) && Number.isFinite(Number(n)) && Number(n)>0;
      const pins=new Set([draft.price_claim_digest,draft.fact?.claim_digest]);
      for(const row of alternatives){
        if(!text(row?.name) || !text(row.sku) || !text(row.unit_label) || row.unit_label!==draft.unit_label ||
           !amount(row.quantity) || row.quantity!==draft.requested_quantity ||
           !amount(row.minimum_quantity) || Number(row.minimum_quantity)>Number(row.quantity) ||
           !pin(row.price_claim_digest) || pins.has(row.price_claim_digest) || !lines(row.conditions) ||
           !text(row.valid_until) || !/T.*(?:Z|[+-]\d\d:\d\d)$/.test(row.valid_until) || !Number.isFinite(Date.parse(row.valid_until)) ||
           !pin(row.fact?.claim_digest) || !text(row.fact.wording) || !lines(row.fact.qualifiers))return false;
        pins.add(row.price_claim_digest);
        if(pins.has(row.fact.claim_digest))return false;
        pins.add(row.fact.claim_digest);
      }
      return true;
    }
    function validDraft(data){
      const {offer,draft}=data, source=value.landing_source;
      const pin=x=>typeof x==='string' && /^[a-f0-9]{64}$/.test(x);
      if(!pin(data.digest) || !offer?.text || !pin(offer.source_digest) || !pin(offer.plan_digest) ||
         offer.source_digest!==source.package_digest || offer.plan_digest!==source.plan_digest ||
         !draft || !Object.hasOwn(modes,draft.mode) || !draft.script || !Array.isArray(draft.checks) ||
         !pin(draft.price_claim_digest) || draft.requested_quantity!==value.quantity)return false;
      const adjusting=value.missing?.includes('commercial_moq');
      const mode=adjusting?'adjust_quantity':value.missing?.length?'clarify':
        value.state==='quoted' || value.opportunity?.versions?.length?'check_quote':'review_terms';
      if(draft.mode!==mode || draft.candidate_quantity!==(adjusting?value.minimum_order_quantities?.[0]:null))return false;
      if(!validAlternatives(data,pin))return false;
      const fact=draft.fact;
      if(fact!=null && (!pin(fact.claim_digest) || typeof fact.wording!=='string' ||
         !Array.isArray(fact.qualifiers) || fact.qualifiers.some(q=>typeof q!=='string')))return false;
      const estimate=draft.estimate;
      if(estimate==null)return true;
      // Only a complete, accepted request without a versioned quotation can carry a reference total.
      const stock=estimate.stock_basis;
      if(estimate.stock_verified!==!!stock || (stock && (!pin(stock.claim_digest) || !Array.isArray(stock.qualifiers) ||
         !Number.isFinite(Date.parse(stock.observed_at)) || (stock.valid_until!=null && !Number.isFinite(Date.parse(stock.valid_until))))))return false;
      return value.state==='accepted' && mode==='review_terms' &&
        Number.isSafeInteger(estimate.amount_vnd) && estimate.amount_vnd>0 && Array.isArray(estimate.conditions) &&
        (estimate.valid_until==null || Number.isFinite(Date.parse(estimate.valid_until))) && typeof estimate.stock_verified==='boolean';
    }
    function showAlternatives(draft,rows){
      if(draft.mode!=='adjust_quantity')return;
      if(!rows){
        node(content,'p','Chưa có biến thể khác đủ căn cứ để đề xuất cho số lượng này.').className='rfq-no-alternative';
        return;
      }
      const section=node(content,'section');section.className='rfq-alternatives';
      node(section,'h5','Nếu khách muốn giữ '+draft.requested_quantity+' '+draft.unit_label);
      node(section,'p','Số lượng này phù hợp với bậc giá của các biến thể cùng sản phẩm dưới đây. Hỏi khách về đặc điểm cần giữ trước khi đề xuất.');
      const list=node(section,'div');list.className='rfq-variant-list';
      for(const row of rows){
        const item=node(list,'div');item.className='rfq-variant';
        node(item,'h6',row.name+' · SKU '+row.sku);
        node(item,'strong','Mức tối thiểu áp dụng '+row.minimum_quantity+' '+row.unit_label+' · Nhu cầu '+row.quantity+' '+row.unit_label);
        node(item,'p',row.fact.wording);
        for(const note of row.fact.qualifiers)node(item,'p',note);
        if(row.conditions.length){
          node(item,'strong','Điều kiện áp dụng');
          const terms=node(item,'ul');
          for(const line of row.conditions)node(terms,'li',line);
        }
        node(item,'p','Căn cứ hết hiệu lực sớm nhất lúc '+quoteTime(row.valid_until));
        node(item,'small','Căn cứ mô tả '+row.fact.claim_digest.slice(0,12)+' · Căn cứ giá '+row.price_claim_digest.slice(0,12));
      }
      node(section,'p','Giữ nguyên phiếu hiện tại. Nếu khách xác nhận đổi biến thể, lập yêu cầu báo giá riêng rồi kiểm tra lại giá, tồn kho và lịch giao. Chưa có cam kết cung ứng.');
    }
    function solution({offer,draft,alternatives}){
      const group=node(content,'section');group.className='rfq-solution';group.dataset.mode=draft.mode;
      node(group,'h5',modes[draft.mode]);
      if(draft.requested_quantity!=null){
        const amount=n=>n+' '+draft.unit_label;
        const candidate=draft.candidate_quantity==null?'':' · Cần xác nhận '+amount(draft.candidate_quantity);
        node(group,'strong','Theo phiếu đã lưu · '+amount(draft.requested_quantity)+candidate);
      }
      node(group,'p',offer.text).className='rfq-offer';
      if(draft.fact){
        const fact=node(group,'div');fact.className='rfq-fact';
        node(fact,'strong','Mô tả đã duyệt · '+draft.fact.claim_digest.slice(0,12));
        node(fact,'p',draft.fact.wording);
        for(const qualifier of draft.fact.qualifiers)node(fact,'p',qualifier);
      }
      const script=node(group,'div');script.className='rfq-script';
      node(script,'strong','Gợi ý cách trao đổi');
      node(script,'p',draft.script);
      const estimate=draft.estimate;
      if(estimate){
        const price=node(group,'div');price.className='rfq-estimate';
        node(price,'strong',estimate.amount_vnd.toLocaleString('vi-VN')+' VND');
        node(price,'p','Tham khảo nội bộ, đã gồm thuế. Chưa phải báo giá.');
        for(const term of estimate.conditions)node(price,'p',term);
        if(estimate.valid_until)node(price,'p','Hiệu lực nguồn giá đến '+quoteTime(estimate.valid_until));
        if(estimate.stock_basis){
          const stock=estimate.stock_basis;
          node(price,'p','Ghi nhận tồn kho lúc '+quoteTime(stock.observed_at)+' · '+stock.claim_digest.slice(0,12));
          for(const note of stock.qualifiers)node(price,'p',note);
          if(stock.valid_until)node(price,'p','Hiệu lực nguồn tồn kho đến '+quoteTime(stock.valid_until));
        }
        node(price,'p',estimate.stock_verified?'Đã kiểm tra nguồn tồn kho. Chưa giữ hàng.':'Chưa xác minh tồn kho.');
      }
      if(draft.checks.length){
        node(group,'strong','Việc cần kiểm tra');
        const checks=node(group,'ul');
        for(const check of draft.checks)node(checks,'li',check);
      }
      node(group,'small','Nguồn '+offer.source_digest.slice(0,12)+' · Kế hoạch '+offer.plan_digest.slice(0,12)+
        ' · Căn cứ giá '+draft.price_claim_digest.slice(0,12));
      showAlternatives(draft,alternatives);
    }

    card.addEventListener('quote-conflict',()=>{
      if(!current() || ['blocked','stale'].includes(box.dataset.state))return;
      ticket++;
      state('error','Báo giá hoặc nguồn có thể đã đổi. Kiểm tra lại trước khi dùng nháp.');
    });

    // Retain only the last verified digest or absence of evidence. Never reuse the previous wording or price.
    let previous;
    function comparison(next){
      const prior=previous;
      previous=next;
      if(!prior)return '';
      if(prior===next)return 'Đã kiểm tra lại, nội dung không đổi. ';
      return next==='source_unavailable'?'Đã ẩn phương án cũ. ':'Nội dung hoặc quyền đã đổi. Xem lại trước khi sử dụng. ';
    }

    async function refresh(){
      if(!current() || ['stale','blocked'].includes(box.dataset.state))return;
      const request=++ticket;
      state('loading','Đang kiểm tra nguồn và quyền xử lý…');
      try{
        const data=await api(path);
        if(request!==ticket || !current())return;
        if(data.rfq_id!==value.id || data.revision!==value.revision){
          state('stale','Phiếu đã đổi. Đọc lại bàn giao trước khi tiếp tục.');
          retry.hidden=true;return;
        }
        if(data.state==='blocked'){
          state('blocked','Đã dừng xử lý báo giá. Chỉ có thể từ chối phiếu này.');
          card.dataset.quoteBlocked='true';
          card.querySelector('.rfq-due')?.remove();
          card.dispatchEvent(new Event('rfq-stop'));
          retry.hidden=true;return;
        }
        if(data.state==='ready' && validDraft(data)){
          state('ready',comparison(data.digest)+'Chỉ dùng nội bộ. Chỉ ghi điều khách đã xác nhận.');
          digest=data.digest;
        }else if(data.state==='source_unavailable'){
          state('source_unavailable',comparison(data.state)+'Không còn nguồn hợp lệ. Chỉ làm rõ nhu cầu.');
        }else{
          state('error','Chưa xác minh được nguồn. Hãy kiểm tra lại.');return;
        }
        questions(data.questions);
        if(digest)solution(data);
      }catch(error){
        if(request!==ticket || !current())return;
        if([401,403,404].includes(error.status)){
          card.dispatchEvent(new Event('rfq-lost'));
          card.remove();notice.textContent='Phiếu không còn trong quyền xử lý. Đọc lại bàn giao.';
          // A missing card can also mean the entire campaign grant has ended.
          let access;
          if(error.status===404){
            try{access=await api(root()+'/access');}catch{access=null;}
          }
          if(generation===epoch && !access?.roles?.includes('sales_recipient')){
            clear();notice.textContent='Không xác minh được quyền Sales. Chọn lại chiến dịch.';
          }
        }else state('error','Chưa kiểm tra được nguồn. Thử lại khi có kết nối.');
      }
    }

    retry.onclick=refresh;
    box.ontoggle=()=>{if(box.open)refresh();};
    return {
      refresh,
      prepare(payload){
        if(!current() || step.disabled || !step.value)return false;
        if(step.selectedOptions[0]?.disabled){step.focus();return false;}
        if(step.value==='reject')return true;
        // A verification in flight or a failed recheck must not turn a bound decision into an unbound one.
        if(['loading','error'].includes(box.dataset.state)){
          status.textContent=box.dataset.state==='loading'?'Chờ kiểm tra nguồn xong rồi ghi nhận.':'Kiểm tra lại nguồn trước khi ghi nhận.';
          (box.open?retry:box.querySelector('summary')).focus();
          return false;
        }
        if(digest && payload.kind==='consultation')payload.advice_digest=digest;
        return true;
      }
    };
  }

  // The inbox supplies immutable evidence for each revision. A new proposal supersedes every older approval.
  function paymentEvidence(version){
    const p=version.terms.payment;
    const pin=s=>typeof s==='string' && /^[a-f0-9]{64}$/.test(s);
    const text=s=>typeof s==='string' && !!s.trim();
    if(!p || !text(p.wording) || !pin(p.policy_digest) || !(p.claim_digest===null || pin(p.claim_digest)) ||
       !Array.isArray(p.qualifiers) || !p.qualifiers.every(text) ||
       !(p.valid_until===null || (text(p.valid_until) && Number.isFinite(Date.parse(p.valid_until)))))return null;
    const scope=p.applicability;
    if(!scope || typeof scope!=='object' || Array.isArray(scope) ||
       Object.keys(scope).some(key=>!['unit','minimum','maximum'].includes(key)) ||
       (Object.hasOwn(scope,'unit') && scope.unit!==version.unit) ||
       (('minimum' in scope || 'maximum' in scope) && !scope.unit))return null;
    const qty=Number(version.quantity);
    if(!Number.isFinite(qty) || qty<=0)return null;
    for(const key of ['minimum','maximum']){
      if(!Object.hasOwn(scope,key))continue;
      const bound=Number(scope[key]);
      if(!text(scope[key]) || !Number.isFinite(bound) || bound<=0 || (key==='minimum'?qty<bound:qty>bound))return null;
    }
    return p;
  }
  function showPayment(body,version,payment,unit){
    const box=node(body,'section');box.className='rfq-payment';
    node(box,'h5','Điều kiện thanh toán khi lập bản '+version.number);
    node(box,'strong',payment.wording);
    for(const qualifier of payment.qualifiers)node(box,'p',qualifier);
    const scope=payment.applicability, limits=[];
    if(scope.minimum)limits.push('Từ '+scope.minimum+' '+unit);
    if(scope.maximum)limits.push('Tối đa '+scope.maximum+' '+unit);
    if(!limits.length && scope.unit)limits.push('Đơn vị áp dụng · '+unit);
    if(limits.length)node(box,'p',limits.join(' · '));
    if(payment.valid_until)node(box,'p','Căn cứ có hiệu lực đến '+quoteTime(payment.valid_until));
    const pin=payment.claim_digest?' · Tuyên bố '+payment.claim_digest.slice(0,12):'';
    node(box,'small','Chính sách '+payment.policy_digest.slice(0,12)+pin);
  }
  function manualQuote(value){
    // Old accepted and quoted requests predate quote_source. Never infer consent from that absence.
    return (value.quote_source===undefined || value.quote_source==='manual') &&
      !['landing_source','landing_digest','intake'].some(key=>Object.hasOwn(value,key));
  }
  // Build a separate paper document from the checked public projection. Never copy a desk card.
  function printQuotation(sheet,version,money){
    const tax={included:'Đã bao gồm thuế',excluded:'Chưa bao gồm thuế',unknown:'Thuế chưa xác định'};
    const text=s=>typeof s==='string' && s.trim();
    const current=end=>end===null || Date.parse(end)>Date.now();
    const matches=(line,saved)=>line.total_vnd===saved.amount_vnd && line.source_total_vnd===saved.terms.amount_vnd &&
      line.adjustment_vnd===line.total_vnd-line.source_total_vnd && current(line.valid_until);
    if(sheet.notice!=='Bản thử, chưa gửi khách' || sheet.recipient!=='' || sheet.version!==version.number ||
        sheet.code!==version.digest.slice(0,12) || sheet.approved_at!==version.approval.at || !matches(sheet,version) ||
        sheet.fulfilment!=='Chưa giữ hàng, chưa hẹn ngày giao.' || !!sheet.lines!==!!version.lines)return false;
    const rows=sheet.lines||[sheet], saved=version.lines||[version];
    if(!Array.isArray(rows) || !rows.length || rows.length!==saved.length ||
        rows.reduce((sum,line)=>sum+line.total_vnd,0)!==sheet.total_vnd)return false;
    const paper=document.createElement('article');paper.id='rfq-print';
    node(paper,'strong',sheet.notice);
    node(paper,'h1','Báo giá · Bản '+sheet.version+' · '+sheet.code);
    node(paper,'p','Duyệt lúc '+quoteTime(sheet.approved_at));
    node(paper,'p','Kính gửi ...............................................................................');
    for(const [i,line] of rows.entries()){
      const source=saved[i], price=source.terms.price;
      const notes=[line.price_conditions,line.price_qualifiers,line.payment_qualifiers,line.stock_qualifiers];
      if(!matches(line,source) || !text(line.product) || (sheet.lines && line.product!==source.product) ||
          line.quantity!==source.quantity || line.unit!==source.unit || !Number.isSafeInteger(line.price_vnd) ||
          line.price_vnd!==price.amount_minor || line.basis_quantity!==price.basis_quantity ||
          !Object.hasOwn(tax,line.tax) || line.tax!==price.tax || !text(line.payment) || !line.payment_limits ||
          !notes.every(list=>Array.isArray(list) && list.every(text)))return false;
      const item=node(paper,'section');
      node(item,'h2',(sheet.lines?'Dòng '+(i+1)+' · ':'')+line.product);
      node(item,'p','Số lượng · '+line.quantity+' '+line.unit);
      node(item,'p','Đơn giá nguồn · '+money(line.price_vnd)+' / '+line.basis_quantity+' '+line.unit);
      if(line.adjustment_vnd){
        node(item,'p','Tổng theo nguồn · '+money(line.source_total_vnd));
        node(item,'p','Điều chỉnh đã duyệt · '+money(line.adjustment_vnd));
      }
      node(item,'h2',(sheet.lines?'Thành tiền · ':'Tổng đã duyệt · ')+money(line.total_vnd));
      node(item,'p',tax[line.tax]);
      for(const detail of new Set([...line.price_conditions,...line.price_qualifiers]))node(item,'p',detail);
      node(item,'h2','Điều kiện thanh toán');
      node(item,'p',line.payment);
      const limits=line.payment_limits;
      if(limits.minimum)node(item,'p','Từ '+limits.minimum+' '+line.unit);
      if(limits.maximum)node(item,'p','Tối đa '+limits.maximum+' '+line.unit);
      for(const detail of line.payment_qualifiers)node(item,'p',detail);
      node(item,'h2','Hiệu lực và giao hàng');
      node(item,'p',line.valid_until?'Căn cứ có hiệu lực đến '+quoteTime(line.valid_until):'Chưa xác định hạn hiệu lực.');
      for(const detail of line.stock_qualifiers)node(item,'p',detail);
    }
    if(sheet.lines){
      node(paper,'h2','Tổng đã duyệt · '+money(sheet.total_vnd));
      node(paper,'p',sheet.valid_until?'Hiệu lực toàn bộ đến '+quoteTime(sheet.valid_until):'Chưa xác định hạn hiệu lực.');
    }
    node(paper,'strong',sheet.fulfilment);
    // Remove even if printing is blocked, cancelled or the browser omits afterprint.
    document.body.append(paper);
    document.body.dataset.rfqPrint='true';
    try{window.print();}
    finally{paper.remove();delete document.body.dataset.rfqPrint;}
    return true;
  }
  function showQuoteTerms(body,value,line,version,money){
    const terms=line.terms;
    const price=terms.price, stock=terms.stock;
    if(price){
      const unit=value.intake?.fields?.find(f=>f.maps_to==='quantity' && f.unit===price.unit)?.unit_label || price.unit;
      const delta=Number.isSafeInteger(line.amount_vnd)?line.amount_vnd-terms.amount_vnd:0;
      if(delta)node(body,'strong',(delta<0?'Giảm ':'Tăng ')+money(Math.abs(delta))+' so với nguồn');
      node(body,'p','Số lượng '+line.quantity+' '+unit+' · '+money(price.amount_minor)+' / '+price.basis_quantity+' '+unit);
      const notes=[price.tax==='included'?'Giá đã bao gồm thuế':null,price.conditions,price.qualifiers].flat().filter(Boolean);
      node(body,'p',[...new Set(notes)].join(' · '));
      if(price.valid_until)node(body,'small','Giá đến '+quoteTime(price.valid_until));
    }
    if(stock){
      node(body,'p','Ghi nhận còn hàng lúc '+quoteTime(stock.observed_at)+'. Cần xác minh số lượng và ngày giao.');
      if(stock.qualifiers?.length)node(body,'p',stock.qualifiers.join(' · '));
      if(stock.valid_until)node(body,'small','Nguồn tồn có hiệu lực đến '+quoteTime(stock.valid_until));
    }
    const payment=paymentEvidence(line);
    const unit=value.intake?.fields?.find(f=>f.maps_to==='quantity' && f.unit===line.unit)?.unit_label || line.unit;
    if(payment)showPayment(body,version,payment,unit);
    const missing=new Set(terms.missing);
    if(!payment)missing.add('payment'); // A historical quote may predate payment evidence.
    if(!terms.ready || missing.size){
      const labels={price:'giá',stock:'tồn kho',payment:'điều kiện thanh toán',commercial_moq:'số lượng tối thiểu',moq:'số lượng tối thiểu'};
      const names=[...missing].map(key=>labels[key]||'điều kiện bán');
      node(body,'p','Thiếu nguồn '+(names.join(', ')||'điều kiện bán')+'. Cần lập bản mới sau khi bổ sung.').className='rfq-stop';
    }
    return !!(terms.ready && !missing.size && price && stock && Number.isSafeInteger(line.amount_vnd) && line.amount_vnd>0);
  }
  function editQuoteLines(form,value,latest,total,save,info,current){
    const start=node(form,'button',latest?.lines?'Sửa các dòng báo giá':'Sửa số lượng hoặc thêm mặt hàng');
    start.type='button';start.className='secondary';form.insertBefore(start,save);
    const rows=[];
    let read=()=>null;
    if(latest?.lines){total.parentElement.hidden=true;save.hidden=true;save.disabled=true;}
    start.addEventListener('click',async()=>{
      if(!current())return;
      start.disabled=true;save.disabled=true;form.dataset.readingItems='true';info.textContent='Đang đọc danh mục…';
      const path=root()+'/sales_recipient/rfqs/'+encodeURIComponent(value.id)+'/quote-items';
      let catalog;
      try{
        const data=await api(path);
        if(!current())return;
        catalog=data.items;
        if(!Array.isArray(catalog) || catalog.some(item=>!item.product_id || !item.product || !item.unit))throw new Error();
      }catch(error){
        if(!current())return;
        if([401,403,404].includes(error.status)){await load();return;}
        start.disabled=false;save.disabled=!!latest?.lines;
        info.textContent='Chưa đọc được danh mục. Thử lại hoặc đọc lại bàn giao.';
        return;
      }finally{delete form.dataset.readingItems;}
      info.textContent='';start.remove();
      const items=catalog.filter(item=>item.product_id!==value.product_id || item.unit!==value.unit);
      const block=node(form,'div');block.className='rfq-lines';
      node(block,'small','Dòng đầu cập nhật số lượng trên phiếu. Để trống thành tiền để tính theo nguồn.');
      const list=node(block,'div'), add=node(block,'button','Thêm dòng');
      add.type='button';add.className='secondary';
      function check(){
        const choices=new Set();
        for(const [i,row] of rows.entries()){
          row.title.textContent='Dòng '+(i+1);
          if(!row.pick)continue;
          const selected=row.pick.value;
          row.pick.setCustomValidity(selected && choices.has(selected)?'Mặt hàng và đơn vị đã có trên báo giá.':'');
          if(selected)choices.add(selected);
        }
        add.disabled=rows.length>=50 || rows.length>items.length;
      }
      function append(previous){
        const row=node(list,'fieldset');row.className='rfq-line-input';
        const title=node(row,'legend'), first=!rows.length;
        let pick;
        if(first){
          const product=catalog.find(item=>item.product_id===value.product_id && item.unit===value.unit);
          node(row,'strong',(product?.product || previous?.product || 'Mặt hàng trên phiếu')+' · '+value.unit);
        }else{
          pick=field(row,'Mặt hàng',null,[['','Chọn mặt hàng'],...items.map((item,n)=>[String(n),item.product+' · '+item.unit])]);
          pick.required=true;
          if(previous){
            const n=items.findIndex(item=>item.product_id===previous.product_id && item.unit===previous.unit);
            if(n>=0)pick.value=String(n);
            else node(row,'small',previous.product+' không còn trong danh mục. Chọn lại hoặc bỏ dòng.');
          }
        }
        const qty=field(row,'Số lượng','number');
        function setUnit(){
          const unit=pick?items[pick.value]?.unit:value.unit;
          const discrete=['piece','box','machine','visit','participant','subscription_month','subscription_year','service'].includes(unit);
          qty.min=qty.step=discrete?'1':'0.001';
        }
        setUnit();qty.value=previous?.quantity || '';
        const amount=field(row,'Thành tiền đề xuất (VND)','number');
        amount.required=false;amount.min='1';amount.max=total.max;amount.step='1';
        if(previous?.amount_vnd && previous.amount_vnd!==previous.terms?.amount_vnd)amount.value=previous.amount_vnd;
        if(pick){
          pick.addEventListener('change',()=>{amount.value='';setUnit();check();});
          const remove=node(row,'button','Bỏ dòng');remove.type='button';remove.className='secondary';
          remove.addEventListener('click',()=>{
            if(!current())return;
            rows.splice(rows.findIndex(item=>item.pick===pick),1);row.remove();check();add.focus();
          });
        }
        rows.push({title,pick,qty,amount});check();
        return pick;
      }
      for(const previous of latest?.lines || [{quantity:value.quantity,amount_vnd:total.value}])append(previous);
      total.parentElement.remove();
      add.addEventListener('click',()=>{if(current() && !add.disabled)append().focus();});
      form.insertBefore(block,save);save.hidden=false;save.disabled=false;
      rows[0].qty.focus();
      read=()=>rows.map(({pick,qty,amount})=>{
        const item=pick?items[Number(pick.value)]:value;
        const line={product_id:item.product_id,unit:item.unit,quantity:String(qty.valueAsNumber)};
        if(amount.value)line.amount_vnd=amount.valueAsNumber;
        return line;
      });
    });
    return ()=>read();
  }
  function quotation(card,value,blocked,review){
    const deal=value.opportunity, status=deal?.status||'open', versions=deal?.versions||[], latest=versions.at(-1);
    const manual=manualQuote(value), needsConsent=manual && !value.manual_consent;
    const channels={phone:'Điện thoại',message:'Tin nhắn',showroom:'Cửa hàng'};
    const titles={open:'Đang mở',draft:'Bản nháp',approved:'Đã duyệt nội bộ',won:'Đã chốt',lost:'Đã mất cơ hội',cancelled:'Đã hủy'};
    const money=n=>Number.isSafeInteger(n)?n.toLocaleString('vi-VN')+' VND':'Chưa xác định';
    const box=node(card,'details');box.className='rfq-quote';
    box.dataset.state=status;box.dataset.rfq=value.id;
    const summary=node(box,'summary','Cơ hội và báo giá · '+titles[status]);
    const body=node(box,'div');
    if(deal?.id)node(body,'small','Cơ hội '+deal.id);
    if(manual && value.manual_consent && !blocked){
      const consent=value.manual_consent;
      node(body,'small','Đồng ý nhận báo giá · '+channels[consent.channel]+' · '+quoteTime(consent.given_at));
    }
    node(body,'p','Chỉ ghi nhận nội bộ. Hệ thống không gửi báo giá, giữ hàng hay ghi doanh thu.');
    if(deal?.order_id)node(body,'small','Đơn nội bộ '+deal.order_id);
    if(deal?.won_reason)node(body,'p','Lý do chốt trước khi hủy · '+deal.won_reason);
    if(deal?.reason)node(body,'p','Lý do · '+deal.reason);
    let canApprove=false,canWin=false,gate;
    if(latest){
      const terms=latest.terms;
      node(body,'strong','Bản '+latest.number+' · '+money(latest.amount_vnd));
      if(latest.previous_quantity && latest.previous_quantity!==latest.quantity){
        node(body,'small','Số lượng trên phiếu · '+latest.previous_quantity+' → '+latest.quantity+' '+latest.unit);
      }
      node(body,'p','Tổng theo nguồn · '+money(terms.amount_vnd));
      const lines=latest.lines || [latest];
      let allReady=lines.length>0;
      for(const [i,line] of lines.entries()){
        const item=latest.lines?node(body,'section'):body;
        if(latest.lines){
          item.className='item rfq-line';
          node(item,'h5','Dòng '+(i+1)+' · '+line.product+' · '+money(line.amount_vnd));
          if(!line.terms.price)node(item,'p','Số lượng '+line.quantity+' '+line.unit);
        }
        if(!showQuoteTerms(item,value,line,latest,money))allReady=false;
      }
      node(body,'small','Bằng chứng tại lúc lập. Hệ thống kiểm lại khi duyệt hoặc chốt.');
      const history=node(body,'ol');history.className='rfq-versions';
      for(const v of versions){
        const approval=v.approval?'Đã duyệt lúc '+quoteTime(v.approval.at):'Chưa duyệt';
        node(history,'li','Bản '+v.number+' · '+money(v.amount_vnd)+' · '+approval+(v===latest?'':' · Đã thay thế'));
      }
      if(!blocked && ['draft','approved'].includes(status) && ['accepted','quoted'].includes(value.state)){
        // Approval belongs to this version. A receipt from an earlier grant is historical only.
        const owner=active==='business_owner', self=latest.author_id===actor;
        const pin=s=>typeof s==='string' && /^[a-f0-9]{64}$/.test(s);
        const complete=terms.ready===true && allReady && lines.reduce((sum,line)=>sum+line.amount_vnd,0)===latest.amount_vnd &&
          Number.isSafeInteger(latest.amount_vnd) &&
          latest.amount_vnd>0 && pin(latest.digest) && pin(latest.seller_grant_digest);
        const valid=review && typeof review.can_approve==='boolean' && typeof review.can_win==='boolean' &&
          review.reason==='ready' && complete && (owner && status==='draft' && !self && value.state==='accepted' && !latest.approval?
            review.can_approve && !review.can_win:status==='approved' && value.state==='quoted' && latest.approval &&
            !review.can_approve && (owner?!review.can_win:review.can_win && self));
        canApprove=!!(valid && review.can_approve);
        canWin=!!(valid && review.can_win);
        const messages={
          independent_review:self?'Cần người khác duyệt bản do bạn lập.':'Cần người phụ trách kinh doanh khác người lập duyệt bản này.',
          redraft:'Căn cứ đã đổi. Sales cần lập bản mới và xin duyệt lại.',
          authority_changed:'Quyền xử lý hoặc phê duyệt đã đổi. Kiểm tra lại phân công trước khi lập và duyệt bản mới.',
          missing_terms:'Cần bổ sung căn cứ và lập bản mới trước khi duyệt.'
        };
        gate=node(body,'div');gate.className='rfq-review';
        const ready=canApprove?'Kiểm tra tổng tiền và các điều kiện trước khi duyệt nội bộ.':
          canWin?'Chỉ ghi nhận chốt đơn khi khách đã xác nhận.':
          'Đã duyệt nội bộ. Sales cần kiểm tra lại căn cứ trước khi chốt.';
        const reason=valid?'ready':!allReady?'missing_terms':Object.hasOwn(messages,review?.reason)?review.reason:'unknown';
        gate.dataset.reason=reason;
        node(gate,'strong','Bản '+latest.number+(pin(latest.digest)?' · '+latest.digest.slice(0,12):''));
        node(gate,'p',reason==='ready'?ready:messages[reason]||'Đọc lại bàn giao để kiểm tra quyền và điều kiện.');
        node(gate,'small','Khách cần xác nhận riêng. Duyệt nội bộ không thu tiền.');
        if(status==='approved' && !valid)summary.textContent='Cơ hội và báo giá · Cần kiểm tra lại phê duyệt';
      }
    }
    if(blocked || !['accepted','quoted'].includes(value.state) || ['won','lost'].includes(status))return;
    const info=node(body,'p');info.setAttribute('role','status');
    const generation=epoch, path=root()+'/'+active+'/decisions';
    let locked=false, busy=false;
    function invalidate(){
      if(!gate)return;
      gate.dataset.reason='stale';
      gate.textContent='Bản đang xem cần được kiểm tra lại. Chọn Đọc lại bàn giao.';
      if(status==='approved')summary.textContent='Cơ hội và báo giá · Cần kiểm tra lại phê duyệt';
    }
    card.addEventListener('quote-conflict',invalidate);
    function stop(message,all){
      if(locked)return;
      invalidate();
      locked=all;
      info.textContent=message;
      for(const btn of body.querySelectorAll('button')){
        if(all || !btn.form || ['approve','win'].includes(btn.form.dataset.step))btn.disabled=true;
      }
    }
    card.addEventListener('rfq-stop',()=>stop('Đã dừng xử lý báo giá. Đọc lại bàn giao.',true));
    card.addEventListener('rfq-evidence',e=>e.detail==='stale'?
      stop('Phiếu đã đổi. Đọc lại bàn giao.',true):
      stop('Nguồn không còn hợp lệ. Kiểm tra lại trước khi lập bản mới.',false));

    function action(step,label){
      const form=node(body,'form');form.dataset.step=step;
      let fieldValue,factor,channel,givenAt,evidence,readLines;
      if(step==='draft'){
        if(needsConsent){
          node(form,'strong','Khách đồng ý nhận báo giá');
          channel=field(form,'Kênh xác nhận',null,[['','Chọn kênh'],...Object.entries(channels)]);
          channel.required=true;
          givenAt=field(form,'Thời điểm đồng ý (giờ Việt Nam)','datetime-local');
          givenAt.addEventListener('input',()=>givenAt.setCustomValidity(''));
          evidence=field(form,'Tóm tắt lời khách','text');
          evidence.maxLength=480;evidence.pattern='.*\\S.*';
          node(form,'small','Không ghi thông tin liên hệ. Chỉ áp dụng cho báo giá này.');
        }
        fieldValue=field(form,'Tổng đề xuất (VND)','number');
        fieldValue.required=false;fieldValue.min='1';fieldValue.max='9000000000000';fieldValue.step='1';
        if(!latest?.lines)node(fieldValue.parentElement,'small','Để trống để tính theo nguồn. Bản mới phải được duyệt lại.');
      }else if(step==='win' || step==='lose'){
        fieldValue=field(form,step==='win'?'Lý do chốt đơn':'Lý do mất cơ hội','text');
        fieldValue.maxLength=480;fieldValue.pattern='.*[^ ]+.*';
        node(form,'small','Không nhập thông tin liên hệ.');
        factor=feedbackFactor(form);
      }
      let previous, request;
      submit(form,label,async()=>{
        if(locked || busy || generation!==epoch || card.dataset.quoteBlocked || body.querySelector('[data-reading-items]') ||
            form.querySelector('button[type=submit]').disabled)return;
        const payload={kind:'quotation',step,plan_id:value.plan_id,rfq_id:value.id,expected_revision:value.revision};
        if(channel){
          const time=Date.parse(givenAt.value+'+07:00');
          if(!Number.isFinite(time) || time>Date.now()){
            givenAt.setCustomValidity('Chọn thời điểm khách đã đồng ý.');
            givenAt.reportValidity();return;
          }
          payload.manual_consent={channel:channel.value,given_at:new Date(time).toISOString(),evidence:evidence.value.trim(),version:'v1'};
        }
        if(step==='draft'){
          const lines=readLines();
          if(lines)payload.lines=lines;
          else if(fieldValue.value)payload.amount_vnd=fieldValue.valueAsNumber;
        }
        if(step==='approve' || step==='win')payload.quote_digest=latest.digest;
        if(step==='win' || step==='lose')payload.reason=fieldValue.value.trim();
        if(factor?.value)payload.outcome_factor=factor.value;
        const logical=JSON.stringify(payload);
        if(previous!==logical){
          previous=logical;
          request={...payload,request_id:crypto.randomUUID(),occurred_at:new Date().toISOString()};
        }
        busy=true;info.textContent='Đang ghi…';
        for(const input of body.querySelectorAll('input'))input.readOnly=true;
        for(const select of body.querySelectorAll('select'))select.disabled=true;
        try{
          await post(form,path,request);
          if(generation+1===epoch && document.activeElement===document.body){
            const next=[...cases.querySelectorAll('.rfq-quote')].find(el=>el.dataset.rfq===value.id);
            if(next){next.open=true;next.querySelector('summary').focus();}
          }
        }finally{
          busy=false;
          for(const input of body.querySelectorAll('input'))input.readOnly=false;
          for(const select of body.querySelectorAll('select')){
            select.disabled=locked;
          }
        }
      });
      if(step==='draft'){
        const save=form.querySelector('button[type=submit]');
        readLines=editQuoteLines(form,value,latest,fieldValue,save,info,
          ()=>!locked && !busy && generation===epoch && form.isConnected && !card.dataset.quoteBlocked);
      }
    }
    if(active==='business_owner'){
      if(canApprove)action('approve','Duyệt bản '+latest.number);
      else if(!latest)node(body,'p','Chờ Sales lập báo giá.');
      return;
    }
    if(canWin){
      const print=node(body,'button','In báo giá');print.type='button';print.className='secondary';
      const url=root()+'/sales_recipient/rfqs/'+encodeURIComponent(value.id)+'/quote-sheet?quote_digest='+latest.digest;
      const current=()=>generation===epoch && card.isConnected && box.open && !locked && !card.dataset.quoteBlocked &&
        active==='sales_recipient' && gate.dataset.reason==='ready';
      print.addEventListener('click',async()=>{
        if(busy || !current() || body.querySelector('[data-reading-items]'))return;
        busy=true;print.disabled=true;info.textContent='Đang kiểm tra bản đã duyệt…';
        try{
          const sheet=await api(url);
          if(!current())return;
          if(!printQuotation(sheet,latest,money))stop('Bản in không còn khớp. Đọc lại bàn giao và kiểm tra căn cứ.',false);
        }catch(error){
          if(!current())return;
          if([401,403,404].includes(error.status)){await load();return;}
          if(error.status===409)stop(error.message,false);
          else info.textContent='Chưa thể kiểm tra báo giá. Hãy thử in lại.';
        }finally{
          busy=false;
          if(generation===epoch && !locked && gate.dataset.reason==='ready'){
            print.disabled=false;
            if(info.textContent==='Đang kiểm tra bản đã duyệt…')info.textContent='';
          }
        }
      });
      action('win','Ghi nhận chốt đơn');
    }
    action('draft','Lưu bản báo giá');
    if(!needsConsent)action('lose','Ghi nhận mất cơ hội');
  }

  // Only render server-scoped purposes for this RFQ. Quote consent never implies either one.
  const supportTopics={delivery:'Giao hàng',warranty:'Bảo hành',usage:'Hướng dẫn sử dụng'};
  const complaintGroups={delivery:'Giao hàng',quality:'Chất lượng',billing:'Thanh toán',service:'Dịch vụ'};
  const complaintResults={remedied:'Đã khắc phục',explained:'Đã giải thích',not_upheld:'Không chấp nhận khiếu nại'};
  function supportStep(card,task){
    const steps={
      resolve:'Kiểm tra yêu cầu. Chỉ xác nhận sau khi đã hỗ trợ.',
      monitor:'Theo dõi kết quả hoặc chuyển người hỗ trợ nếu cần.',
      review:'Cần người phụ trách kinh doanh độc lập xem xét khiếu nại.',
      await_review:'Đã chuyển khiếu nại. Chờ người phụ trách kinh doanh xem xét.',
      reassign:'Kiểm tra quyền và giao lại phiếu cho người đang có quyền.',
      done:'Đã xử lý. Không còn việc cần xác nhận.'
    };
    const box=node(card,'section');box.className='support-step';box.dataset.step=task.next_step;
    node(box,'h5',supportTopics[task.topic]+' · '+(task.status==='open'?'Đang mở':'Đã xử lý'));
    if(task.complaint)node(box,'p','Khiếu nại · '+complaintGroups[task.complaint.category]);
    if(active==='business_owner')node(box,'p','Đơn nội bộ · '+task.order_id);
    node(box,'p','Mã phiếu · '+task.ticket_id);
    const opened=task.opened_at?'Mở lúc '+quoteTime(task.opened_at):'Chưa rõ thời điểm mở phiếu';
    const wait=task.status==='open' && task.elapsed_seconds!=null?' · Đã chờ '+waitLabel(task.elapsed_seconds).toLocaleLowerCase('vi'):'';
    node(box,'p',opened+wait);
    node(box,'p',steps[task.next_step]);
  }

  function aftercare(card,{value,aftercare:care},task){
    if(!care)return;
    const service=active==='service_assignee', owner=active==='business_owner';
    const returned=value.state==='rejected' && (owner || active==='marketing_operator');
    const ticket=value.support, order=ticket?.order_id || value.opportunity?.order_id;
    if(!returned && (!order || !(owner || service || active==='sales_recipient')))return;
    if(task)supportStep(card,task);
    const box=node(card,'details');box.className='rfq-aftercare';box.dataset.rfq=value.id;
    const summary=node(box,'summary'), body=node(box,'div');
    const status=(key,label)=>{
      box.dataset.state=key;
      summary.textContent=(returned?'Phản hồi cho Marketing':'Hỗ trợ sau bán')+' · '+label;
    };
    if(returned){
      node(body,'p','Lý do trả lại · '+(care.return_reason || 'Chưa có lý do.'));
      if(!care.nurture_allowed){
        status('blocked','Dừng nuôi dưỡng');
        node(body,'p','Thiếu đồng ý nhận ưu đãi còn hiệu lực. Chỉ dùng phản hồi để cải thiện chiến dịch.');
        return;
      }
      node(body,'p','Đồng ý nhận ưu đãi còn hiệu lực trên phiếu này. Chỉ ghi nhận nội bộ, không gửi tin.');
      if(care.nurture_active){status('active','Đã ghi nhận nuôi dưỡng');return;}
      status('returned','Chờ Marketing tiếp nhận');
      if(active==='marketing_operator')action('nurture','Ghi nhận nuôi dưỡng',()=>({}));
      return;
    }
    node(body,'small','Đơn nội bộ '+order);
    if(!service && Number.isSafeInteger(care.net_vnd)){
      node(body,'strong','Giá trị đơn sau hoàn · '+care.net_vnd.toLocaleString('vi-VN')+' VND');
    }
    if(ticket){
      node(body,'strong',supportTopics[ticket.topic]||'Hỗ trợ theo đơn');
      node(body,'small','Mã phiếu '+ticket.id);
      if(owner)node(body,'small','Người hỗ trợ · '+ticket.assignee_id);
    }
    if(value.state!=='confirmed'){
      status('inactive',value.state==='cancelled'?'Đơn đã hủy':'Chờ xác nhận đơn');
      return;
    }
    if(!care.service_allowed){
      status('blocked','Tạm dừng hỗ trợ');
      node(body,'p','Chưa có đồng ý hỗ trợ sau bán còn hiệu lực trên phiếu này.');
      return;
    }
    node(body,'p','Chỉ hỗ trợ theo đơn. Quyền này không cho phép tiếp thị.');
    if(ticket){
      const issue=task?.complaint;
      if(issue){
        const report=node(body,'section');report.className='rfq-complaint';
        node(report,'h5','Khiếu nại · '+complaintGroups[issue.category]);
        node(report,'small','Mã khiếu nại '+issue.id);
        node(report,'p','Ghi nhận lúc '+quoteTime(issue.reported_at));
        if(issue.outcome){
          node(report,'strong',complaintResults[issue.outcome]);
          node(report,'p','Đã xem xét lúc '+quoteTime(issue.reviewed_at));
        }
        node(report,'small','Ghi nhận nội bộ. Không gửi thông báo, đổi đơn hay hoàn tiền.');
      }
      if(ticket.status==='resolved'){status('resolved',issue?'Đã xem xét khiếu nại':'Đã xử lý');return;}
      if(issue)status('complaint','Khiếu nại chờ xem xét');
      else status('open','Chờ xử lý');
      if(service && ticket.status==='open'){
        if(issue)return;
        const done=node(body,'form');
        action('resolve','Xác nhận đã xử lý',()=>({order_id:order,ticket_id:ticket.id}),done);
        const form=node(body,'form');form.className='rfq-complaint';
        node(form,'h5','Chuyển khiếu nại');
        node(form,'p','Nếu có khiếu nại, hãy chọn nhóm để chuyển người phụ trách xem xét. Phiếu vẫn mở cho đến khi có kết quả.');
        const category=field(form,'Nhóm khiếu nại',null,[['','Chọn nhóm'],...Object.entries(complaintGroups)]);
        category.required=true;
        category.addEventListener('change',()=>{done.querySelector('button').disabled=!!category.value;});
        action('complain','Ghi nhận khiếu nại',()=>({order_id:order,ticket_id:ticket.id,category:category.value}),form);
      }else if(owner && ticket.status==='open'){
        if(care.assignee_active===false){
          status(issue?'complaint':'open','Cần giao lại');
          node(body,'p','Phân công cũ không còn hiệu lực. Nếu đã cấp lại quyền, bạn có thể chọn lại người đó.').className='rfq-stop';
        }
        if(issue && task.next_step==='review'){
          if(care.can_review===true){
            const form=node(body,'form');
            const outcome=field(form,'Kết quả xem xét',null,[['','Chọn kết quả'],...Object.entries(complaintResults)]);
            outcome.required=true;
            node(form,'small','Đối chiếu đúng đơn và mã khiếu nại trước khi đóng phiếu hỗ trợ.');
            action('review','Lưu kết quả và đóng phiếu',()=>({order_id:order,ticket_id:ticket.id,
              complaint_id:issue.id,outcome:outcome.value}),form);
          }else node(body,'p','Cần người phụ trách kinh doanh khác có quyền xem xét khiếu nại.').className='rfq-stop';
        }
        assign(true);
      }
      return;
    }
    if(!owner){status('confirmed','Đơn đã xác nhận');return;}
    status('ready','Giao cho người phụ trách');
    assign(false);

    function assign(transfer){
      // Managers choose among the people who hold the grant. Others choose a colleague, and the server verifies the grant.
      const eligible=serviceOptions?.filter(g=>!transfer || care.assignee_active===false || g.subject!==ticket.assignee_id);
      if(eligible && !eligible.length){
        if(!transfer || care.assignee_active===false)node(body,'p','Cần cấp quyền thực hiện dịch vụ trong chiến dịch trước khi giao.');
        return;
      }
      const options=eligible?[['','Chọn người hỗ trợ'],...eligible.map(g=>[g.subject,campaignPerson(g.member,g.subject,actor)])]:null;
      const group=transfer?node(body,'details'):body;
      if(transfer){
        node(group,'summary','Chuyển người hỗ trợ');
        group.open=care.assignee_active===false;
      }
      const form=node(group,'form');
      const recipient=options?field(form,'Người hỗ trợ',null,options):colleague(form,'Người hỗ trợ');
      recipient.required=true;
      if(transfer){
        action('transfer','Giao lại phiếu',()=>({order_id:order,ticket_id:ticket.id,assignee_id:recipient.value}),form);
      }else{
        const topic=field(form,'Nội dung cần hỗ trợ',null,[['','Chọn nội dung'],...Object.entries(supportTopics)]);
        topic.required=true;
        action('open','Giao phiếu hỗ trợ',()=>({order_id:order,assignee_id:recipient.value,topic:topic.value}),form);
      }
    }

    function action(step,label,fields,form=node(body,'form')){
      const generation=epoch, role=active, path=root()+'/'+role+'/decisions';
      const message=node(body,'p');message.setAttribute('role','status');
      let previous, request;
      submit(form,label,async()=>{
        const button=form.querySelector('button');
        if(generation!==epoch || button.disabled)return;
        const args=fields(), logical=JSON.stringify(args);
        if(previous!==logical){
          previous=logical;
          request={kind:'aftercare',step,request_id:crypto.randomUUID(),occurred_at:new Date().toISOString(),
            plan_id:value.plan_id,rfq_id:value.id,expected_revision:value.revision,...args};
        }
        // Review and transfer share a revision. Keep the competing action idle until the readback.
        const enabled=body.querySelectorAll('input:enabled,select:enabled,button:enabled');
        for(const el of enabled)el.disabled=true;
        const pending='Đang ghi nhận…';
        message.textContent=pending;
        let conflict=false;
        try{
          await api(path,'POST',request);
        }catch(e){
          if(generation!==epoch)return;
          // A stale revision or withdrawn permission must remove any stale case from view.
          if(![401,403,404,409].includes(e.status)){
            for(const el of enabled)el.disabled=false;
            message.textContent=e.status?e.message:'Chưa rõ kết quả. Thử lại với cùng nội dung để kiểm tra.';
            return;
          }
          conflict=true;
        }
        if(generation!==epoch)return;
        await load();
        if(generation+1!==epoch || active!==role)return;
        const next=[...cases.querySelectorAll('.rfq-aftercare')].find(el=>el.dataset.rfq===value.id);
        if(conflict)notice.textContent='Hồ sơ hoặc quyền đã thay đổi. Kiểm tra lại trước khi tiếp tục. '+notice.textContent;
        if(next){
          next.open=true;
          if(document.activeElement===document.body)next.querySelector('summary').focus();
        }
      });
    }
  }

  // The server selects the next step and clock for the active role. Rendering never issues a decision.
  const stages={
    lead:'Lead · Cần bổ sung thông tin',
    mql:'MQL · Đủ điều kiện bàn giao cho Sales',
    sql:'SQL · Sales đã xác nhận tiếp nhận',
    review:'Cần đối chiếu lại bằng chứng'
  };
  const criteria={
    needs_details:'Chưa đủ căn cứ để bàn giao.',
    ready_to_assign:'Đã đủ thông tin, còn chờ phân công.',
    awaiting_sales:'Đã phân công, còn chờ Sales tiếp nhận.',
    reassign:'Cần phân công lại trước khi Sales tiếp nhận.',
    accepted_by_sales:'Người được phân công đã tiếp nhận và ghi lý do.',
    verify_details:'Cần đối chiếu thông tin yêu cầu trước khi tiếp tục.',
    verify_acceptance:'Cần đối chiếu lại việc Sales tiếp nhận trước khi tiếp tục.'
  };

  function qualification(guide,value){
    // A missing or contradictory snapshot must not become a positive qualification in the browser.
    const q=guide?.qualification;
    if(!q || !Array.isArray(guide.missing))return null;
    const state=value.state;
    if(q.stage==='review'){
      return q.reason==='verify_details' || (q.reason==='verify_acceptance' && ['accepted','quoted'].includes(state))?q:null;
    }
    if(!Array.isArray(value.missing) || guide.missing.length!==value.missing.length ||
       guide.missing.some((name,index)=>name!==value.missing[index]))return null;
    if(['lead','mql'].includes(q.stage) && value.sales_accepted!==false)return null;
    if(q.stage==='lead'){
      return q.reason==='needs_details' && ['received','consulting'].includes(state) && guide.missing.length?q:null;
    }
    if(guide.missing.length)return null;
    if(q.stage==='mql'){
      if(['qualified','awaiting_assignment'].includes(state))return q.reason==='ready_to_assign'?q:null;
      if(state==='assigned' && guide.next_step==='respond' && value.assignee_id && guide.assignee_id===value.assignee_id)
        return q.reason==='awaiting_sales'?q:null;
      if(state==='assigned' && guide.next_step==='reassign')return q.reason==='reassign'?q:null;
    }
    return q.stage==='sql' && q.reason==='accepted_by_sales' && ['accepted','quoted'].includes(state) &&
      value.sales_accepted===true && value.assignee_id && guide.assignee_id===value.assignee_id &&
      guide.next_step!=='check_access'?q:null;
  }

  function coordinate(card,entry,assessment){
    const sales=active==='sales_recipient';
    const action={
      refer:'Chuyển Sales tư vấn để bổ sung thông tin.',
      complete_details:sales?'Xác minh nhu cầu và ghi nhận thông tin còn thiếu.':'Theo dõi Sales bổ sung thông tin.',
      assign:sales?'Chờ điều phối viên phân công người tiếp nhận.':'Chọn người nhận và cân nhắc đặt hạn phản hồi.',
      reassign:'Kiểm tra quyền và chuyển cho người nhận hợp lệ.',
      respond:sales?'Tiếp nhận hoặc từ chối, ghi rõ lý do.':'Theo dõi phản hồi của người nhận.',
      check_access:'Kiểm tra lại quyền xử lý của người phụ trách. Cần cấp quyền Sales cho người đã nhận phiếu.',
      draft_quote:sales?'Kiểm tra nguồn giá và tồn kho trước khi lập bản nháp.':'Chờ Sales lập bản nháp báo giá.',
      review_quote:sales?'Kiểm tra điều kiện và theo dõi duyệt bản nháp.':'Đối chiếu giá, tồn kho và điều kiện trước khi duyệt.',
      verify_outcome:sales?'Xác minh kết quả và ghi lý do thắng hoặc mất cơ hội.':'Theo dõi kết quả sau báo giá.',
      follow_up:sales?'Kiểm tra tiến độ và cập nhật kết quả xử lý.':'Theo dõi tiến độ và phản hồi của Sales.'
    };
    const missing={quantity:'số lượng',location:'địa điểm',required_date:'ngày cần',
      commercial_moq:'số lượng đặt tối thiểu',permission_to_respond:'quyền phản hồi'};
    const box=node(card,'section');box.className='rfq-coordination';
    box.dataset.step=entry.next_step;box.dataset.deadline=entry.deadline;
    const next=!assessment?'Đọc lại bàn giao để kiểm tra điều kiện.':
      assessment.stage==='review' && entry.next_step!=='check_access'?criteria[assessment.reason]:action[entry.next_step]||'Đọc lại bàn giao.';
    node(box,'h5','Bước tiếp theo · '+next);
    if(assessment){
      const status=node(box,'div');status.className='rfq-qualification';
      status.dataset.stage=assessment.stage;status.dataset.reason=assessment.reason;
      node(status,'strong',stages[assessment.stage]);
      if(assessment.stage!=='review' || entry.next_step==='check_access')node(status,'p',criteria[assessment.reason]);
    }
    const person=!entry.assignee_id?'Chưa phân công':entry.assignee_id===actor?'Bạn':amcStaff.name(entry.assignee_id);
    node(box,'p','Phụ trách · '+person);
    if(Array.isArray(entry.missing) && entry.missing.length){
      node(box,'p','Cần bổ sung hoặc xác minh · '+entry.missing.map(k=>missing[k]||'thông tin yêu cầu').join(', ')).className='rfq-gap';
    }
    if(entry.deadline!=='not_applicable'){
      const status={overdue:'Quá hạn',upcoming:'Trong hạn',unset:'Chưa đặt hạn',invalid:'Hạn không hợp lệ'};
      const when=entry.response_due_at?' · '+localTime(entry.response_due_at):'';
      node(box,'p','Hạn phản hồi Sales · '+(status[entry.deadline]||'Chưa rõ')+when).className='rfq-due';
    }
  }
  /* A request by telephone, message or at the counter. It is saved with what the customer said, and waits for the coordinator. */
  function newRequest(receipt) {
    const box=node(controls,'details');
    node(box,'summary','Ghi phiếu mới');
    const body=node(box,'div');
    box.id='rfq-new';
    const said=node(controls,'p',receipt);said.id='rfq-new-notice';said.setAttribute('role','status');
    const generation=epoch, path=root()+'/'+active;
    let asked=false;
    box.addEventListener('toggle',async()=>{
      if(!box.open || asked)return;
      asked=true;body.replaceChildren();
      const wait=node(body,'p','Đang mở phiếu…');
      try{
        const found=await api(path+'/rfq-intake');
        if(generation!==epoch)return;
        wait.remove();
        if(found.open)draw(found);
        else {asked=false;node(body,'p',found.message).className='empty';}
      }catch(error){
        if(generation!==epoch)return;
        asked=false;
        if([401,403,404].includes(error.status)){await load();return;}
        wait.textContent='Chưa mở được phiếu. Đóng lại rồi mở lần nữa.';
      }
    });
    function draw({plan,places}){
      const form=node(body,'form'), goods=node(form,'strong');
      const channel=field(form,'Khách liên hệ qua',null,['unknown','phone','zalo','showroom','website','other'].map(key=>[key,reached[key]]));
      const place=field(form,'Gặp khách ở đâu',null,[['','Chưa rõ nơi']]);
      const at=field(form,'Lúc khách liên hệ (giờ Việt Nam)','datetime-local');
      at.defaultValue=new Date(Date.now()+7*3600000).toISOString().slice(0,16);
      at.addEventListener('input',()=>at.setCustomValidity(''));
      const quantity=field(form,'Số lượng','number');quantity.required=false;
      // What the plan decides. It is drawn again when the plan changes, and what was typed stays.
      function fit(found){
        ({plan,places}=found);
        const unit=sold[plan.unit]||plan.unit;
        goods.textContent='Mặt hàng · '+plan.product;
        quantity.closest('label').firstChild.textContent='Số lượng ('+unit+')';
        quantity.min=quantity.step=['m²','tonne','kg'].includes(plan.unit)?'0.001':'1';
        const chosen=place.value;
        place.replaceChildren(...[['','Chưa rõ nơi'],...places.map(p=>[p.id,p.code+' · '+p.name])].map(([id,name])=>new Option(name,id)));
        place.value=places.some(p=>p.id===chosen)?chosen:'';
        return plan.product+', tính theo '+unit+(place.value===chosen?'':'. Nơi gặp khách đã chọn không còn dùng, hãy chọn lại');
      }
      fit({plan,places});
      const day=field(form,'Ngày cần','date');day.required=false;
      const answer=field(form,'Khách có đồng ý nhận báo giá không',null,[['','Chọn câu trả lời'],['yes','Có'],['no','Không, hoặc chưa hỏi']]);
      answer.required=true;
      const more=node(form,'div');
      let by, words, location;
      const through=()=>({phone:'phone',zalo:'message',showroom:'showroom'})[channel.value]||'';
      answer.addEventListener('change',()=>{
        more.replaceChildren();by=words=location=null;
        if(answer.value==='no')node(more,'small','Phiếu chỉ để đếm. Khách chưa đồng ý nên không ghi nơi nhận và chưa ai được gửi báo giá.');
        if(answer.value!=='yes')return;
        by=field(more,'Khách đồng ý qua',null,[['','Chọn cách khách trả lời'],['phone','Điện thoại'],['message','Tin nhắn'],['showroom','Cửa hàng']]);
        by.required=true;by.value=through();
        by.addEventListener('change',()=>{by.dataset.chosen='1';});
        words=field(more,'Khách nói gì','text');words.maxLength=200;words.pattern='.*\\S.*';
        location=field(more,'Nơi nhận hàng hoặc làm dịch vụ','text');
        location.required=false;location.maxLength=200;
      });
      // The answer follows the way the customer got in touch until somebody says otherwise.
      channel.addEventListener('change',()=>{if(by && !by.dataset.chosen)by.value=through();});
      node(form,'small','Chưa biết thì để trống, bổ sung sau. Không ghi tên, số điện thoại hay email của khách ở đây. Liên hệ của khách nằm ở «Khách gửi biểu mẫu».');
      const state=node(form,'p');state.id='rfq-form-notice';state.setAttribute('role','status');
      let busy=false, previous='', request;
      submit(form,'Lưu phiếu',async()=>{
        if(busy || generation!==epoch)return;
        const time=Date.parse(at.value+'+07:00');
        if(!Number.isFinite(time) || time>Date.now()){
          at.setCustomValidity('Chọn lúc khách đã liên hệ, không chọn giờ sắp tới.');
          at.reportValidity();return;
        }
        const moment=new Date(time).toISOString();
        const payload={kind:'rfq',plan_id:plan.id,occurred_at:moment,channel:channel.value,
          ...(place.value?{place_id:place.value}:{}),...(quantity.value?{quantity:quantity.value}:{}),
          ...(location?.value.trim()?{location:location.value.trim()}:{}),...(day.value?{required_date:day.value}:{}),
          ...(by?{manual_consent:{channel:by.value,given_at:moment,evidence:words.value.trim(),version:'v1'}}:{})};
        const logical=JSON.stringify(payload);
        // The same words sent again, after a lost answer or a second click, are the same request.
        if(logical!==previous){previous=logical;request={...payload,request_id:crypto.randomUUID()};}
        const save=form.querySelector('button[type=submit]');
        busy=save.disabled=true;state.textContent='Đang lưu…';
        try{
          const {value}=await api(path+'/decisions','POST',request);
          if(generation!==epoch)return;
          const names={quantity:'số lượng',location:'nơi nhận',required_date:'ngày cần',commercial_moq:'số lượng theo mức đặt tối thiểu'};
          const agreed=value.contact_purpose==='quote_request';
          const lacks=value.missing.filter(key=>agreed || key!=='location').map(key=>names[key]).filter(Boolean);
          const note='Đã lưu phiếu '+value.id+'. '+(lacks.length?'Còn thiếu '+lacks.join(', ')+'. ':'')+
            (agreed?'Phiếu đang chờ điều phối giao người phụ trách.':'Khách chưa đồng ý nhận báo giá nên phiếu chỉ để đếm.');
          await load(note);
          if(generation+1===epoch && document.activeElement===document.body)controls.querySelector('#rfq-new > summary')?.focus();
        }catch(error){
          if(generation!==epoch)return;
          if([401,403,404].includes(error.status)){await load();return;}
          if(error.status===409 && error.message.startsWith('Kế hoạch vừa đổi')){
            let told='Kế hoạch vừa đổi. Bấm Lưu phiếu lần nữa.';
            try{
              const found=await api(path+'/rfq-intake');
              if(generation!==epoch)return;
              told=found.open?'Kế hoạch vừa đổi. Phiếu này nay ghi cho '+fit(found)+'. Xem lại rồi bấm Lưu phiếu.':found.message;
            }catch(failure){
              if(generation!==epoch)return;
              if([401,403,404].includes(failure.status)){await load();return;}
            }
            state.textContent=told;return;
          }
          state.textContent=error.status===422?'Xem lại các ô vừa ghi. Nơi nhận và lời khách không được có số điện thoại, email hay đường dẫn.':
            error.message.startsWith('This place')?'Nơi gặp khách không mở vào lúc đó. Chọn nơi khác hoặc «Chưa rõ nơi».':
            error.message.startsWith('A received event')?'Giờ khách liên hệ muộn hơn giờ của hệ thống. Có thể đồng hồ máy này chạy nhanh. Chọn giờ sớm hơn vài phút.':
            error.status===409?error.message:'Chưa lưu được phiếu. Bấm Lưu phiếu lần nữa, máy không tạo phiếu thứ hai.';
        }finally{
          busy=save.disabled=false;
        }
      });
      channel.focus();
    }
  }
  function renderCase(x,wait,guide,task,assessment) {
    const value=x.value, card=node(cases,'article');card.className='panel';
    if(x.entity==='leads' && active==='service_assignee'){
      node(card,'h4','Đơn nội bộ · '+value.support.order_id);
      aftercare(card,x,task);
      return card;
    }
    node(card,'h4',(x.entity==='leads'?'Yêu cầu báo giá':'Lịch dịch vụ')+' · '+value.id);
    const legacy=x.entity==='leads' && Boolean(value.legacy_label);
    if(legacy){
      const label=node(card,'span','Ghi theo lối cũ, không có văn bản báo giá.');
      label.className='state-chip';label.dataset.tone='attention';
      if(value.state==='ordered')node(card,'p','Quản trị viên xác nhận hoặc hủy đơn tại Tiếp nhận và bàn giao Sales, kèm lý do.');
    }
    if(x.entity==='leads' && value.channel){
      const day=value.required_date?.split('-').reverse().join('/');
      node(card,'p','Khách liên hệ qua · '+(reached[value.channel]||reached.unknown));
      node(card,'p','Khách cần · '+(value.quantity?value.quantity+' '+(sold[value.unit]||value.unit):'chưa rõ số lượng')+' · '+(day?'ngày '+day:'chưa rõ ngày'));
    }
    if(value.intake){
      node(card,'strong','Phiếu khách đã gửi');
      for(const f of value.intake.fields){
        const answer=value.intake.answers[f.id];
        if(answer!==undefined)node(card,'p',f.label+' · '+(f.options?.find(o=>o.value===answer)?.label||answer)+(f.unit?' '+(f.unit_label||f.unit):''));
      }
      if(x.entity==='leads'){
        if(value.required_date){
          const [year,month,day]=value.required_date.split('-');
          node(card,'p','Ngày cần · '+[day,month,year].join('/'));
        }
        const consent=value.intake.consent;
        const purpose=consent?.purpose==='quote_request'?'Yêu cầu báo giá':consent?.purpose;
        const status=consent?.granted===true?'Đã đồng ý':consent?.granted===false?'Không đồng ý':'Chưa ghi nhận';
        node(card,'p','Đồng ý khi gửi phiếu · '+(purpose||'Chưa ghi mục đích')+' · '+status);
      }
      if(!guide && value.missing?.includes('commercial_moq'))node(card,'p','Cần đối chiếu số lượng đặt tối thiểu trước khi báo giá.');
    }
    if(value.feedback?.length)for(const entry of value.feedback.filter(x=>x.step==='consultation')){
      node(card,'p','Tư vấn · '+entry.text);
    }
    if(value.state==='cancelled')for(const entry of (value.feedback||[]).filter(x=>x.step==='cancel'))node(card,'p',labels.cancel+' · '+entry.text);
    if(value.feedback?.some(x=>x.step==='consultation')){
      node(card,'p','Hồ sơ hiện tại · '+[value.quantity,value.location,value.required_date].filter(Boolean).join(' · '));
    }
    const commercial=!legacy && value.opportunity &&
      ({quoted:'Báo giá nội bộ',ordered:'Đã chốt nội bộ',rejected:value.opportunity.status==='lost'?'Đã mất cơ hội':null})[value.state];
    node(card,'p',(commercial || labels[value.state]||value.state)+' · Lần cập nhật '+value.revision);
    if(x.entity==='leads' && active!=='reviewer'){
      if(wait){
        const info=node(card,'div');info.className='desk-wait';
        node(info,'strong','Chờ Sales nhận · '+waitLabel(wait.elapsed_seconds));
        if(wait.assigned_at)node(info,'span','Giao gần nhất lúc '+localTime(wait.assigned_at));
        if(!wait.recipient_has_access){
          node(info,'p','Người nhận chưa có quyền trên bàn giao. Kiểm tra quyền hoặc chuyển người phụ trách.');
        }
      }
      if(guide){
        coordinate(card,guide,assessment);
        if(value.response_due_at && ['accepted','quoted'].includes(value.state)){
          node(card.querySelector('.rfq-coordination'),'small','Đã phản hồi. Hạn phản hồi Sales khi giao · '+localTime(value.response_due_at));
        }
      }
      if(x.quote_blocked){
        card.dataset.quoteBlocked='true';
        const pause=node(card,'p','Đã dừng xử lý báo giá. Quyền tiếp thị và hỗ trợ được kiểm tra riêng.');
        pause.className='rfq-stop';
      }
      if(value.landing_source && ['owner','admin'].includes(membership) && ['marketing_operator','business_owner'].includes(active)){
        contactReview(card,value);
      }else if(x.identity_review?.decision==='keep_separate'){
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
    if(x.entity==='leads' && (value.landing_source || manualQuote(value)) && ['sales_recipient','business_owner'].includes(active) &&
       (value.opportunity || ['accepted','quoted'].includes(value.state)))quotation(card,value,x.quote_blocked,x.quote_review);
    if(x.entity==='leads')aftercare(card,x,task);
    const options=actions(x.entity,value).filter(step=>
      !(legacy && value.state==='ordered' && step==='cancel') &&
      (!x.quote_blocked || ['review_feedback','reject','cancel'].includes(step)));
    if(!options.length)return card;
    // A service transfer and an order cancellation can share one card. Never preselect cancellation.
    const order=x.entity==='leads' && value.state==='confirmed' && value.opportunity?.order_id && options.includes('cancel');
    const choices=options.map(s=>[s,order && s==='cancel'?'Hủy đơn hàng':labels[s]]);
    if(order)choices.unshift(['','Chọn thao tác với đơn hàng']);
    const form=node(card,'form'),step=field(form,'Thao tác',null,choices),fields=node(form,'div');
    if(order)step.required=true;
    const advice=active==='sales_recipient' && x.entity==='leads' && value.landing_source && !x.quote_blocked &&
      ['consulting','assigned','accepted','quoted'].includes(value.state)?salesAdvice(card,value,step):null;
    let extra,reason,changes,due,factor;
    function update() {
      fields.replaceChildren();extra=null;reason=null;changes={};due=null;factor=null;
      const given=x.entity==='leads' && value.state!=='consulting' && ['assign','reassign'].includes(step.value);
      if(['refer','assign','reassign'].includes(step.value)){
        // The people who hold the sales grant when this person may read the grants; otherwise a colleague, checked by the server.
        // The adviser of a request may also be the person who sells it; only a transfer needs somebody else.
        const former=step.value==='reassign'?value.assignee_id:'';
        const available=given?salesOptions.filter(g=>g.subject!==former):[];
        extra=available.length?field(fields,'Người nhận',null,[['','Chọn người nhận'],...available.map(g=>[g.subject,campaignPerson(g.member,g.subject,actor)])]):
          colleague(fields,'Người nhận',former);
        extra.required=true;
      }
      if(given){
        due=field(fields,'Hạn phản hồi Sales theo giờ máy (tùy chọn)','datetime-local');due.required=false;
        if(value.response_due_at)node(fields,'small','Để trống để giữ hạn đã giao.');
      }
      if(step.value==='consultation'){
        reason=field(fields,'Nội dung tư vấn','text');
        node(fields,'small','Chỉ ghi nhu cầu đã xác minh. Không nhập thông tin liên hệ, ngân sách hay tên người quyết định.');
        changes.quantity=field(fields,'Số lượng khách bổ sung','number');
        changes.quantity.step='any';
        changes.location=field(fields,'Địa điểm khách bổ sung','text');
        changes.required_date=field(fields,'Ngày cần khách bổ sung','date');
        for(const input of Object.values(changes))input.required=false;
      }
      if(['confirm','reschedule'].includes(step.value))extra=field(fields,'Thời gian hẹn','datetime-local');
      if(['review_feedback','cancel','complete','no_show','reassign','reschedule','accept','reject'].includes(step.value))reason=field(fields,'Nhận xét và lý do','text');
      if(active==='sales_recipient' && x.entity==='leads' && step.value==='reject' && value.opportunity){
        factor=feedbackFactor(fields);
      }
    }
    step.addEventListener('change',update);update();
    let previous='',key='';
    submit(form,'Ghi nhận',async()=>{
      const kind=['review_feedback','consultation'].includes(step.value)?step.value:x.entity==='leads'?'sales':'appointment_decision';
      const payload={kind,plan_id:value.plan_id,expected_revision:value.revision};
      if(kind==='review_feedback')Object.assign(payload,{entity:x.entity,entity_id:value.id,note:reason.value});
      else if(kind==='consultation'){
        Object.assign(payload,{rfq_id:value.id,note:reason.value});
        for(const [name,input] of Object.entries(changes))if(input.value)payload[name]=input.value;
      } else {
        payload[kind==='sales'?'rfq_id':'appointment_id']=value.id;payload.step=step.value;
        if(extra) {if(extra.type==='datetime-local')payload.confirmed_for=new Date(extra.value).toISOString();else payload.assignee_id=extra.value;}
        if(reason)payload[kind==='sales'?'reason':'feedback']=reason.value;
        if(due?.value)payload.response_due_at=new Date(due.value).toISOString();
        if(factor?.value)payload.outcome_factor=factor.value;
      }
      if(advice && !advice.prepare(payload))return;
      const logical=JSON.stringify(payload);
      if(logical!==previous){key=crypto.randomUUID();previous=logical;form.dataset.at=new Date().toISOString();}
      if(kind!=='review_feedback')payload.occurred_at=form.dataset.at;
      // Keep the selected factor and its reason together until the server settles this attempt.
      if(factor)form.inert=true;
      try{
        await post(form,root()+'/'+active+'/decisions',{...payload,request_id:key},advice);
      }finally{
        form.inert=false;
      }
    });
    return card;
  }
  function supportIndex(state,service){
    // Match the whole snapshot before showing totals or allowing a ticket decision.
    const queue=state.support_queue, jobs=new Map();
    if(!service && active!=='business_owner')return jobs;
    const rows=state.items.filter(i=>i.entity==='leads' && i.value.support && i.value.state==='confirmed' &&
      i.aftercare?.service_allowed===true);
    if(!queue && !rows.length)return jobs;
    if(!Array.isArray(queue?.entries) || queue.entries.length!==rows.length ||
       (state.sales_queue && queue.observed_at!==state.sales_queue.observed_at))return null;
    const byId=new Map(rows.map(i=>[i.value.id,i]));
    let open=0, reassign=0;
    for(const job of queue.entries){
      const item=byId.get(job?.rfq_id);
      if(!item || jobs.has(job.rfq_id))return null;
      const v=item.value, ticket=v.support;
      const issue=ticket.complaint, resolved=ticket.status==='resolved';
      if(Object.hasOwn(ticket,'complaint')){
        const instant=t=>typeof t==='string' && /T.*(?:Z|[+-]\d\d:\d\d)$/.test(t) && Number.isFinite(Date.parse(t));
        if(!issue || Object.keys(issue).length!==5 || !instant(issue.reported_at) ||
           (ticket.opened_at!=null && (!instant(ticket.opened_at) || Date.parse(ticket.opened_at)>Date.parse(issue.reported_at))))return null;
        if(typeof issue.id!=='string' || !issue.id.trim() || typeof issue.category!=='string' || !Object.hasOwn(complaintGroups,issue.category) ||
           !/^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$/.test(issue.id))return null;
        if(resolved){
          if(typeof issue.outcome!=='string' || !Object.hasOwn(complaintResults,issue.outcome) ||
             !instant(issue.reviewed_at) || Date.parse(issue.reviewed_at)<Date.parse(issue.reported_at))return null;
        }else if(issue.outcome!==null || issue.reviewed_at!==null)return null;
      }
      const step=resolved?'done':service?(issue?'await_review':'resolve'):
        !item.aftercare.assignee_active?'reassign':issue?'review':'monitor';
      if(job.plan_id!==v.plan_id || job.revision!==v.revision || job.ticket_id!==ticket.id ||
         job.order_id!==ticket.order_id || job.topic!==ticket.topic || job.status!==ticket.status ||
         job.next_step!==step || (!service && ticket.order_id!==v.opportunity?.order_id))return null;
      jobs.set(job.rfq_id,{...job,complaint:issue,rank:jobs.size});
      if(ticket.status==='open')open++;
      if(step==='reassign')reassign++;
    }
    return queue.open_count===open && queue.reassign_count===reassign &&
      queue.resolved_count===jobs.size-open?jobs:null;
  }
  function showInbox(state) {
    const queue=state.sales_queue, pending=new Map();
    const service=active==='service_assignee';
    const support=service || active==='business_owner'?state.support_queue:null;
    const tickets=supportIndex(state,service);
    if(queue || active==='service_assignee'){
      const summary=node(controls,'div');summary.className='desk-queue';
      if(queue){
        const blocked=queue.entries.filter(entry=>!entry.recipient_has_access).length;
        queue.entries.forEach((entry,rank)=>pending.set(entry.rfq_id,{...entry,rank}));
        node(summary,'strong',pending.size+' phiếu chờ Sales nhận'+(blocked?' · '+blocked+' cần kiểm tra quyền':''));
        node(summary,'span','Tính đến '+localTime(queue.observed_at));
      }else{
        node(summary,'strong','Hỗ trợ theo đơn');
        if(support)node(summary,'span','Tính đến '+quoteTime(support.observed_at));
      }
      if(support && tickets && (service || tickets.size)){
        const again=support.reassign_count?' ('+support.reassign_count+' cần giao lại)':'';
        const totals=support.open_count+' đang mở'+again+' · '+support.resolved_count+' đã xử lý';
        const complaints=[...tickets.values()].filter(t=>t.complaint && t.status==='open').length;
        const pendingIssues=complaints?' · '+complaints+' khiếu nại chờ xem xét':'';
        node(summary,'span',(service?'':'Hỗ trợ theo đơn · ')+totals+pendingIssues).className='desk-support';
      }
      const refresh=node(summary,'button','Đọc lại bàn giao');refresh.type='button';refresh.className='secondary';
      refresh.addEventListener('click',async ()=>{
        if(!await allowRedraw())return;
        const next=epoch+1;
        await load();
        if(epoch===next && document.activeElement===document.body){
          (controls.querySelector('.desk-queue button')||campaign).focus();
        }
      });
    }
    if(!tickets){
      notice.textContent='Danh sách hỗ trợ chưa khớp với phiếu. Chọn Đọc lại bàn giao để kiểm tra.';
      return;
    }
    const routing=['marketing_operator','business_owner'].includes(active);
    const snapshot=state.coordination;
    const scoped=queue && (routing || active==='sales_recipient') && snapshot?.observed_at===queue.observed_at;
    const entries=scoped && Array.isArray(snapshot?.entries)?snapshot.entries:[];
    const guides=new Map(entries.map(item=>[item.rfq_id,item]));
    // Never present a partial total from mixed revisions, even during a client/server upgrade.
    const candidates=queue?state.items.filter(({entity,value:v,quote_blocked})=>
      entity==='leads' && !quote_blocked && v.contact_purpose==='quote_request' &&
      ['received','consulting','qualified','awaiting_assignment','assigned','accepted','quoted'].includes(v.state) &&
      (!('intake' in v || 'landing_source' in v) ||
        (v.intake?.consent?.purpose==='quote_request' && v.intake.consent.granted===true))):[];
    const coherent=guides.size===entries.length && entries.length===candidates.length &&
      candidates.every(({value:v})=>{
        const step=guides.get(v.id);
        return step && step.revision===v.revision && step.plan_id===v.plan_id;
      });
    if(!coherent){
      notice.textContent='Phân loại chưa khớp với phiếu. Chọn Đọc lại bàn giao để kiểm tra.';
      return;
    }
    const rows=state.items.map(item=>{
      const v=item.value, entry=pending.get(v.id);
      const wait=item.entity==='leads' && v.state==='assigned' && entry?.revision===v.revision && entry?.plan_id===v.plan_id
        ?entry:null;
      const step=guides.get(v.id);
      const guide=item.entity==='leads' && !item.quote_blocked && step?.revision===v.revision && step?.plan_id===v.plan_id
        ?step:null;
      // Ticket authority is separate from quote consent. Never apply an action to another order or revision.
      const task=item.entity==='leads'?tickets.get(v.id):null;
      return {item,wait,guide,task,assessment:qualification(guide,v)};
    });
    const rank=row=>row.wait?.rank??pending.size+(row.task?.rank??tickets.size);
    rows.sort((a,b)=>rank(a)-rank(b));
    const matches={
      lead:row=>row.assessment?.stage==='lead',
      mql:row=>row.assessment?.stage==='mql',
      sql:row=>row.assessment?.stage==='sql',
      review:row=>row.assessment?.stage==='review',
      overdue:row=>row.guide?.deadline==='overdue',
      unset:row=>row.guide?.deadline==='unset',
      missing:row=>!!row.guide?.missing?.length,
      routing:row=>['refer','assign','reassign','check_access'].includes(row.guide?.next_step)
    };
    const hasSteps=rows.some(row=>row.guide);
    const counts=hasSteps?node(controls.querySelector('.desk-queue'),'span'):null;
    const summary=hasSteps?node(controls.querySelector('.desk-queue'),'div'):null;
    if(summary)summary.className='desk-qualification';
    function updateCounts(){
      if(!counts)return;
      const open=rows.filter(row=>row.guide);
      summary.replaceChildren();summary.hidden=!open.length;
      if(open.length){
        if(open.every(row=>row.assessment)){
          const count=key=>open.filter(matches[key]).length;
          node(summary,'span','Phiếu đang mở · '+count('lead')+' Lead · '+count('mql')+' MQL · '+count('sql')+' SQL · '+count('review')+' cần đối chiếu');
        }else node(summary,'span','Chưa đủ căn cứ để tổng hợp. Chọn Đọc lại bàn giao để kiểm tra.');
        node(summary,'small','MQL cần quyền phản hồi báo giá, số lượng, nơi và ngày cần, cùng mức đặt tối thiểu nếu có. SQL cần thêm xác nhận tiếp nhận kèm lý do từ người được giao.');
        node(summary,'small','Phân loại không xác minh danh tính, cấp quyền liên hệ hay dự báo doanh thu.');
      }
      counts.className='desk-coordination';
      const labels={overdue:'quá hạn',missing:'cần bổ sung',unset:'chưa đặt hạn',routing:'cần điều phối'};
      const alerts=[];
      for(const [key,label] of Object.entries(labels)){
        if(key==='routing' && !routing)continue;
        const count=rows.filter(matches[key]).length;
        if(count)alerts.push(count+' '+label);
      }
      counts.textContent=alerts.join(' · ');
      counts.hidden=!alerts.length;
    }
    updateCounts();
    for(const row of rows){
      row.card=renderCase(row.item,row.wait,row.guide,row.task,row.assessment);
      function stop(){
        row.guide=null;row.assessment=null;
        row.card.querySelector('.rfq-coordination')?.remove();
        row.card.querySelector('.desk-wait')?.remove();
        updateCounts();
        pending.delete(row.item.value.id);row.wait=null;
        const label=controls.querySelector('.desk-queue strong');
        const blocked=[...pending.values()].filter(x=>!x.recipient_has_access).length;
        if(label)label.textContent=pending.size+' phiếu chờ Sales nhận'+(blocked?' · '+blocked+' cần kiểm tra quyền':'');
        const filter=controls.querySelector('[data-desk-filter]');
        if(filter && (matches[filter.value] || ['assigned','access'].includes(filter.value))){
          filter.value='all';filter.dispatchEvent(new Event('change'));
        }
        if(filter && !rows.some(r=>r.assessment)){
          for(const option of [...filter.options])if(Object.hasOwn(stages,option.value))option.remove();
        }
      }
      row.card.addEventListener('rfq-stop',stop);
      row.card.addEventListener('rfq-lost',()=>{
        // A previous assignee must not retain this card in counters, filter results or detached feedback.
        rows.splice(rows.indexOf(row),1);
        for(let i=notes.length-1;i>=0;i--){
          const {entry,line}=notes[i];
          if(entry.entity==='leads' && entry.entity_id===row.item.value.id){line.remove();notes.splice(i,1);}
        }
        stop();
      },{once:true});
      row.card.addEventListener('rfq-evidence',e=>{if(e.detail==='stale')stop();});
    }
    const notes=state.feedback.map(f=>({entry:f,line:node(cases,'p',f.entity_id+' · Nhận xét lần '+f.reviewed_revision+' · '+f.note)}));
    const overview=()=>rows.length?rows.length+' hồ sơ trong phạm vi phụ trách.':'Chưa có hồ sơ được giao.';
    notice.textContent=overview();
    const hasTickets=rows.some(row=>row.task);
    if(!routing && !(active==='sales_recipient' && hasSteps) && !(service && hasTickets))return;
    if(!rows.some(r=>r.item.entity==='leads'))return;
    const options=[['all','Tất cả hồ sơ']];
    if(!service)options.push(['assigned','Chờ Sales tiếp nhận']);
    if(routing)options.push(['access','Cần kiểm tra quyền nhận']);
    if(hasSteps){
      options.push(['overdue','Quá hạn phản hồi'],['missing','Cần bổ sung hoặc xác minh'],['unset','Chưa đặt hạn phản hồi']);
      if(routing)options.push(['routing','Cần điều phối hoặc kiểm tra quyền']);
      if(rows.some(row=>row.assessment)){
        options.push(['lead','Lead · Cần bổ sung'],['mql','MQL · Chờ Sales nhận'],['sql','SQL · Đã tiếp nhận'],['review','Cần đối chiếu bằng chứng']);
      }
    }
    const ticketFilters={
      support_open:task=>task.status==='open',
      support_reassign:task=>task.next_step==='reassign',
      support_complaint:task=>task.status==='open' && !!task.complaint,
      support_done:task=>task.status==='resolved'
    };
    if(hasTickets){
      options.push(['support_open','Phiếu hỗ trợ đang mở']);
      if(!service)options.push(['support_reassign','Phiếu hỗ trợ cần giao lại']);
      options.push(['support_complaint','Khiếu nại chờ xem xét'],['support_done','Phiếu hỗ trợ đã xử lý']);
    }
    // Keep End on the last lifecycle state for keyboard users.
    if(!service)options.push(['accepted','Đã nhận, chưa báo giá'],['rejected','Yêu cầu đã từ chối']);
    const label=service?'Lọc phiếu hỗ trợ':routing?'Lọc hồ sơ bàn giao':'Lọc cơ hội Sales';
    const filter=field(controls,label,null,options);
    filter.dataset.deskFilter='';
    let lookup;
    if(hasTickets){
      lookup=field(controls,'Tìm mã đơn hoặc mã phiếu hỗ trợ','search');
      lookup.dataset.supportSearch='';lookup.required=false;lookup.autocomplete='off';lookup.spellcheck=false;
      lookup.placeholder='Mã đơn, phiếu hỗ trợ hoặc khiếu nại';
      lookup.addEventListener('input',apply);
    }
    filter.addEventListener('change',apply);
    function apply(){
      // Filter by current state. A previously accepted request can since have been rejected.
      // Keep the live cards so changing this view never drops an unfinished form.
      const query=lookup?.value.trim().toLowerCase()||'', ticketFilter=ticketFilters[filter.value];
      const all=filter.value==='all' && !query, visible=new Set();
      for(const row of rows){
        const {item,card,wait,task}=row;
        const stage=filter.value==='all'?true:ticketFilter?task && ticketFilter(task):
          matches[filter.value]?matches[filter.value](row):filter.value==='assigned'?!!wait:
          filter.value==='access'?wait?.recipient_has_access===false:
          item.entity==='leads' && item.value.state===filter.value;
        const match=stage && (!query || task && [task.order_id,task.ticket_id,task.complaint?.id].some(id=>id?.toLowerCase().includes(query)));
        card.hidden=!all && !match;
        if(match)visible.add(item.value.id);
      }
      for(const {entry,line} of notes)line.hidden=!all && (entry.entity!=='leads' || !visible.has(entry.entity_id));
      const kind=query || ticketFilter?'phiếu hỗ trợ':'yêu cầu báo giá';
      notice.textContent=all?overview():(visible.size||'Không có')+' '+kind+' phù hợp.';
    }
  }
  async function load(receipt='') {
    clear();if(!cid)return;
    const generation=epoch,path=root();notice.textContent='Đang tải bàn giao…';
    try {
      const [access]=await Promise.all([api(path+'/access'),amcStaff.ready()]);if(generation!==epoch)return;
      const grantList=access.may_manage?await api(path+'/grants'):[];if(generation!==epoch)return;
      if(access.may_manage){manager(grantList);openingForecast();monthlyReport(true);}
      salesOptions=grantList.filter(g=>g.role==='sales_recipient' && g.effective);
      serviceOptions=access.may_manage?grantList.filter(g=>g.role==='service_assignee' && g.effective):null;
      if(!access.roles.length){notice.textContent='Tài khoản chưa được giao vai trò trong chiến dịch này.';return;}
      if(!access.roles.includes(active))active=access.roles[0];
      const chooser=field(controls,'Vai trò đang làm việc',null,access.roles.map(r=>[r,roles[r]]));chooser.value=active;
      chooser.addEventListener('change',async ()=>{
        const next=chooser.value;
        chooser.value=active;
        if(await allowRedraw()){active=next;load();}
      });
      const state=await api(path+'/'+active+'/inbox');if(generation!==epoch)return;
      if(['sales_recipient','marketing_operator'].includes(active))newRequest(receipt);
      if(!access.may_manage && ['marketing_operator','business_owner'].includes(active))monthlyReport(false);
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
