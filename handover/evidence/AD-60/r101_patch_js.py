"""Run 101: page part two (drafts) inside the execution panel of the influence page: the helpers of the panel load both lists, the
panel gets one block a part, and a draft card shows its wording, the check of its current revision and the staff actions.
Every change is located by a line marker and counted. Usage: r101_patch_js.py <influence-desk.js> <influence-desk.css>"""
import sys
from pathlib import Path

js, css = Path(sys.argv[1]), Path(sys.argv[2])
text = js.read_bytes().decode("utf-8")
assert chr(13) not in text
lines = text.split("\n")


def sub(old, new):
    global text, lines
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
    lines = text.split("\n")


def span(start, end_marker, new_lines):
    """Replace the lines from the one that starts with `start` up to the first following line equal to `end_marker`."""
    global text, lines
    first = [n for n, line in enumerate(lines) if line.startswith(start)]
    assert len(first) == 1, (start, len(first))
    last = lines.index(end_marker, first[0])
    lines = lines[:first[0]] + new_lines + lines[last + 1:]
    text = "\n".join(lines)
    return last - first[0] + 1


sub("declined:'Đã từ chối'};\n", "declined:'Đã từ chối'};\n"
    "  const draftKinds={outreach:'Thư ngỏ',press_release:'Thông cáo báo chí',statement:'Tuyên bố'}, scopes={within_scope:'Trong phạm vi',outside_scope:'Ngoài phạm vi'};\n")
sub("  let run=new Map(), opened=new Set(), runFocus=null;", "  let run=new Map(), papers=new Map(), opened=new Set(), runFocus=null;")
sub("node(panel,'summary','Pha thực thi · Ứng viên');", "node(panel,'summary','Pha thực thi');")
old_lines = span("  function drawRun(body,brief) {", "  }", [
    "  function drawRun(body,brief) {",
    "    body.replaceChildren();",
    "    const found=run.get(brief.id), written=papers.get(brief.id);",
    "    if(!found || !written){node(body,'p','Đang đọc pha thực thi…','empty');return;}",
    "    /* One block a part of the execution; each shows only what the signed-in role may do. */",
    "    const prospects=node(body,'section',null,'influence-part');",
    "    node(prospects,'h3','Ứng viên');",
    "    if(mayWrite())addProspect(prospects,brief);",
    "    const column=node(prospects,'div',null,'influence-prospects');",
    "    if(!found.length)node(column,'p','Chưa có ứng viên nào.','empty');",
    "    for(const p of found)prospectCard(column,brief,p);",
    "    const drafts=node(body,'section',null,'influence-part');",
    "    node(drafts,'h3','Bản thảo');",
    "    if(mayWrite())addDraft(drafts,brief);",
    "    const shelf=node(drafts,'div',null,'influence-drafts');",
    "    if(!written.length)node(shelf,'p','Chưa có bản thảo nào.','empty');",
    "    for(const d of written)draftCard(shelf,brief,d);",
    "  }",
])
assert old_lines == 9, old_lines
sub("    run.set(brief.id,null);\n    try {\n      const found=await api(root()+'/'+encodeURIComponent(brief.id)+'/prospects');\n      if(generation!==epoch)return;\n      run.set(brief.id,found);\n",
    "    run.set(brief.id,null);papers.set(brief.id,null);\n    try {\n      const base=root()+'/'+encodeURIComponent(brief.id);\n      const [found, written]=await Promise.all([api(base+'/prospects'), api(base+'/drafts')]);\n      if(generation!==epoch)return;\n      run.set(brief.id,found);papers.set(brief.id,written);\n")
sub("      run.delete(brief.id);\n", "      run.delete(brief.id);papers.delete(brief.id);\n")
sub("run.clear();opened.clear();runFocus=null;}", "run.clear();papers.clear();opened.clear();runFocus=null;}")
NEW = [
    "  function addDraft(parent,brief) {",
    "    const local=node(parent,'form',null,'influence-draft-add');",
    "    const kind=choose(local,'Loại bản thảo',[['outreach','Thư ngỏ'],['press_release','Thông cáo báo chí'],['statement','Tuyên bố']]);",
    "    const title=input(local,'Tiêu đề','text');title.maxLength=160;",
    "    const content=input(local,'Nội dung','textarea');content.maxLength=4000;",
    "    const button=node(local,'button','Thêm bản thảo');button.type='submit';",
    "    let request='';",
    "    local.oninput=()=>{if(!request)request=crypto.randomUUID();};",
    "    local.onsubmit=async event=>{",
    "      event.preventDefault();",
    "      if(!local.reportValidity())return;",
    "      const body={kind:kind.value,title:title.value.trim(),content:content.value.trim(),request_key:request || crypto.randomUUID()};",
    "      /* The request key stays until the draft is recorded, so sending the same form again does not make a second draft. */",
    "      if(await sendRun(brief,null,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/drafts','POST',body),'Đã thêm bản thảo: '+body.title)){",
    "        request='';local.reset();",
    "      }",
    "    };",
    "  }",
    "",
    "  function draftCard(shelf,brief,d) {",
    "    const block=node(shelf,'article',null,'influence-draft');block.dataset.id=d.id;",
    "    const place=root()+'/'+encodeURIComponent(brief.id)+'/drafts/'+encodeURIComponent(d.id);",
    "    const head=node(block,'h5',d.title+' · '+draftKinds[d.kind]);head.tabIndex=-1;",
    "    /* The digest a check or a mark names is on the page, in full, next to the revision it belongs to. */",
    "    node(block,'p','Phiên bản: '+d.current_revision+' · Mã nội dung (digest): '+d.digest,'influence-draft-digest');",
    "    const now=d.revisions.find(r=>r.state==='current');",
    "    if(now)node(block,'div',now.content,'influence-draft-content');",
    "    if(d.revisions.length>1){",
    "      const versions=node(block,'details',null,'influence-versions');",
    "      node(versions,'summary','Các phiên bản ('+d.revisions.length+')');",
    "      const entries=node(versions,'ol');",
    "      for(const r of d.revisions.slice().reverse()){",
    "        const entry=node(entries,'li','Phiên bản '+r.revision+' · '+states[r.state]+' · bởi '+who(r.author_id)+' lúc '+when(r.created_at));",
    "        if(r!==now)node(entry,'div',r.content,'influence-draft-content');",
    "      }",
    "    }",
    "    /* The check that counts is the newest one made for the revision that is current; its findings name what is not approved. */",
    "    node(block,'p','Kiểm phạm vi: '+(d.scope ? scopes[d.scope] : 'chưa kiểm ở phiên bản hiện tại'),'influence-draft-scope');",
    "    if(d.scope==='outside_scope'){",
    "      const latest=d.checks.find(c=>c.counts), found=node(block,'ul',null,'influence-findings');",
    "      for(const f of latest.findings)node(found,'li',(f.kind==='quote' ? 'Trích dẫn «'+f.text+'»' : 'Số liệu '+f.text)+' không có trong nội dung khách đã duyệt');",
    "    }",
    "    if(d.checks.length){",
    "      const history=node(block,'details',null,'influence-draft-checks');",
    "      node(history,'summary','Lịch sử kiểm ('+d.checks.length+')');",
    "      const entries=node(history,'ol');",
    "      for(const c of d.checks.slice().reverse())node(entries,'li','Lần '+c.seq+' · trên phiên bản '+c.revision+' · '+scopes[c.result]+(c.counts ? ' · còn tính' : ' · không còn tính')+' · bởi '+who(c.by)+' lúc '+when(c.created_at));",
    "    }",
    "    node(block,'p','Đã kiểm: '+(d.checked ? 'phiên bản '+d.current_revision+' bởi '+who(d.checked_by)+' lúc '+when(d.checked_at) : 'chưa đánh dấu ở phiên bản hiện tại'));",
    "    node(block,'p','Lập lúc '+when(d.created_at)+' bởi '+who(d.author_id)+' · sửa lần cuối '+when(d.updated_at),'influence-draft-meta');",
    "    if(mayWrite()){",
    "      const actions=node(block,'div',null,'influence-actions');",
    "      /* A new revision is made from the revision the editor read, named by its number and its digest. */",
    "      const revise=node(actions,'details',null,'influence-draft-revise');",
    "      node(revise,'summary','Lập phiên bản mới');",
    "      const local=node(revise,'form',null,'influence-redraft');",
    "      const content=input(local,'Nội dung mới','textarea');content.maxLength=4000;",
    "      const save=node(local,'button','Lưu phiên bản '+(d.current_revision+1));save.type='submit';",
    "      local.onsubmit=async event=>{",
    "        event.preventDefault();",
    "        if(!local.reportValidity())return;",
    "        await sendRun(brief,d,save,()=>api(place+'/revisions','POST',{base_revision:d.current_revision,digest:d.digest,content:content.value.trim()}),'Đã lưu phiên bản '+(d.current_revision+1)+' của bản thảo: '+d.title);",
    "      };",
    "      const check=node(actions,'button','Kiểm phạm vi');check.type='button';",
    "      check.addEventListener('click',()=>sendRun(brief,d,check,()=>api(place+'/scope-checks','POST',{revision:d.current_revision,digest:d.digest}),'Đã kiểm phạm vi phiên bản '+d.current_revision+' của bản thảo: '+d.title));",
    "      /* The mark is offered only when a check found the revision that is current within scope. */",
    "      if(d.scope==='within_scope' && !d.checked){",
    "        const mark=node(actions,'button','Đánh dấu đã kiểm');mark.type='button';",
    "        mark.addEventListener('click',()=>sendRun(brief,d,mark,()=>api(place+'/checked','PUT',{revision:d.current_revision,digest:d.digest}),'Đã đánh dấu đã kiểm phiên bản '+d.current_revision+' của bản thảo: '+d.title));",
    "      }",
    "    }",
    "  }",
    "",
]
at = [n for n, line in enumerate(lines) if line == "  function scope(t,r,c,u,b) {"]
assert len(at) == 1
lines = lines[:at[0]] + NEW + lines[at[0]:]
text = "\n".join(lines)
for name in ("addDraft", "draftCard", "papers", "influence-redraft"):
    assert name in text, name
js.write_bytes(text.encode("utf-8"))
style = css.read_bytes().decode("utf-8")
assert chr(13) not in style and style.endswith("\n") and "influence-draft" not in style
style += """/* The execution panel holds one block a part; a draft is a card in the one column of its block, its wording kept as written. */
.influence-part{display:grid;grid-template-columns:minmax(0,1fr);gap:.75rem;min-width:0}
.influence-part h3{margin:0;font-size:1rem;overflow-wrap:anywhere}
.influence-drafts{display:grid;grid-template-columns:minmax(0,1fr);gap:.75rem}
.influence-draft{display:grid;grid-template-columns:minmax(0,1fr);gap:.25rem;min-width:0;padding:.75rem;border:1px solid var(--border);border-radius:16px}
.influence-draft p{margin:.25rem 0;overflow-wrap:anywhere}
.influence-draft h5{margin:0;overflow-wrap:anywhere}
.influence-draft li{overflow-wrap:anywhere}
.influence-draft-meta{color:var(--muted,inherit)}
.influence-draft-content{white-space:pre-wrap;overflow-wrap:anywhere;margin:.25rem 0;padding:.5rem .75rem;border-left:3px solid var(--border)}
.influence-findings{margin:.25rem 0;padding-left:1.25rem;overflow-wrap:anywhere}
/* The forms of a draft are grids whose tracks never exceed the room there is; the wording lies across the whole width. */
.influence-draft-add,.influence-redraft{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(14rem,100%),1fr));gap:.5rem;align-items:end;min-width:0;max-width:48rem}
.influence-draft-add label:has(textarea),.influence-redraft label:has(textarea){grid-column:1/-1}
.influence-draft-add textarea,.influence-draft-add select,.influence-redraft textarea{width:100%;min-width:0}
.influence-draft-add button,.influence-redraft button{justify-self:start}
.influence-draft-revise{flex:1 1 30rem;min-width:0}
.influence-draft-revise summary{cursor:pointer;margin-bottom:.5rem;font-weight:600}
"""
css.write_bytes(style.encode("utf-8"))
print("page patched: js", len(lines), "lines; css +19 rules")
