/* Review a single proposal. No invocation is opened here. */
function ownerToolQueue({api,node,parent,empty,tenant,user,unsaved,client,customers,campaigns,active}) {
  const root='/api/tenants/'+encodeURIComponent(tenant);
  const titles=new Map(campaigns.map(c=>[c.id,c.name]));
  const labels=new Map([['approved_facts','Dữ kiện đã duyệt'],['brand_memory','Bộ nhớ thương hiệu'],
    ['campaign_brief','Thông tin chiến dịch'],['campaign_plan','Kế hoạch đã duyệt'],['period_report','Báo cáo doanh thu']]);
  const names=keys=>keys.map(k=>labels.get(k)||k).join(' · ')||'Chưa có';
  const roles=new Map([
    ['ai-managing-director','Giám đốc điều hành'],
    ['ai-marketing-operations-director','Giám đốc vận hành Marketing'],
    ['ai-resource-project-manager','Quản lý nguồn lực và dự án'],
    ['ai-executive-assistant','Trợ lý điều hành'],
    ['ai-business-development','Phát triển kinh doanh'],
    ['ai-solutions-consultant','Tư vấn giải pháp'],
    ['ai-account-director','Giám đốc khách hàng'],
    ['ai-client-success','Chăm sóc khách hàng'],
    ['ai-commercial-proposal-specialist','Đề xuất thương mại'],
    ['ai-market-researcher','Nghiên cứu thị trường'],
    ['ai-consumer-insights-analyst','Phân tích khách hàng'],
    ['ai-competitor-intelligence','Phân tích đối thủ'],
    ['ai-marketing-strategist','Chiến lược Marketing'],
    ['ai-brand-strategist','Chiến lược thương hiệu'],
    ['ai-product-marketing-gtm','Tiếp thị sản phẩm'],
    ['ai-customer-journey-planner','Hành trình khách hàng'],
    ['ai-creative-director','Giám đốc sáng tạo'],
    ['ai-copywriter-content-strategist','Viết và lập chiến lược nội dung'],
    ['ai-social-content-specialist','Nội dung mạng xã hội'],
    ['ai-visual-design','Thiết kế hình ảnh'],
    ['ai-video-storyboard','Kịch bản hình ảnh'],
    ['ai-editorial-localization','Biên tập và bản địa hóa'],
    ['ai-digital-asset-librarian','Quản lý tài sản số'],
    ['ai-performance-media-planner','Lập kế hoạch quảng cáo'],
    ['ai-google-ads-specialist','Quảng cáo Google'],
    ['ai-meta-ads-specialist','Quảng cáo Meta'],
    ['ai-tiktok-linkedin-channel-specialist','Kênh TikTok và LinkedIn'],
    ['ai-seo-geo-specialist','Tối ưu tìm kiếm'],
    ['ai-website-cro-specialist','Tối ưu chuyển đổi website'],
    ['ai-crm-lifecycle-specialist','Chăm sóc khách hàng qua CRM'],
    ['ai-pr-influencer-event-coordinator','Điều phối truyền thông và sự kiện'],
    ['ai-marketing-data-analyst','Phân tích dữ liệu Marketing'],
    ['ai-attribution-experiment-analyst','Phân tích phân bổ và thử nghiệm'],
    ['ai-martech-tracking-specialist','Theo dõi công nghệ Marketing'],
    ['ai-content-qa','Kiểm định nội dung'],
    ['ai-policy-brand-compliance','Chính sách và thương hiệu'],
    ['ai-cost-capacity-analyst','Phân tích chi phí và năng lực']
  ]);
  const roleName=role=>'AI · '+(roles.get(role)||role);
  function button(el,text,click){
    const b=node(el,'button',text,'secondary');
    b.type='button';
    b.onclick=click;
    return b;
  }
  const box=node(parent,'div');
  box.id='ai-tool-queue';
  const load=button(box,'Duyệt công cụ AI',()=>read(0));
  load.id='ai-tool-queue-load';
  const status=node(box,'p');
  status.id='ai-tool-status';
  status.setAttribute('role','status');
  status.tabIndex=-1;
  const results=node(box,'div'), review=node(box,'div');
  review.id='ai-tool-review';
  let ticket=0, offset=0;
  const visible=id=>ticket===id && box.isConnected && active();
  function clear(message){
    results.replaceChildren();
    review.replaceChildren();
    status.textContent=message;
    if(empty)empty.hidden=true;
    load.disabled=false;
    return ++ticket;
  }
  function stale(){
    clear('Đề xuất đã thay đổi hoặc không còn trong phạm vi này. Hãy tải lại.');
    status.focus();
  }
  async function read(start){
    const id=clear('Đang kiểm tra đề xuất…');
    load.disabled=true;
    offset=start;
    const query=new URLSearchParams();
    if(client)query.set('client_id',client);
    if(start)query.set('offset',start);
    try{
      const data=await api(root+'/ai-tool-queue?'+query);
      if(!visible(id))return;
      load.textContent='Tải lại đề xuất AI';
      const paged=start || data.next_offset;
      status.textContent=paged?data.total+' đề xuất trên trang này':
        data.total?data.total+' đề xuất chờ bạn':'Không có đề xuất công cụ AI chờ bạn.';
      if(data.total){
        const list=node(results,'ul',null,'owner-list');
        for(const row of data.items){
          const li=node(list,'li');
          node(li,'strong',roleName(row.role));
          node(li,'small',[customers.get(row.client_id),titles.get(row.campaign_id)||row.campaign_id.slice(0,8),
            row.tool_count+' công cụ'].filter(Boolean).join(' · '));
          button(li,'Xem đề xuất '+row.id.slice(0,8),()=>open(row)).dataset.proposal=row.id;
        }
      }
      if(data.previous_offset!=null)button(results,'Trang trước',()=>read(data.previous_offset));
      if(data.next_offset!=null)button(results,'Trang sau',()=>read(data.next_offset));
    }catch{
      if(visible(id))status.textContent='Chưa tải được đề xuất. Hãy thử lại.';
    }finally{
      if(visible(id)){load.disabled=false;status.focus();}
    }
  }
  async function open(item){
    const id=clear('Đang đối chiếu đề xuất…');
    const path=root+'/campaigns/'+encodeURIComponent(item.campaign_id)+'/ai-tools/'+encodeURIComponent(item.role);
    try{
      const p=await api(path+'/proposals/'+encodeURIComponent(item.id)+'?client_id='+encodeURIComponent(item.client_id));
      if(!visible(id))return;
      if(['id','client_id','campaign_id','role','base_revision'].some(k=>item[k]!==p[k]) ||
         !p.digest || !p.tools?.length || p.tools.length!==item.tool_count)return stale();
      load.hidden=true;
      status.textContent='';
      const title=node(review,'strong',roleName(p.role));
      title.title=p.role;
      title.tabIndex=-1;
      node(review,'small',[customers.get(p.client_id),p.campaign,'#'+p.id.slice(0,8)].filter(Boolean).join(' · '));
      node(review,'p',p.note);
      const list=node(review,'ul',null,'owner-list');
      for(const [label,tools] of [['Hiện dùng',p.current_tools],['Sau khi duyệt',p.tools]]){
        const li=node(list,'li');
        node(li,'small',label);
        node(li,'strong',names(tools));
      }
      const form=node(review,'form');
      const label=node(form,'label','Lý do duyệt');
      const note=node(label,'input');
      note.id='ai-tool-note';
      note.required=true;
      note.maxLength=240;
      note.onkeydown=event=>{if(event.key==='Enter')event.preventDefault();};
      const actions=node(form,'div');
      const back=button(actions,'Quay lại',async()=>{
        if(await unsaved.mayLeave({within:review}) && visible(id)){load.hidden=false;read(offset);}
      });
      const approve=node(actions,'button','Duyệt danh sách');
      approve.id='ai-tool-approve';
      approve.type='submit';
      approve.disabled=true;
      note.oninput=()=>{approve.disabled=!note.value.trim();};
      let command;
      form.onsubmit=async event=>{
        event.preventDefault();
        if(!visible(id) || approve.disabled || !note.value.trim())return;
        command??={decision:'approve',key:crypto.randomUUID(),proposal_id:p.id,proposal_digest:p.digest,
          expected_revision:p.base_revision,note:note.value.trim()};
        note.disabled=approve.disabled=back.disabled=true;
        form.setAttribute('aria-busy','true');
        status.textContent='Đang ghi quyết định…';
        try{
          const receipt=await api(path+'/decisions','POST',command);
          if(!visible(id))return;
          if(!receipt.id || !receipt.digest || receipt.approved_by!==user || receipt.note!==command.note ||
             JSON.stringify(Object.keys(receipt.tools||{}).sort())!==JSON.stringify(p.tools) ||
             receipt.proposal_id!==p.id || receipt.campaign_id!==p.campaign_id || receipt.role!==p.role ||
             receipt.decision!=='approve' || receipt.revision!==p.base_revision+1)throw new Error();
          load.hidden=false;
          clear('Đã duyệt danh sách công cụ · v'+receipt.revision);
          status.focus();
        }catch(error){
          if(!visible(id))return;
          if([401,403,404,409,412].includes(error.status)){load.hidden=false;return stale();}
          form.removeAttribute('aria-busy');
          approve.disabled=back.disabled=false;
          if(error.status===422){
            command=null;
            note.disabled=false;
            status.textContent='Kiểm tra lại lý do duyệt.';
            note.focus();
          }else{
            status.textContent='Chưa xác nhận được kết quả. Thử lại để kiểm tra cùng quyết định.';
            approve.textContent='Thử lại';
            approve.focus();
          }
        }
      };
      title.focus();
    }catch(error){
      if(!visible(id))return;
      load.hidden=false;
      if([403,404,409].includes(error.status))return stale();
      clear('Chưa mở được đề xuất. Hãy tải lại.');
      status.focus();
    }
  }
}
