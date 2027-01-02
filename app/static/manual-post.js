/* «Đăng tay» inside an open card of the post board (D5): take exactly the approved text, post it by hand, paste the link.
   The server says who may do it and what is known; a link is the word of the person who posted, and nobody here opens it.
   What was pasted stays while the approved text stays the same. Every text is written with textContent. */
function createManualPost(api) {
  const CHIPS={upcoming:'Chưa tới giờ',due:'Tới giờ đăng',unconfirmed:'Chưa xác nhận',posted:'Đã đăng, theo lời khai'};
  const said=[['not the approved text','Bài đã đổi hoặc không còn lên giờ, nên không lấy bản cũ để đăng được. Bài cần được duyệt và lên giờ lại.'],
    ['held by the checks','Bài đang bị giữ. Xem «Kiểm trước khi đăng» để biết chỗ cần sửa.'],
    ['Only the person in charge','Chỉ người làm bài này hoặc quản trị viên làm được việc này.'],
    ['no address of a post','Liên kết không phải địa chỉ của một bài trên kênh này. Hãy chép lại từ trình duyệt.'],
    ['has this link already','Liên kết này đã có trong sổ nên không ghi thêm. Xem ở Bài đã đăng.'],['already joined','Bài này đã có liên kết rồi.'],
    ['of the future','Giờ đăng ở tương lai. Chỉ ghi khi bài đã lên.'],
    ['approved after','Giờ này sớm hơn lúc bài được duyệt. Hãy xem lại giờ đăng.']];
  const problem=e=>said.find(([part])=>e.message.includes(part))?.[1] || ([401,403,404].includes(e.status) ? 'Không làm được: bài không còn hoặc bạn không có quyền này.' : 'Không làm được: '+e.message);
  const add=(parent,tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;parent.append(n);return n;};
  const button=(parent,text,cls,act)=>{const b=add(parent,'button',text,cls);b.type=act ? 'button' : 'submit';if(act)b.onclick=()=>act(b);return b;};
  const field=(parent,label,tag,extra)=>Object.assign(add(add(parent,'label',label),tag),extra || {});
  const at=value=>value.slice(11,16)+' '+value.slice(8,10)+'/'+value.slice(5,7); // the offset of Vietnam is in the characters
  const stamp=value=>new Date(value).toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'});
  let turn=0;

  /* `place` is the address of the card, `changed` reads the board again after a link was written or the text turned out to be another one. */
  async function show(box,place,changed) {
    const mine=++turn;
    let view=null, wrong='';
    try {
      [view]=await Promise.all([api(place+'/manual-post'),amcStaff.ready()]);
    } catch(e){wrong=problem(e);}
    if(mine!==turn || !box.isConnected)return;
    if(!box.firstChild){add(box,'div',null,'post-manual-now');add(box,'div',null,'post-manual-do');add(box,'p',null,'post-manual-notice').setAttribute('role','status');}
    const [now,todo,notice]=box.children, open=view && view.yours && ['upcoming','due','unconfirmed'].includes(view.state) ? view.digest : '';
    const held=now.contains(document.activeElement) || todo.dataset.digest!==open && todo.contains(document.activeElement);
    now.replaceChildren();
    box.hidden=!wrong && !view.state;
    if(view?.state)draw(now,view);
    if(wrong){notice.textContent=wrong;return;} // what was pasted stays
    if(todo.dataset.digest!==open){todo.replaceChildren();todo.dataset.digest=open;notice.textContent='';if(open)steps(todo,notice,place,open,changed);}
    if(held)(now.querySelector('h4') || box.parentElement.querySelector('h3')).focus();
  }
  function draw(box,view) {
    const e=view.entry, head=add(box,'div',null,'post-check-head');
    add(head,'h4','Đăng tay').tabIndex=-1;
    const chip=add(head,'span',CHIPS[view.state],'state-chip');
    if(['due','unconfirmed'].includes(view.state))chip.dataset.tone='attention';
    if(e){
      add(box,'p',amcStaff.author(e.by)+' ghi liên kết này lúc '+stamp(e.at)+', giờ đăng '+at(e.posted_at)+'.');
      const link=Object.assign(add(box,'a',e.link),{href:e.link,target:'_blank',rel:'noopener noreferrer'});
      link.setAttribute('aria-label','Mở bài trong thẻ mới: '+e.link);
      add(box,'p',e.digest ? 'Ghi kèm bản được duyệt, mã '+e.digest.slice(0,8)+'.' : 'Không ghi kèm bản được duyệt.');
      add(box,'p','Đây là lời khai của người đăng. AMC không mở liên kết nên không biết bài đang công khai hay riêng tư.');
      return;
    }
    add(box,'p',view.state==='unconfirmed' ? 'Đã qua giờ hẹn '+at(view.publish_at)+' mà chưa có liên kết, nên chưa biết bài đã lên hay chưa.' : 'Hẹn đăng '+at(view.publish_at)+'.');
    if(!view.yours)add(box,'p',(view.person_id ? 'Người đăng: '+amcStaff.name(view.person_id)+'. Chỉ người này' : 'Chưa giao ai đăng. Chỉ người được giao')+' hoặc quản trị viên lấy bản đăng và ghi liên kết.');
  }
  function steps(box,notice,place,digest,changed) {
    const refused=async e=>{
      notice.textContent=problem(e);
      if(['not the approved text','already joined'].some(part=>e.message.includes(part)))await changed(problem(e)); // the card is another one by now
    };
    add(box,'p','1. Lấy đúng bản đã duyệt rồi tự đăng lên kênh.');
    const take=add(box,'div',null,'posted-actions'), shown=add(box,'div');
    const text=async(control,use)=>{
      control.disabled=true;shown.replaceChildren();notice.textContent='';
      try {await use(await api(place+'/manual-post/text?digest='+digest));}
      catch(e){await refused(e);}
      finally {control.disabled=false;}
    };
    button(take,'Chép chữ đã duyệt','secondary',control=>text(control,async got=>{
      try {await navigator.clipboard.writeText(got.text);notice.textContent='Đã chép đúng bản được duyệt.';}
      catch {
        const el=field(shown,'Chữ đã duyệt','textarea',{rows:8,readOnly:true,value:got.text});
        el.focus();el.select();notice.textContent='Trình duyệt không cho chép. Chữ đã được chọn sẵn, bấm Ctrl+C.';
      }
    }));
    button(take,'Tải tệp chữ','secondary',control=>text(control,got=>{
      const link=document.createElement('a');
      link.href=URL.createObjectURL(new Blob([got.text],{type:'text/plain;charset=utf-8'}));link.download='bai-da-duyet-'+digest.slice(0,8)+'.txt';link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),1000);notice.textContent='Đã tải đúng bản được duyệt.';
    }));
    add(box,'p','2. Đăng xong thì dán liên kết. Đây là lời khai của bạn: AMC chỉ xem địa chỉ có đúng kênh, không mở liên kết.');
    const form=add(box,'form',null,'posted-actions');
    const link=field(form,'Liên kết bài vừa đăng','input',{required:true,maxLength:1000,inputMode:'url',autocomplete:'off',placeholder:'https://'});
    const when=field(form,'Giờ đã đăng (giờ Việt Nam)','input',{type:'datetime-local',required:true,min:'2000-01-01T00:00',max:'2099-12-31T23:59'});
    const save=button(form,'Ghi liên kết');
    let request='';
    form.oninput=()=>{request='';};
    form.onsubmit=async event=>{
      event.preventDefault();
      request=request || crypto.randomUUID();save.disabled=true;notice.textContent='';
      try {
        await api(place+'/manual-post','POST',{key:request,digest,link:link.value.trim(),posted_at:when.value+':00+07:00'});
        form.reset(); // nothing half-typed stays, so leaving the card asks nothing
        box.parentElement.querySelector('h4').focus();
        await changed('Đã ghi liên kết.');
      } catch(e) {if(e.status)request='';await refused(e);}
      save.disabled=false;
    };
    add(box,'p','Không đăng nữa thì chuyển thẻ sang «Bỏ».');
  }
  return {show};
}
