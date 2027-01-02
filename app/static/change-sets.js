/* One campaign per proposal. A decision refers to positions in the original list, even when a row is stale. */
function createChangeSets(api,unsaved) {
  const by = name => document.getElementById('change-sets-'+name);
  const panel = document.getElementById('change-sets'), content = by('content'), notice = by('notice');
  const campaign = by('campaign'), reload = by('reload');
  let tenant='', role='', actor='', cid='', generation=0, busy=false;
  const kind = row => row.kind==='plan' ? 'Kế hoạch' : 'Tài liệu';
  const name = row => kind(row)+' · '+row.title+' · Bản '+row.revision;
  const path = () => '/api/tenants/'+encodeURIComponent(tenant)+'/campaigns/'+encodeURIComponent(cid)+'/change-sets';
  function add(parent,tag,text,cls) {
    const el=document.createElement(tag);
    if(text!=null)el.textContent=text;
    if(cls)el.className=cls;
    parent.append(el);
    return el;
  }
  function button(parent,text,action) {
    const b=add(parent,'button',text,action?'secondary':'');
    b.type=action?'button':'submit';
    if(action)b.onclick=action;
    return b;
  }
  function message(text) {
    notice.textContent=text;
    notice.focus();
  }
  function lock(value) {
    busy=value;
    campaign.disabled=value;
    reload.disabled=value || !cid;
    content.inert=value;
  }
  function denied(error) {
    if(![401,403,404].includes(error.status))return false;
    content.replaceChildren();
    message('Không còn quyền xem hoặc không tìm thấy bộ thay đổi. Hãy tải lại.');
    return true;
  }
  async function load(saved='') {
    const mine=++generation;
    content.replaceChildren();
    notice.textContent=saved;
    lock(false);
    if(!cid)return;
    try {
      const result=await api(path());
      if(mine!==generation)return;
      render(result);
      if(saved)notice.focus();
    } catch(error) {
      if(mine!==generation || denied(error))return;
      message(saved+' Chưa đọc được danh sách. Hãy tải lại.');
    }
  }

  // Reuse the key after a lost response, but only for the very same request.
  function onSubmit(form,suffix,payload,success) {
    let last, key;
    form.onsubmit=async event=>{
      event.preventDefault();
      if(busy)return;
      const data=payload();
      if(!data)return;
      const mine=generation;
      if(!await unsaved.mayLeave({within:content,except:form}) || mine!==generation || busy)return;
      const signature=JSON.stringify(data);
      if(last!==signature){last=signature;key=crypto.randomUUID();}
      lock(true);
      notice.textContent='';
      try {
        await api(path()+suffix,'POST',{key,...data});
      } catch(error) {
        if(mine!==generation)return;
        lock(false);
        if(!denied(error))message([409,412].includes(error.status)
          ? 'Có mục đã thay đổi. Tải lại để xem mục đã cũ rồi lập đề xuất mới.'
          : 'Chưa xác nhận được kết quả. '+error.message);
        return;
      }
      if(mine===generation)await load(success);
    };
  }

  function proposal(targets) {
    if(!targets.length)return;
    const box=add(content,'details');
    box.id='change-sets-new';
    add(box,'summary','Đề xuất thay đổi');
    const form=add(box,'form'), rows=add(form,'div'), chosen=new Map();
    const picker=add(add(form,'label','Đối tượng'),'select');
    picker.dataset.unsaved='never';
    targets.forEach((target,i)=>picker.add(new Option(name(target),String(i))));
    const actions=add(form,'div',null,'review-buttons');
    const more=button(actions,'Thêm mục',()=>{
      const i=picker.selectedIndex, target=targets[i];
      if(!target || chosen.has(i) || chosen.size>=20)return;
      const item=add(rows,'article');
      add(item,'h3',name(target));
      add(item,'strong','Trước');
      add(item,'pre',target.before,'review-preview');
      const after=add(add(item,'label',target.kind==='plan'?'Mục tiêu mới':'Nội dung mới'),'textarea');
      after.maxLength=target.kind==='plan'?160:30000;
      after.required=true;
      after.defaultValue=target.before;
      const reason=add(add(item,'label','Lý do'),'input');
      reason.required=true;
      reason.maxLength=400;
      button(item,'Bỏ mục',()=>{
        item.remove();
        chosen.delete(i);
        update();
        picker.focus();
      });
      chosen.set(i,{target,after,reason});
      update();
      after.focus();
    });
    const send=button(actions,'Gửi duyệt');
    function update() {
      for(const opt of picker.options)opt.disabled=chosen.has(opt.index);
      picker.selectedIndex=targets.findIndex((_,i)=>!chosen.has(i));
      picker.disabled=more.disabled=picker.selectedIndex<0 || chosen.size>=20;
      send.disabled=!chosen.size;
    }
    update();
    onSubmit(form,'',()=>{
      const items=[];
      for(const {target,after,reason} of chosen.values()) {
        const {kind,target_id,revision,before}=target;
        if(!after.value.trim() || after.value===before || !reason.value.trim()) {
          message('Mỗi mục cần nội dung khác bản cũ và lý do thay đổi.');
          (!reason.value.trim()?reason:after).focus();
          return null;
        }
        items.push({kind,target_id,revision,before,after:after.value,reason:reason.value.trim()});
      }
      return items.length?{items}:null;
    },'Đã gửi đề xuất cho người khác duyệt.');
  }

  function showSet(host,set) {
    const pending=set.state==='pending', undo=set.state==='undone';
    const box=add(host,'details'), path='/'+encodeURIComponent(set.id);
    const accepted=set.items.filter(item=>item.accepted).length;
    const status=pending?'Chờ duyệt':undo?'Đã hoàn tác':'Đã nhận '+accepted+'/'+set.items.length;
    add(box,'summary',status+' · '+set.items[0].title+' · '+set.items.length+' mục');
    const form=add(box,'form'), choices=new Map();
    set.items.forEach((item,i)=>{
      add(form,'h3',name(item));
      add(form,'p',item.reason,'review-preview');
      add(form,'strong','Trước');
      add(form,'pre',item.before,'review-preview');
      add(form,'strong','Sau');
      add(form,'pre',item.after,'review-preview');
      if(pending && item.stale)add(form,'span','Đã cũ · Cần lập lại','state-chip').dataset.tone='attention';
      else if(pending && set.can_decide) {
        const check=add(add(form,'label','Nhận mục '+(i+1)),'input');
        check.type='checkbox';
        choices.set(i,check);
      } else if(!pending) {
        add(form,'span',item.accepted?(undo?'Đã hoàn tác':'Đã nhận'):'Đã từ chối','state-chip');
        if(item.accepted && item.stale && !undo)add(form,'p','Đã có thay đổi sau khi nhận. Không thể hoàn tác.');
      }
    });
    if(pending && !set.can_decide)add(form,'p','Chờ người khác duyệt.');
    if(pending && set.can_decide) {
      const indices=()=>Array.from(choices.keys()).filter(i=>choices.get(i).checked);
      add(form,'p','Mục không chọn sẽ bị từ chối. Bản mới cần duyệt lại.');
      const decide=button(form,'Từ chối tất cả');
      form.onchange=()=>{
        const count=indices().length;
        decide.textContent=count?'Nhận '+count+' mục':'Từ chối tất cả';
      };
      onSubmit(form,path+'/decisions',()=>({accepted:indices()}),'Đã ghi quyết định.');
    } else if(set.can_undo) {
      add(form,'p','Hoàn tác tạo bản mới từ nội dung trước khi nhận. Bản mới cần duyệt lại.');
      button(form,'Hoàn tác các mục đã nhận');
      onSubmit(form,path+'/undo',()=>({}),'Đã hoàn tác. Bản mới cần duyệt lại.');
    }
  }

  function render({sets,targets}) {
    proposal(targets);
    const pending=sets.filter(set=>set.state==='pending');
    if(!pending.length)add(content,'p','Không có thay đổi chờ duyệt.','empty');
    pending.forEach(set=>showSet(content,set));
    const history=sets.filter(set=>set.state!=='pending');
    if(history.length) {
      const box=add(content,'details');
      add(box,'summary','Lịch sử ('+history.length+')');
      history.forEach(set=>showSet(box,set));
    }
  }

  campaign.onchange=async()=>{
    const next=campaign.value, mine=generation;
    campaign.value=cid;
    if(busy || !await unsaved.mayLeave({within:content}) || mine!==generation)return;
    campaign.value=cid=next;
    void load();
  };
  reload.onclick=async()=>{
    const mine=generation;
    if(!busy && await unsaved.mayLeave({within:content}) && mine===generation)void load();
  };
  return {
    scope(nextTenant,nextRole,rows,user) {
      const allowed=['owner','admin'].includes(nextRole) && rows.length>0;
      const same=allowed && nextTenant===tenant && nextRole===role && user===actor && rows.some(row=>row.id===cid);
      tenant=nextTenant;role=nextRole;actor=user;
      panel.hidden=!allowed;
      if(same && (busy || unsaved.hasPending(content)))return;
      campaign.replaceChildren(new Option('Chọn chiến dịch',''));
      if(allowed)for(const row of rows)campaign.add(new Option(row.name,row.id));
      campaign.value=cid=same?cid:allowed && rows.length===1?rows[0].id:'';
      void load();
    },
  };
}
