"""Run 105: page part four (event tasks) is drawn in app/static/influence-desk.js and styled in app/static/influence-desk.css, after its
journey was red on the old page. The files keep the line endings they have. Every substitution is counted.
Usage: r105_patch_page.py <influence-desk.js> <influence-desk.css>"""
import sys
from pathlib import Path

JS, CSS = Path(sys.argv[1]), Path(sys.argv[2])


def patch(path, pairs, append=""):
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        assert text.count(old) == 1, (path.name, text.count(old), old[:80])
        text = text.replace(old, new)
    if append:
        assert append.strip() not in text
        text = text.rstrip("\n") + "\n" + append
    path.write_bytes(text.replace("\n", eol).encode("utf-8"))
    print("patched", path.name, "lines", text.count("\n"))


patch(JS, [
    ("let run=new Map(), papers=new Map(), deals=new Map(), opened=new Set(), runFocus=null;",
     "let run=new Map(), papers=new Map(), deals=new Map(), plans=new Map(), opened=new Set(), runFocus=null;"),
    ("    const found=run.get(brief.id), written=papers.get(brief.id), agreed=deals.get(brief.id);\n"
     "    if(!found || !written || !agreed){node(body,'p','Đang đọc pha thực thi…','empty');return;}",
     "    const found=run.get(brief.id), written=papers.get(brief.id), agreed=deals.get(brief.id), worked=plans.get(brief.id);\n"
     "    if(!found || !written || !agreed || !worked){node(body,'p','Đang đọc pha thực thi…','empty');return;}"),
    ("    for(const a of agreed)agreementCard(book,brief,a,found);\n  }",
     "    for(const a of agreed)agreementCard(book,brief,a,found);\n"
     "    const work=node(body,'section',null,'influence-part');\n"
     "    node(work,'h3','Việc của sự kiện');\n"
     "    const crew=people(brief,found,written,agreed,worked);\n"
     "    if(mayWrite())addTask(work,brief,crew);\n"
     "    const board=node(work,'div',null,'influence-tasks');\n"
     "    if(!worked.length)node(board,'p','Chưa có việc nào.','empty');\n"
     "    for(const t of worked)taskCard(board,brief,t,crew);\n"
     "  }"),
    ("    run.set(brief.id,null);papers.set(brief.id,null);deals.set(brief.id,null);",
     "    run.set(brief.id,null);papers.set(brief.id,null);deals.set(brief.id,null);plans.set(brief.id,null);"),
    ("      const found=await api(base+'/prospects'), written=await api(base+'/drafts'), agreed=await api(base+'/agreements');\n"
     "      if(generation!==epoch)return;\n"
     "      run.set(brief.id,found);papers.set(brief.id,written);deals.set(brief.id,agreed);",
     "      const found=await api(base+'/prospects'), written=await api(base+'/drafts'), agreed=await api(base+'/agreements'), worked=await api(base+'/tasks');\n"
     "      if(generation!==epoch)return;\n"
     "      run.set(brief.id,found);papers.set(brief.id,written);deals.set(brief.id,agreed);plans.set(brief.id,worked);"),
    ("      run.delete(brief.id);papers.delete(brief.id);deals.delete(brief.id);",
     "      run.delete(brief.id);papers.delete(brief.id);deals.delete(brief.id);plans.delete(brief.id);"),
    ("run.clear();papers.clear();deals.clear();opened.clear();runFocus=null;}",
     "run.clear();papers.clear();deals.clear();plans.clear();opened.clear();runFocus=null;}"),
    ("  function scope(t,r,c,u,b) {",
     r'''  /* The fourth block of the execution panel (AD-60, part four): the event tasks of the brief. Whether a task is overdue is computed
     by the server at the time of reading; a task is finished once and then takes no change. The page has no list of the staff of the
     tenant, so the staff member in charge is chosen among the people this brief already names, or is named by their code. */
  function people(brief,...groups) {
    const ids=new Set([user]);
    for(const rows of groups)for(const row of rows)ids.add(row.author_id);
    for(const t of plans.get(brief.id) || [])ids.add(t.assignee_id);
    return [...ids].filter(Boolean);
  }
  const crewName=id=>id===user ? 'Tôi' : 'mã '+(id || '').slice(0,8);

  function inCharge(parent,ids) {
    /* A select among the people the brief names, or the code of another staff member; the code is needed only when that is chosen. */
    const pick=choose(parent,'Người phụ trách',[...ids.map(id=>[id,crewName(id)]),['other','Nhân viên khác (nhập mã)']]);
    const wrapper=node(parent,'label','Mã nhân viên'), code=node(wrapper,'input');code.type='text';code.maxLength=36;code.required=false;code.pattern='[0-9a-fA-F-]{36}';
    pick.addEventListener('change',()=>{code.required=pick.value==='other';});
    return ()=>pick.value==='other' ? code.value.trim() : pick.value;
  }

  function addTask(parent,brief,ids) {
    const local=node(parent,'form',null,'influence-task-add');
    const title=input(local,'Tên việc','text');title.maxLength=160;
    const due=input(local,'Hạn','datetime-local');
    const read=inCharge(local,ids);
    const button=node(local,'button','Thêm việc');button.type='submit';
    node(parent,'p','Ô «Mã nhân viên» chỉ cần điền khi chọn «Nhân viên khác».','influence-draft-meta');
    let request='';
    local.oninput=()=>{if(!request)request=crypto.randomUUID();};
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      /* The deadline is written in the time zone of the browser and sent with its offset from UTC. */
      const body={title:title.value.trim(),deadline:new Date(due.value).toISOString().replace('Z','+00:00'),assignee_id:read(),request_key:request || crypto.randomUUID()};
      /* The request key stays until the task is recorded, so sending the same form again does not make a second task. */
      if(await sendRun(brief,null,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/tasks','POST',body),'Đã thêm việc: '+body.title)){
        request='';local.reset();
      }
    };
  }

  function taskCard(board,brief,t,ids) {
    const block=node(board,'article',null,'influence-task');block.dataset.id=t.id;block.dataset.status=t.status;block.dataset.overdue=String(t.overdue);
    const place=root()+'/'+encodeURIComponent(brief.id)+'/tasks/'+encodeURIComponent(t.id);
    const head=node(block,'h5',t.title+' · '+(t.status==='done' ? 'Đã hoàn thành' : 'Cần làm'+(t.overdue ? ' · quá hạn' : '')));head.tabIndex=-1;
    node(block,'p','Người phụ trách: '+crewName(t.assignee_id)+' · Hạn: '+when(t.deadline));
    if(t.status==='done')node(block,'p','Hoàn thành lúc '+when(t.done_at)+' bởi '+who(t.done_by));
    node(block,'p','Phiên bản: '+t.version+' · Lập lúc '+when(t.created_at)+' bởi '+who(t.author_id)+' · sửa lần cuối '+when(t.updated_at),'influence-draft-meta');
    if(mayWrite() && t.status!=='done'){
      const actions=node(block,'div',null,'influence-actions');
      /* The staff member in charge changes from the version the page read. */
      const swap=node(actions,'details',null,'influence-task-reassign');
      node(swap,'summary','Đổi người phụ trách');
      const local=node(swap,'form',null,'influence-reassign');
      const read=inCharge(local,ids);
      const save=node(local,'button','Lưu người phụ trách');save.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await sendRun(brief,t,save,()=>api(place+'/assignee','PUT',{assignee_id:read(),expected_version:t.version}),'Đã đổi người phụ trách của việc: '+t.title);
      };
      /* A task is finished once, from the version the page read. */
      const done=node(actions,'button','Ghi đã hoàn thành');done.type='button';
      done.addEventListener('click',()=>sendRun(brief,t,done,()=>api(place+'/done','PUT',{expected_version:t.version}),'Đã ghi hoàn thành việc: '+t.title));
    }
  }

  function scope(t,r,c,u,b) {'''),
])

patch(CSS, [], append=r'''
/* The fourth block of the execution panel: event tasks. A task is a card in the one column of its block; an overdue task says so. */
.influence-tasks{display:grid;grid-template-columns:minmax(0,1fr);gap:.75rem}
.influence-task{display:grid;grid-template-columns:minmax(0,1fr);gap:.25rem;min-width:0;padding:.75rem;border:1px solid var(--border);border-radius:16px}
.influence-task p{margin:.25rem 0;overflow-wrap:anywhere}
.influence-task h5{margin:0;overflow-wrap:anywhere}
/* The forms of a task are grids whose tracks never exceed the room there is. */
.influence-task-add,.influence-reassign{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(14rem,100%),1fr));gap:.5rem;align-items:end;min-width:0;max-width:48rem}
.influence-task-add select,.influence-task-add input,.influence-reassign select,.influence-reassign input{width:100%;min-width:0}
.influence-task-add button,.influence-reassign button{justify-self:start}
.influence-task-reassign{flex:1 1 30rem;min-width:0}
.influence-task-reassign summary{cursor:pointer;margin-bottom:.5rem;font-weight:600}
''')
