"""Run 102: page part three (agreement lines) inside the execution panel: the panel reads a third list, gets its third block, and an
agreement card shows the revision read, the contract step, the client's approval, and the actions of the signed-in role.
Every change is a counted substitution. Usage: r102_patch_js.py <influence-desk.js> <influence-desk.css>"""
import sys
from pathlib import Path

js, css = Path(sys.argv[1]), Path(sys.argv[2])
text = js.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old[:80])
    text = text.replace(old, new)


sub("outside_scope:'Ngoài phạm vi'};\n",
    "outside_scope:'Ngoài phạm vi'};\n"
    "  const contractStates={drafted:'Đã soạn',sent_outside:'Đã gửi ra ngoài',signed:'Đã ký'}, lineFields=[['consent_form','Mẫu đơn đồng ý',200],['consent_digest','Mã bản đơn đồng ý',64],['fee_amount','Phí',40],['fee_currency','Đơn vị tiền',3],['fee_unit','Đơn vị tính',80]];\n")
sub("  let run=new Map(), papers=new Map(), opened=new Set(), runFocus=null;", "  let run=new Map(), papers=new Map(), deals=new Map(), opened=new Set(), runFocus=null;")
sub("    const found=run.get(brief.id), written=papers.get(brief.id);\n    if(!found || !written){", "    const found=run.get(brief.id), written=papers.get(brief.id), agreed=deals.get(brief.id);\n    if(!found || !written || !agreed){")
sub("    for(const d of written)draftCard(shelf,brief,d);\n  }\n",
    "    for(const d of written)draftCard(shelf,brief,d);\n"
    "    const file=node(body,'section',null,'influence-part');\n"
    "    node(file,'h3','Hồ sơ thỏa thuận');\n"
    "    if(mayWrite())addAgreement(file,brief,found);\n"
    "    const book=node(file,'div',null,'influence-agreements');\n"
    "    if(!agreed.length)node(book,'p','Chưa có dòng thỏa thuận nào.','empty');\n"
    "    for(const a of agreed)agreementCard(book,brief,a,found);\n"
    "  }\n")
sub("      const found=await api(base+'/prospects'), written=await api(base+'/drafts');\n", "      const found=await api(base+'/prospects'), written=await api(base+'/drafts'), agreed=await api(base+'/agreements');\n")
sub("      run.set(brief.id,found);papers.set(brief.id,written);\n", "      run.set(brief.id,found);papers.set(brief.id,written);deals.set(brief.id,agreed);\n")
sub("    run.set(brief.id,null);papers.set(brief.id,null);\n", "    run.set(brief.id,null);papers.set(brief.id,null);deals.set(brief.id,null);\n")
sub("      run.delete(brief.id);papers.delete(brief.id);\n", "      run.delete(brief.id);papers.delete(brief.id);deals.delete(brief.id);\n")
sub("run.clear();papers.clear();opened.clear();runFocus=null;}", "run.clear();papers.clear();deals.clear();opened.clear();runFocus=null;}")
NEW = [
    "  function lineForm(parent, prospects, a) {",
    "    /* The five fields of an agreement line; given a line, the form starts from its current revision, and a new line also names",
    "       the prospect of the brief it stands on. */",
    "    const made={};",
    "    if(prospects)made.prospect=choose(parent,'Ứng viên',prospects.map(p=>[p.id,p.name+' · '+kindsOf[p.kind]]));",
    "    for(const [field,label,limit] of lineFields){",
    "      made[field]=input(parent,label,'text');made[field].maxLength=limit;",
    "      if(a)made[field].value=a.revisions.find(r=>r.state==='current')[field];",
    "    }",
    "    /* The fee is written in digits, and the currency as three capital letters, so both read the same on every market. */",
    "    made.consent_digest.minLength=64;",
    "    made.fee_amount.pattern='[0-9]+([.][0-9]{1,2})?';",
    "    made.fee_currency.pattern='[A-Z]{3}';",
    "    return ()=>{const body={};for(const [field] of lineFields)body[field]=made[field].value.trim();return body;};",
    "  }",
    "",
    "  function addAgreement(parent,brief,found) {",
    "    /* A line stands on a prospect of the brief: without one there is nothing to write a line on. */",
    "    if(!found.length){node(parent,'p','Chưa có ứng viên nào để lập dòng thỏa thuận.','empty');return;}",
    "    const local=node(parent,'form',null,'influence-agreement-add');",
    "    const read=lineForm(local,found), mine=local.querySelector('select');",
    "    const button=node(local,'button','Thêm dòng thỏa thuận');button.type='submit';",
    "    let request='';",
    "    local.oninput=()=>{if(!request)request=crypto.randomUUID();};",
    "    local.onsubmit=async event=>{",
    "      event.preventDefault();",
    "      if(!local.reportValidity())return;",
    "      /* The request key stays until the line is recorded, so sending the same form again does not make a second line. */",
    "      const nameOf=found.find(p=>p.id===mine.value);",
    "      const body={prospect_id:mine.value,request_key:request || crypto.randomUUID(),...read()};",
    "      if(await sendRun(brief,null,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/agreements','POST',body),'Đã thêm dòng thỏa thuận với '+(nameOf ? nameOf.name : 'ứng viên'))){",
    "        request='';local.reset();",
    "      }",
    "    };",
    "  }",
    "",
    "  function agreementCard(book,brief,a,found) {",
    "    const block=node(book,'article',null,'influence-agreement');block.dataset.id=a.id;",
    "    const place=root()+'/'+encodeURIComponent(brief.id)+'/agreements/'+encodeURIComponent(a.id);",
    "    const maker=found.find(p=>p.id===a.prospect_id), name=maker ? maker.name : 'mã '+(a.prospect_id || '').slice(0,8);",
    "    const head=node(block,'h5','Dòng thỏa thuận · '+name);head.tabIndex=-1;",
    "    /* The digest an approval or a revision names is on the page, in full, next to the revision it belongs to. */",
    "    node(block,'p','Phiên bản: '+a.current_revision+' · Mã nội dung (digest): '+a.digest,'influence-agreement-digest');",
    "    const now=a.revisions.find(r=>r.state==='current');",
    "    if(now){",
    "      node(block,'p','Mẫu đơn đồng ý: '+now.consent_form);",
    "      node(block,'p','Mã bản đơn đồng ý (digest): '+now.consent_digest);",
    "      node(block,'p','Phí: '+now.fee_amount+' '+now.fee_currency+' · Đơn vị tính: '+now.fee_unit);",
    "    }",
    "    if(a.revisions.length>1){",
    "      const versions=node(block,'details',null,'influence-versions');",
    "      node(versions,'summary','Các phiên bản ('+a.revisions.length+')');",
    "      const entries=node(versions,'ol');",
    "      for(const r of a.revisions.slice().reverse())node(entries,'li','Phiên bản '+r.revision+' · '+states[r.state]+' · bởi '+who(r.author_id)+' lúc '+when(r.created_at)",
    "                                                        +' · '+r.consent_form+' · '+r.fee_amount+' '+r.fee_currency+' '+r.fee_unit);",
    "    }",
    "    node(block,'p','Hợp đồng: '+contractStates[a.contract],'influence-agreement-contract');",
    "    /* The approval that lets the contract be signed is the one for the revision that is current. */",
    "    node(block,'p','Duyệt của khách: '+(a.approval ? 'Chấp thuận bởi '+who(a.approval.by)+' lúc '+when(a.approval.at)+' (tính cho nội dung hiện tại)' : 'chưa có lần duyệt nào tính cho nội dung hiện tại'));",
    "    if(a.approvals.length){",
    "      const history=node(block,'details',null,'influence-agreement-approvals');",
    "      node(history,'summary','Lịch sử duyệt ('+a.approvals.length+')');",
    "      const entries=node(history,'ol');",
    "      a.approvals.slice().reverse().forEach((x,n)=>node(entries,'li','Lần '+(a.approvals.length-n)+' · trên phiên bản '+x.revision+(x.counts ? ' · còn tính' : ' · không còn tính')+' · bởi '+who(x.by)+' lúc '+when(x.at)));",
    "    }",
    "    node(block,'p','Lập lúc '+when(a.created_at)+' bởi '+who(a.author_id)+' · sửa lần cuối '+when(a.updated_at),'influence-draft-meta');",
    "    if(mayWrite() && a.contract!=='signed'){",
    "      const actions=node(block,'div',null,'influence-actions');",
    "      /* A new revision is made from the revision the editor read, named by its number and its digest. */",
    "      const revise=node(actions,'details',null,'influence-agreement-revise');",
    "      node(revise,'summary','Lập phiên bản mới');",
    "      const local=node(revise,'form',null,'influence-reline');",
    "      const read=lineForm(local,null,a);",
    "      const save=node(local,'button','Lưu phiên bản '+(a.current_revision+1));save.type='submit';",
    "      local.onsubmit=async event=>{",
    "        event.preventDefault();",
    "        if(!local.reportValidity())return;",
    "        await sendRun(brief,a,save,()=>api(place+'/revisions','POST',{...read(),base_revision:a.current_revision,digest:a.digest}),'Đã lưu phiên bản '+(a.current_revision+1)+' của dòng thỏa thuận với '+name);",
    "      };",
    "      /* The contract goes drafted, then sent outside, then signed; signed only after the client approved the current revision. */",
    "      if(a.contract==='drafted'){",
    "        const send=node(actions,'button','Ghi đã gửi hợp đồng');send.type='button';",
    "        send.addEventListener('click',()=>sendRun(brief,a,send,()=>api(place+'/contract','PUT',{contract:'sent_outside',expected_revision:a.current_revision}),'Đã ghi: hợp đồng với '+name+' đã gửi ra ngoài'));",
    "      } else if(a.approval){",
    "        const sign=node(actions,'button','Ghi đã ký');sign.type='button';",
    "        sign.addEventListener('click',()=>sendRun(brief,a,sign,()=>api(place+'/contract','PUT',{contract:'signed',expected_revision:a.current_revision}),'Đã ghi: hợp đồng với '+name+' đã ký'));",
    "      }",
    "    } else if(role==='client_viewer' && a.contract!=='signed' && !a.approval){",
    "      /* The contact approves by the revision and the digest they read, after saying so. */",
    "      const local=node(block,'form',null,'influence-agreement-approve');",
    "      const wrapper=node(local,'label',null), box=node(wrapper,'input');box.type='checkbox';box.required=true;",
    "      node(wrapper,'span','Tôi đã đọc phiên bản '+a.current_revision+' của dòng thỏa thuận với '+name+' như trên');",
    "      const button=node(local,'button','Ghi duyệt');button.type='submit';",
    "      local.onsubmit=async event=>{",
    "        event.preventDefault();",
    "        if(!local.reportValidity())return;",
    "        await sendRun(brief,a,button,()=>api(place+'/approvals','POST',{revision:a.current_revision,digest:a.digest}),'Đã ghi duyệt phiên bản '+a.current_revision+' của dòng thỏa thuận với '+name);",
    "      };",
    "    }",
    "  }",
    "",
]
at = text.index("  function scope(t,r,c,u,b) {")
assert text.count("  function scope(t,r,c,u,b) {") == 1
text = text[:at] + "\n".join(NEW) + "\n" + text[at:]
for name in ("addAgreement", "agreementCard", "deals", "influence-reline", "influence-agreement-approve"):
    assert name in text, name
js.write_bytes(text.encode("utf-8"))
style = css.read_bytes().decode("utf-8")
assert chr(13) not in style and style.endswith("\n") and "influence-agreement" not in style
style += """/* The third block of the execution panel: agreement lines. A line is a card in the one column of its block. */
.influence-agreements{display:grid;grid-template-columns:minmax(0,1fr);gap:.75rem}
.influence-agreement{display:grid;grid-template-columns:minmax(0,1fr);gap:.25rem;min-width:0;padding:.75rem;border:1px solid var(--border);border-radius:16px}
.influence-agreement p{margin:.25rem 0;overflow-wrap:anywhere}
.influence-agreement h5{margin:0;overflow-wrap:anywhere}
.influence-agreement li{overflow-wrap:anywhere}
/* The forms of an agreement line are grids whose tracks never exceed the room there is. */
.influence-agreement-add,.influence-reline{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(14rem,100%),1fr));gap:.5rem;align-items:end;min-width:0;max-width:48rem}
.influence-agreement-add select,.influence-agreement-add input,.influence-reline input{width:100%;min-width:0}
.influence-agreement-add button,.influence-reline button{justify-self:start}
.influence-agreement-revise{flex:1 1 30rem;min-width:0}
.influence-agreement-revise summary{cursor:pointer;margin-bottom:.5rem;font-weight:600}
/* The approval form states what is approved next to the box that confirms it. */
.influence-agreement-approve{display:flex;flex:1 1 20rem;flex-wrap:wrap;gap:.75rem;align-items:center;min-width:0}
.influence-agreement-approve label{flex:1 1 16rem;font-weight:400}
"""
css.write_bytes(style.encode("utf-8"))
print("page patched: js", len(text.split("\n")), "lines; css rules appended")
