/* Owner view. A policy change is not evidence that the worker has resumed. */
function ownerModelWaits({api,node,parent,empty,tenant,client,customers,active,openRun}) {
  const path='/api/tenants/'+encodeURIComponent(tenant)+'/model-waits';
  const panel=node(parent,'div');
  panel.id='model-waits';
  function button(host,text,run){
    const b=node(host,'button',text,'secondary');
    b.type='button';
    b.onclick=run;
    return b;
  }
  const load=button(panel,'Việc chờ mô hình',()=>read(0));
  load.id='model-waits-load';
  const status=node(panel,'p');
  status.id='model-waits-status';
  status.setAttribute('role','status');
  status.tabIndex=-1;
  const results=node(panel,'div'), detail=node(panel,'div');
  detail.id='model-wait-detail';
  let ticket=0, request;
  const current=id=>ticket===id && panel.isConnected && active() && document.body.dataset.screen==='owner';
  function start(message){
    request?.abort();
    request=new AbortController();
    results.replaceChildren();
    detail.replaceChildren();
    if(empty)empty.hidden=true;
    status.textContent=message;
    return ++ticket;
  }
  function fail(error){
    start([403,404,409].includes(error.status)?'Việc không còn chờ hoặc bạn không còn quyền xem.':'Chưa tải được dữ liệu. Hãy thử lại.');
    load.hidden=load.disabled=false;
    status.focus();
  }
  const caption=row=>row.brand+' · '+row.campaign+' · #'+row.id.slice(0,8);
  async function read(offset){
    const id=start('Đang kiểm tra tác vụ…');
    load.disabled=true;
    const query=new URLSearchParams();
    if(client)query.set('client_id',client);
    if(offset)query.set('offset',offset);
    try{
      const data=await api(path+'?'+query,'GET',null,false,request.signal);
      if(!current(id))return;
      load.disabled=false;
      load.textContent='Kiểm tra lại tác vụ';
      status.textContent=offset || data.next_offset?data.total+' việc chờ trên trang này':
        data.total?data.total+' việc chờ mô hình':'Không có việc chờ mô hình.';
      if(data.total){
        const list=node(results,'ul',null,'owner-list');
        for(const row of data.items){
          const item=node(list,'li');
          node(item,'strong',caption(row));
          node(item,'small',[customers.get(row.client_id),modelWaitReason(row.waiting)].filter(Boolean).join(' · '));
          const b=button(item,'Xem tác vụ',()=>inspect(row,offset));
          b.dataset.run=row.id;
          b.setAttribute('aria-label','Xem tác vụ '+caption(row));
        }
      }
      if(data.previous_offset!=null)button(results,'Trang trước',()=>read(data.previous_offset));
      if(data.next_offset!=null)button(results,'Trang sau',()=>read(data.next_offset));
      status.focus();
    }catch(error){if(current(id))fail(error);}
  }
  function policy(p){
    return p?.revision?(p.when_unavailable==='deterministic'?'Soạn theo mẫu':'Chờ mô hình')+' · v'+p.revision:'Chờ mô hình · mặc định';
  }
  async function inspect(row,offset){
    const id=start('Đang đối chiếu chính sách…');
    try{
      const item=await api(path+'/'+encodeURIComponent(row.id)+'?client_id='+encodeURIComponent(row.client_id),'GET',null,false,request.signal);
      if(!current(id))return;
      if(['id','client_id','brand_id','campaign_id'].some(k=>row[k]!==item[k]) || !item.waiting)return fail({status:409});
      load.hidden=true;
      status.textContent='';
      const title=node(detail,'strong',caption(item));
      title.tabIndex=-1;
      node(detail,'small',customers.get(item.client_id));
      node(detail,'p','Đang chờ vì '+modelWaitReason(item.waiting)+'.');
      const list=node(detail,'ul',null,'owner-list');
      function line(label,value){
        const li=node(list,'li');
        node(li,'small',label);
        node(li,'strong',value);
      }
      line('Đang áp dụng',item.template_path?policy(item.pinned):'Chỉ chờ mô hình');
      line('Thương hiệu',policy(item.policy));
      if(!item.template_path)node(detail,'p','Luồng này không hỗ trợ soạn theo mẫu.');
      else if(item.policy_changed)node(detail,'p','Biên tập viên cần áp dụng quyết định mới cho việc này.');
      const actions=node(detail,'div');
      button(actions,'Quay lại',()=>{load.hidden=false;read(offset);});
      const open=button(actions,'Mở báo cáo',async()=>{
        open.disabled=true;
        try{
          await openRun(tenant,item,()=>current(id));
        }catch(error){if(current(id))fail(error);}
        finally{open.disabled=false;}
      });
      open.id='model-wait-open';
      title.focus();
    }catch(error){if(current(id))fail(error);}
  }
  return ()=>{
    start('');
    load.hidden=false;
    load.textContent='Việc chờ mô hình';
    if(empty)empty.hidden=false;
  };
}
