/* The claim sheets of one campaign: what Sales may tell a customer, sentence by sentence, with the approved wording and its conditions.
   An approver hands a sheet over on the approval screen; the Sales recipient of the campaign and the approvers read it here. The block
   follows the chosen campaign and stays hidden for everyone else. Every text is written with textContent. */
function createClaimSheets(api) {
  const by=id=>document.getElementById(id);
  const panel=by('claim-sheets'), where=by('claim-sheets-campaign'), notice=by('claim-sheets-notice'), list=by('claim-sheets-list');
  const tools=by('claim-sheets-tools'), paper=by('claim-sheets-paper');
  const STATES={current:'Đang dùng',superseded:'Đã có bản mới'}, KINDS={product:'sản phẩm',service:'dịch vụ',market:'thị trường'};
  let tenant='', role='', actor='', campaigns=[], cid='', asked='', opened='', wanted='', turn=0;
  const node=(parent,tag,text,name)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(name)n.className=name;parent.append(n);return n;};
  const root=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/campaigns/'+encodeURIComponent(cid);
  const local={timeZone:'Asia/Ho_Chi_Minh',day:'2-digit',month:'2-digit',year:'numeric'};
  const day=value=>new Date(value).toLocaleDateString('vi-VN',local);
  const campaignName=()=>campaigns.find(c=>c.id===cid)?.name||'';
  const withdrawn=sheet=>sheet.claims.some(c=>c.evidence.some(e=>!e.in_force));

  function clear() {turn++;opened=wanted='';panel.hidden=tools.hidden=true;notice.textContent=where.textContent='';list.replaceChildren();paper.replaceChildren();}
  function choose(id) {clear();cid=id;if(id)void load();}

  function basis(item,evidence) {
    const {claim,source}=evidence;
    if(claim) {
      node(item,'p','Lời đã duyệt: '+claim.wording);
      if(claim.qualifiers.length)for(const condition of claim.qualifiers)node(item,'p','Điều kiện: '+condition);
      else node(item,'p','Không có điều kiện kèm theo.');
    }
    node(item,'p','Nguồn: '+(source.restricted?'Nguồn nội bộ, hỏi quản trị viên':claim?'tài liệu đã duyệt, bản '+source.revision
      :'hồ sơ '+(KINDS[source.kind]||'')+' đã duyệt, bản '+source.revision));
    if(evidence.in_force)node(item,'p','Còn hiệu lực');
    else node(item,'span','Không còn hiệu lực','state-chip').dataset.tone='attention';
  }
  // The same sheet on the screen and on paper; only the printed one carries the day it was printed.
  function write(host,sheet,printed=null) {
    host.replaceChildren();
    const page=node(host,'article',null,'weekly-sheet');
    node(page,'h4',sheet.title);
    node(page,'p','Chiến dịch: '+campaignName());
    node(page,'p','Trạng thái: '+STATES[sheet.status]+' · Giao ngày '+day(sheet.issued_at)+' · Lần lưu '+sheet.qa_revision);
    node(page,'p','Duyệt bởi: Người duyệt nội bộ');
    if(printed) {
      node(page,'p','Ngày in: '+printed.toLocaleString('vi-VN',{...local,hour:'2-digit',minute:'2-digit'}));
      node(node(page,'p'),'strong','Kiểm lại trước khi dùng');
    }
    node(page,'h5','Câu có căn cứ');
    const claims=node(page,'ul');
    for(const claim of sheet.claims) {
      const item=node(claims,'li');
      if(claim.field==='title')node(item,'p','Tiêu đề bài');
      node(item,'strong',claim.text);
      for(const evidence of claim.evidence)basis(item,evidence);
    }
    if(sheet.other_lines.length) {
      node(page,'h5','Không dùng để cam kết với khách');
      node(page,'p','Các câu này không có căn cứ đã duyệt.');
      const others=node(page,'ul');
      for(const line of sheet.other_lines)node(others,'li',line);
    }
    return page;
  }
  function show(sheet) {
    tools.hidden=!sheet;
    if(!sheet){opened='';paper.replaceChildren();return;}
    const page=write(paper,sheet);
    page.tabIndex=-1;
    if(withdrawn(sheet))paper.prepend(node(paper,'p','Có câu không còn hiệu lực. Không dùng câu đó với khách. Phiếu này không in được, hãy hỏi quản trị viên.','lead-alert'));
  }
  function rows(items) {
    list.replaceChildren();
    if(!items.length){node(list,'p','Chưa có phiếu căn cứ. Quản trị viên giao từ bài đã duyệt.','empty');return;}
    for(const row of items) {
      const item=node(list,'div',null,'item'), about=node(item,'div'), actions=node(item,'div',null,'item-actions');
      node(about,'strong',row.title);
      node(about,'small','Giao ngày '+day(row.issued_at)+' · Lần lưu '+row.qa_revision);
      const chip=node(actions,'span',STATES[row.status],'state-chip');
      if(row.status!=='current')chip.dataset.tone='attention';
      if(!row.in_force)node(actions,'span','Có câu hết hiệu lực','state-chip').dataset.tone='attention';
      const button=node(actions,'button','Mở phiếu','secondary');button.type='button';
      button.setAttribute('aria-label','Mở phiếu '+row.title+', giao ngày '+day(row.issued_at));
      button.onclick=async()=>{wanted=row.id;if(await load())paper.querySelector('article').focus();};
    }
  }
  // Returns the open sheet as it stands now, or nothing. An answer that arrives after another choice is dropped.
  // `opened` names the sheet on the screen; one that is only asked for takes its place when it has arrived.
  async function load(id=wanted || opened) {
    const mine=++turn, late=()=>mine!==turn;
    notice.textContent='';
    try {
      if(!['owner','admin'].includes(role)) {
        const access=await api(root()+'/business-desk/access');
        if(late())return null;
        if(!access.roles.includes('sales_recipient')){clear();return null;}
      }
      panel.hidden=false;where.textContent='Chiến dịch: '+campaignName();
      const items=await api(root()+'/claim-sheets');
      const sheet=!late() && items.some(row=>row.id===id) ? await api(root()+'/claim-sheets/'+encodeURIComponent(id)) : null;
      if(late())return null;
      wanted='';opened=id;
      rows(items);show(sheet);
      return sheet;
    } catch(error) {
      if(late())return null;
      wanted='';
      if([401,403,404].includes(error.status))clear();
      else notice.textContent='Chưa đọc được phiếu căn cứ. '+error.message;
      return null;
    }
  }
  by('claim-sheets-reload').onclick=()=>load();
  by('claim-sheets-print').onclick=async()=>{
    const sheet=await load(opened);  // read again: a source may have been withdrawn since the sheet was opened
    if(!sheet)return;
    if(withdrawn(sheet)){notice.textContent='Không in được vì có câu không còn hiệu lực. Hãy hỏi quản trị viên.';return;}
    printSheet(write(document.createElement('div'),sheet,new Date()));
  };
  // Captured: the role desk puts the old choice back while it asks about unsaved text.
  by('desk-campaign').addEventListener('change',event=>choose(event.target.value),true);
  document.addEventListener('amc-claim-sheet-issued',()=>{if(cid)void load();});
  return {
    scope(nextTenant,nextRole,rows,user) {
      const same=nextTenant===tenant && nextRole===role && user===actor && rows.some(c=>c.id===cid);
      tenant=nextTenant;role=nextRole;actor=user;campaigns=rows;
      if(same){void load();return;}
      asked='';choose(rows.length===1?rows[0].id:'');
    },
    follow(id) {if(id!==asked){asked=id;if(id!==cid)choose(id);}}, // the address names a campaign; a later choice on the page stays
  };
}
