"""Run 106: page part five (measured outcomes) of #/influence. Counted substitutions on app/static/influence-desk.js and rules appended to
app/static/influence-desk.css; the line ending of each file is kept. Refuses to write when an anchor is not found exactly as often as
expected, and writes neither file when any anchor fails.
Usage: r106_patch_page.py <influence-desk.js> <influence-desk.css>"""
import sys
from pathlib import Path

js, css = Path(sys.argv[1]), Path(sys.argv[2])


def load(path):
    raw = path.read_bytes()
    return raw.decode("utf-8").replace("\r\n", "\n"), (b"\r\n" if b"\r\n" in raw else b"\n")


def save(path, text, eol):
    path.write_bytes(text.replace("\n", eol.decode()).encode("utf-8"))


text, eol = load(js)
for name in ("marks", "subjectName", "addOutcome", "outcomeCard", "influence-outcome"):
    assert name not in text, name
NEW = r"""  /* Part five (AD-60): the outcomes of the brief. A staff member declares what a post reached, about one prospect or one draft, with
     the source of the figures and its date; a declared outcome is reconciled once with the digest of its receipt. The digest of a
     receipt file chosen here is computed by the browser: the file is not sent, only its digest. The totals are the server's, computed
     when they are read. A declared outcome takes no change on this page yet: withdrawing one comes with the next version of the line. */
  const subjectName=(id,found,written)=>{const p=found.find(p=>p.id===id);if(p)return 'Ứng viên: '+p.name;const d=written.find(d=>d.id===id);return d ? 'Bản thảo: '+d.title : 'mã '+(id || '').slice(0,8);};
  const day=value=>{const [y,m,d]=value.split('-');return d+'/'+m+'/'+y;};
  const amount=value=>new Intl.NumberFormat('vi-VN').format(value);
  const figures=t=>t.count+' kết quả · tiếp cận '+amount(t.reach)+', lượt xem '+amount(t.views)+', tương tác '+amount(t.interactions)+', chia sẻ lại '+amount(t.reposts);

  function addOutcome(parent,brief,found,written) {
    const local=node(parent,'form',null,'influence-outcome-add');
    const about=choose(local,'Về',[...found.map(p=>[p.id,'Ứng viên: '+p.name]),...written.map(d=>[d.id,'Bản thảo: '+d.title])]);
    const address=input(local,'Địa chỉ bài đăng','text');address.maxLength=240;
    const posted=input(local,'Ngày đăng','date');
    const numbers={};
    for(const [field,label] of [['reach','Tiếp cận'],['views','Lượt xem'],['interactions','Tương tác'],['reposts','Chia sẻ lại']]){
      const el=input(local,label,'number');el.min='0';el.max='1000000000000';el.step='1';numbers[field]=el;
    }
    const origin=input(local,'Nguồn số liệu','text');origin.maxLength=160;
    const dated=input(local,'Ngày của nguồn','date');
    const button=node(local,'button','Ghi kết quả đo');button.type='submit';
    node(parent,'p','Nguồn số liệu không được cũ hơn ngày đăng. Một kết quả đã ghi chưa rút lại được ở phiên bản này của trang.','influence-draft-meta');
    let request='';
    local.oninput=()=>{if(!request)request=crypto.randomUUID();};
    local.onsubmit=async event=>{
      event.preventDefault();
      if(!local.reportValidity())return;
      const id=about.value, prospect=found.some(p=>p.id===id);
      const body={post_address:address.value.trim(),posted_on:posted.value,reach:Number(numbers.reach.value),views:Number(numbers.views.value),interactions:Number(numbers.interactions.value),
        reposts:Number(numbers.reposts.value),source:origin.value.trim(),source_date:dated.value,request_key:request || crypto.randomUUID(),[prospect ? 'prospect_id' : 'draft_id']:id};
      /* The request key stays until the outcome is recorded, so sending the same form again does not make a second outcome. */
      if(await sendRun(brief,null,button,()=>api(root()+'/'+encodeURIComponent(brief.id)+'/outcomes','POST',body),'Đã ghi kết quả đo: '+about.options[about.selectedIndex].text)){
        request='';local.reset();
      }
    };
  }

  function outcomeCard(ledger,brief,o,found,written) {
    const block=node(ledger,'article',null,'influence-outcome');block.dataset.id=o.id;block.dataset.status=o.status;
    const place=root()+'/'+encodeURIComponent(brief.id)+'/outcomes/'+encodeURIComponent(o.id), about=subjectName(o.prospect_id || o.draft_id,found,written);
    const head=node(block,'h5',about+' · '+(o.status==='reconciled' ? 'Đã đối soát' : 'Đã khai, chưa đối soát'));head.tabIndex=-1;
    node(block,'p','Bài đăng: '+o.post_address+' · Ngày đăng: '+day(o.posted_on));
    node(block,'p','Tiếp cận: '+amount(o.reach)+' · Lượt xem: '+amount(o.views)+' · Tương tác: '+amount(o.interactions)+' · Chia sẻ lại: '+amount(o.reposts));
    node(block,'p','Nguồn số liệu: '+o.source+' · Ngày của nguồn: '+day(o.source_date));
    if(o.status==='reconciled')node(block,'p','Đối soát lúc '+when(o.reconciled_at)+' bởi '+who(o.reconciled_by)+' · Mã biên lai: '+o.receipt_digest,'influence-draft-digest');
    node(block,'p','Phiên bản: '+o.version+' · Ghi lúc '+when(o.created_at)+' bởi '+who(o.author_id)+' · sửa lần cuối '+when(o.updated_at),'influence-draft-meta');
    if(mayWrite() && o.status==='declared'){
      const actions=node(block,'div',null,'influence-actions');
      /* A declared outcome is reconciled once, from the version the page read, with the digest of its receipt. */
      const proof=node(actions,'details',null,'influence-outcome-reconcile');
      node(proof,'summary','Đối soát bằng biên lai');
      const local=node(proof,'form',null,'influence-reconcile');
      /* The file is read here and gives its digest; where the browser has no such API the digest is written by hand. */
      if(crypto.subtle){
        const wrapper=node(local,'label','Tệp biên lai'), file=node(wrapper,'input');file.type='file';file.required=false;
        file.addEventListener('change',async()=>{
          const picked=file.files[0];if(!picked)return;
          try{const hash=await crypto.subtle.digest('SHA-256',await picked.arrayBuffer());code.value=[...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,'0')).join('');}
          catch(e){notice.textContent='Không đọc được tệp biên lai: '+e.message;}
        });
      }
      const code=input(local,'Mã biên lai','text');code.maxLength=64;code.pattern='[0-9a-fA-F]{64}';code.spellcheck=false;
      const save=node(local,'button','Ghi đã đối soát');save.type='submit';
      local.onsubmit=async event=>{
        event.preventDefault();
        if(!local.reportValidity())return;
        await sendRun(brief,o,save,()=>api(place+'/receipt','PUT',{receipt_digest:code.value.trim().toLowerCase(),expected_version:o.version}),'Đã đối soát kết quả đo: '+about);
      };
    }
  }

"""
GAINS = r"""    const gains=node(body,'section',null,'influence-part');
    node(gains,'h3','Đo lường kết quả');
    node(gains,'p','Tính lúc '+when(tally.summary.computed_at)+' · Đã đối soát: '+figures(tally.summary.reconciled)+' · Đã khai, chưa đối soát: '+figures(tally.summary.declared),'influence-outcome-totals');
    if(mayWrite())addOutcome(gains,brief,found,written);
    const ledger=node(gains,'div',null,'influence-outcomes');
    if(!tally.outcomes.length)node(ledger,'p','Chưa có kết quả đo nào.','empty');
    for(const o of tally.outcomes)outcomeCard(ledger,brief,o,found,written);
"""
SWAPS = [
    ("   record what happened outside on a prospect the client approved at its current content. */",
     "   record what happened outside on a prospect the client approved at its current content.\n"
     "   After the hand-over staff also record what a post reached, with the source of the figures and its date, and reconcile a declared\n"
     "   outcome once with the digest of its receipt; the totals are the server's, computed when they are read. */", 1),
    ("plans=new Map(), opened=new Set(), runFocus=null;", "plans=new Map(), marks=new Map(), opened=new Set(), runFocus=null;", 1),
    ("deals.clear();plans.clear();opened.clear();", "deals.clear();plans.clear();marks.clear();opened.clear();", 1),
    ("agreed=deals.get(brief.id), worked=plans.get(brief.id);", "agreed=deals.get(brief.id), worked=plans.get(brief.id), tally=marks.get(brief.id);", 1),
    ("if(!found || !written || !agreed || !worked){", "if(!found || !written || !agreed || !worked || !tally){", 1),
    ("    for(const t of worked)taskCard(board,brief,t,crew);\n", "    for(const t of worked)taskCard(board,brief,t,crew);\n" + GAINS, 1),
    ("deals.set(brief.id,null);plans.set(brief.id,null);", "deals.set(brief.id,null);plans.set(brief.id,null);marks.set(brief.id,null);", 1),
    ("worked=await api(base+'/tasks')", "worked=await api(base+'/tasks'), measured=await api(base+'/outcomes'), summed=await api(base+'/outcomes/summary')", 1),
    ("deals.set(brief.id,agreed);plans.set(brief.id,worked);", "deals.set(brief.id,agreed);plans.set(brief.id,worked);marks.set(brief.id,{outcomes:measured,summary:summed});", 1),
    ("deals.delete(brief.id);plans.delete(brief.id);", "deals.delete(brief.id);plans.delete(brief.id);marks.delete(brief.id);", 1),
    ("  function scope(t,r,c,u,b) {", NEW + "  function scope(t,r,c,u,b) {", 1),
]
for old, new, count in SWAPS:
    assert text.count(old) == count, (old[:60], text.count(old), count)
    text = text.replace(old, new)
style, seol = load(css)
for name in (".influence-outcomes", ".influence-outcome-add", ".influence-reconcile"):
    assert name not in style, name
RULES = """.influence-outcomes{display:grid;grid-template-columns:minmax(0,1fr);gap:.75rem}
.influence-outcome{display:grid;grid-template-columns:minmax(0,1fr);gap:.25rem;min-width:0;padding:.75rem;border:1px solid var(--border);border-radius:16px}
.influence-outcome p{margin:.25rem 0;overflow-wrap:anywhere}
.influence-outcome h5{margin:0;overflow-wrap:anywhere}
.influence-outcome-totals{margin:0;overflow-wrap:anywhere}
.influence-outcome-add,.influence-reconcile{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(14rem,100%),1fr));gap:.5rem;align-items:end;min-width:0;max-width:48rem}
.influence-outcome-add select,.influence-outcome-add input,.influence-reconcile input{width:100%;min-width:0}
.influence-outcome-add button,.influence-reconcile button{justify-self:start}
.influence-outcome-reconcile{flex:1 1 30rem;min-width:0}
.influence-outcome-reconcile summary{cursor:pointer;margin-bottom:.5rem;font-weight:600}
"""
if not style.endswith("\n"):
    style += "\n"
style += RULES
save(js, text, eol)
save(css, style, seol)
print(f"page patched: {len(SWAPS)} substitutions on the script, {RULES.count(chr(10))} rules appended; EOL script {'CRLF' if eol == bytes([13, 10]) else 'LF'}, style {'CRLF' if seol == bytes([13, 10]) else 'LF'}")
