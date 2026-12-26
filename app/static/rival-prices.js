/* Competitor prices on the sales battlecard. The server converts, compares and decides what still holds; this panel shows it, and offers a
   decision only to the person the server would accept it from. The board is replaced only after a new answer arrived, and text typed in
   the other forms is put back. */
function createRivalPrices(api) {
  const by=id=>document.getElementById(id), panel=by('rival-prices'), selector=by('rival-campaign'), status=by('rival-status'), board=by('rival-board');
  const units={piece:'cái',box:'hộp','m²':'m²',tonne:'tấn',kg:'kg',service:'gói dịch vụ',machine:'máy',visit:'lượt',participant:'người tham dự',
    subscription_month:'tháng thuê bao',subscription_year:'năm thuê bao'};
  const currencies=['VND','USD','EUR','JPY','GBP','AUD','CAD','SGD','THB'], taxes={included:'đã gồm thuế',excluded:'chưa gồm thuế',unknown:'chưa rõ thuế'};
  const states={none:'Chưa so giá',awaiting_approval:'Chờ duyệt',approved:'Đang hiệu lực',outdated:'Hết hiệu lực'};
  const why={quote_changed:'báo giá đã đổi',factor_changed:'hệ số quy đổi đã đổi'};
  const fixed=new Set(['subscription_year>subscription_month','subscription_month>subscription_year','tonne>kg','kg>tonne']), packs=new Set(['box','service']);
  const needs=(from,to)=>from===to?packs.has(from):!fixed.has(from+'>'+to); // two boxes may hold different amounts
  const refusals=[['No approved factor','Có báo giá khác đơn vị mà chưa có hệ số quy đổi được duyệt. Đề xuất hệ số ở phần Báo giá đối thủ rồi nhờ người khác duyệt.'],
    ['Another currency','Báo giá khác loại tiền với giá của mình. Hệ thống không tự đặt tỷ giá nên không so được.'],
    ['State the tax','Báo giá chưa rõ thuế. Sửa báo giá: ghi đã gồm hay chưa gồm thuế, và thuế suất nếu khác cách ghi của mình.'],
    ['Open tax','Giá đã duyệt của mình chưa ghi rõ thuế, nên không so được với báo giá có cách ghi thuế khác. Cần duyệt lại giá của mình kèm cách tính thuế.'],
    ['The quote has changed','Báo giá vừa được sửa. Tải lại để đọc bản mới.'],['The quote is dated in the future','Ngày xem giá không được ở tương lai.'],
    ['This conversion is fixed','Hai đơn vị này có hệ số cố định, không cần đề xuất.'],['Another approver','Cần một người duyệt khác.'],
    ['Approve the newest','Bản này đã được thay hoặc đã duyệt. Tải lại để đọc bản mới nhất.'],['The price comparison no longer holds','Lần so giá này không còn đúng. Hãy quy đổi và so lại.'],
    ['Choose one approved price','Chọn một giá của mình để so.'],['The approved brief holds no such price','Brief đã duyệt của thẻ này không có giá.'],
    ['Knowledge dependencies changed','Dữ liệu nguồn của thẻ đã đổi. Cần duyệt brief mới và lập thẻ mới.'],['Revision lacks current approved authority','Giá của mình không còn được duyệt. Cần duyệt lại nguồn.']];
  let tenant='', role='', actor='', campaigns=[], epoch=0;
  const unit=value=>units[value]||value, plain=value=>String(value).replace('.',','), day=value=>value.split('-').reverse().join('/');
  const digits=currency=>currency==='VND'||currency==='JPY'?0:2;
  const money=(minor,currency)=>new Intl.NumberFormat('vi-VN',{style:'currency',currency,minimumFractionDigits:digits(currency),maximumFractionDigits:digits(currency)}).format(minor/10**digits(currency));
  const taxed=p=>taxes[p.tax]+(p.tax_percent!=null?' ('+plain(p.tax_percent)+'%)':'');
  const offer=p=>money(p.amount_minor,p.currency)+' / '+plain(p.basis_quantity)+' '+unit(p.unit)+', '+taxed(p);
  const ratio=(f,from,to)=>plain(f.quote_quantity)+' '+unit(from)+(from===to?' của họ':'')+' = '+plain(f.our_quantity)+' '+unit(to)+(from===to?' của mình':'');
  const say=text=>refusals.find(([start])=>String(text).startsWith(start))?.[1]||text;
  function add(parent,tag,text,cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;parent.append(e);return e;}
  function fold(parent,title){const box=add(parent,'details');add(box,'summary',title);return box;}
  function field(form,title,type,value='',required=true){const e=add(add(form,'label',title),'input');e.type=type;e.value=value;e.defaultValue=value;e.required=required;return e;}
  function pick(form,title,items,value){const e=add(add(form,'label',title),'select');e.setAttribute('aria-label',title);for(const [id,name] of items)e.add(new Option(name,id,id===value,id===value));return e;}
  // A count of the smallest unit of the currency. «240.000» is a Vietnamese thousand; anything ambiguous is refused, not guessed.
  function minor(text,currency) {
    const places=digits(currency), raw=text.trim();
    const whole=/^\d{1,3}(?:[. ]\d{3})+$/.test(raw)&&!places?raw.replace(/[. ]/g,''):raw, parts=/^(\d{1,13})(?:[.,](\d{1,2}))?$/.exec(whole);
    if(!parts||(parts[2]&&!places))throw Error(places?'Nhập giá không có dấu phân cách hàng nghìn, ví dụ 1500,50.':'Nhập giá bằng số nguyên, ví dụ 240000.');
    return Number(parts[1]+(places?(parts[2]||'').padEnd(2,'0'):''));
  }
  // A quantity as typed with a comma or a point. A number field drops the comma of «1,44» in a browser of another language and keeps 144.
  function decimal(title,text,places) {
    const raw=text.trim();
    if(/^[1-9]\d{0,2}\.\d{3}$/.test(raw)||!new RegExp('^\\d{1,9}([.,]\\d{1,'+places+'})?$').test(raw))
      throw Error(title+': nhập số, dùng dấu phẩy cho phần lẻ (tối đa '+places+' chữ số) và không tách hàng nghìn, ví dụ 1,44.');
    return raw.replace(',','.');
  }
  const route=()=>'/api/tenants/'+encodeURIComponent(tenant)+'/campaigns/'+encodeURIComponent(selector.value)+'/engine';
  // `host` is a form or the parent of a lone button. The key of a request survives a lost answer; other values are a new request.
  function command(host,title,build) {
    const form=host.tagName==='FORM', at=route(), button=add(host,'button',title);let key, sent;
    button.type=form?'submit':'button';
    host.addEventListener(form?'submit':'click',async event=>{
      if(!form&&event.target!==button)return;
      event.preventDefault();if(button.disabled||!host.isConnected)return;
      host.querySelector(':scope > .engine-error')?.remove();
      try {
        const [path,payload]=build(), next=JSON.stringify([path,payload]);
        if(next!==sent){key=crypto.randomUUID();sent=next;}
        button.disabled=true;status.textContent='Đang ghi nhận…';
        await api(at+path,'POST',{key,...payload});
        if(at===route())await load(form?host.dataset.form:null,'Đã lưu.');
      } catch(error) {
        if(at!==route())return;
        status.textContent=say(error.message);
        const note=add(host,'small',status.textContent,'engine-error');button.after(note);note.scrollIntoView({block:'nearest'});
      } finally {button.disabled=false;}
    });
    return button;
  }
  function formIn(box,name){const form=add(box,'form');form.dataset.form=name;return form;}
  const inputs=form=>[...form.querySelectorAll('input,select,textarea')];
  const read=e=>e.type==='checkbox'?e.checked:e.value, first=e=>e.type==='checkbox'?e.defaultChecked:e.options?[...e.options].find(o=>o.defaultSelected)?.value??e.options[0]?.value:e.defaultValue;
  function typed(except) {
    return new Map([...board.querySelectorAll('form')].filter(f=>f.dataset.form!==except&&inputs(f).some(e=>read(e)!==first(e))).map(f=>[f.dataset.form,inputs(f).map(read)]));
  }
  function restore(kept) {
    for(const form of board.querySelectorAll('form')) {
      const values=kept.get(form.dataset.form), all=inputs(form);
      if(!values||values.length!==all.length)continue;
      all.forEach((e,i)=>{if(e.type==='checkbox')e.checked=values[i];else e.value=values[i];});
      for(let box=form.closest('details');box;box=box.parentElement.closest('details'))box.open=true;
    }
  }
  function quoteForm(box,name,path,old) {
    const form=formIn(box,name), places=old&&digits(old.currency);
    const text=old?(places?String(old.amount_minor).padStart(3,'0').replace(/(\d\d)$/,',$1'):String(old.amount_minor)):'';
    const rival=field(form,'Đối thủ','text',old?.competitor), product=field(form,'Sản phẩm và quy cách của họ','text',old?.product);
    const source=field(form,'Nguồn (đường dẫn hoặc tên tài liệu)','text',old?.source), seen=field(form,'Ngày xem giá','date',old?.observed_on);
    const price=field(form,'Giá','text',text), currency=pick(form,'Loại tiền',currencies.map(c=>[c,c]),old?.currency||'VND');
    const basis=field(form,'Giá này cho bao nhiêu đơn vị','text',plain(old?.basis_quantity||'1')), one=pick(form,'Đơn vị',Object.entries(units),old?.unit||'piece');
    const tax=pick(form,'Thuế trong giá',[['included','Đã gồm thuế'],['excluded','Chưa gồm thuế'],['unknown','Chưa rõ']],old?.tax||'unknown');
    const rate=field(form,'Thuế suất (%), nếu biết','text',plain(old?.tax_percent??''),false), terms=field(form,'Điều kiện kèm theo, nếu có','text',old?.conditions??'',false);
    price.inputMode=basis.inputMode=rate.inputMode='decimal';
    rival.maxLength=product.maxLength=terms.maxLength=160;source.maxLength=600;
    command(form,old?'Lưu bản sửa':'Lưu báo giá',()=>{
      const percent=rate.value.trim()?decimal('Thuế suất',rate.value,2):null;
      if(percent!==null&&tax.value==='unknown')throw Error('Đã có thuế suất thì chọn giá đã gồm hay chưa gồm thuế.');
      return [path,{competitor:rival.value,product:product.value,source:source.value,observed_on:seen.value,amount_minor:minor(price.value,currency.value),
      currency:currency.value,unit:one.value,basis_quantity:decimal('Số đơn vị',basis.value,3),tax:tax.value,tax_percent:percent,conditions:terms.value||null,...(old?{expected_digest:old.digest}:{})}];
    });
  }
  function drawQuote(parent,quote,wanted,decide) {
    const box=add(parent,'article',null,'rival-item');
    add(box,'strong',quote.competitor+' · '+quote.product);add(box,'p',offer(quote));
    add(box,'small','Nguồn: '+quote.source+' · xem ngày '+day(quote.observed_on)+(quote.conditions?' · '+quote.conditions:''));
    for(const to of wanted.filter(to=>needs(quote.unit,to))) {
      const made=quote.factors.filter(f=>f.to_unit===to), held=made.filter(f=>f.approved_by).at(-1), open=made.at(-1);
      add(box,'p',held?'Hệ số đang dùng: '+ratio(held,quote.unit,to)+' ('+held.basis+')':'Chưa có hệ số được duyệt từ '+unit(quote.unit)+' sang '+unit(to)+'.');
      if(open&&!open.approved_by) {
        const wait=add(box,'div');add(wait,'p','Hệ số chờ duyệt: '+ratio(open,quote.unit,to)+' ('+open.basis+')');
        if(decide&&open.author!==actor)command(wait,'Duyệt hệ số',()=>['/gtm/rival-factors/'+open.id+'/approve',{expected_digest:open.digest}]);
        else add(wait,'small','Cần một người duyệt khác.');
      }
      if(!decide)continue;
      const form=formIn(fold(box,'Đề xuất hệ số sang '+unit(to)),'factor:'+quote.id+':'+to);
      const theirs=field(form,'Số '+unit(quote.unit)+' của họ','text','1'), ours=field(form,'Bằng bao nhiêu '+unit(to)+(to===quote.unit?' của mình':''),'text'), basis=field(form,'Căn cứ (nhãn, tài liệu, phép đo)','text');
      theirs.inputMode=ours.inputMode='decimal';basis.maxLength=160;
      command(form,'Gửi hệ số chờ duyệt',()=>['/gtm/rival-quotes/'+quote.id+'/factors',{expected_digest:quote.digest,to_unit:to,quote_quantity:decimal('Số lượng của họ',theirs.value,3),our_quantity:decimal('Số lượng của mình',ours.value,3),basis:basis.value}]);
    }
    if(decide)quoteForm(fold(box,'Sửa báo giá'),'quote:'+quote.id,'/gtm/rival-quotes/'+quote.id+'/revisions',quote);
  }
  function drawLine(parent,line,ours) {
    const row=add(parent,'article',null,'rival-item'), quote=line.quote, own=ours.price;
    const gap=money(Math.abs(line.difference_minor),own.currency)+(line.percent?' ('+plain(line.percent.replace('-',''))+'%)':'');
    add(row,'strong',quote.competitor+' · '+quote.product+': '+offer({...own,amount_minor:line.normalised_minor,tax_percent:null}));
    add(row,'p',line.verdict==='equal'?'Bằng giá của mình.':line.difference_minor===0?'Gần như bằng giá của mình.':(line.verdict==='lower'?'Thấp hơn':'Cao hơn')+' giá của mình '+gap+'.');
    const factor=line.factor.kind==='same_unit'?'cùng đơn vị':ratio(line.factor,quote.unit,own.unit)+(line.factor.basis?' ('+line.factor.basis+')':' (theo định nghĩa)');
    add(row,'small','Báo giá gốc: '+offer(quote)+' · quy đổi: '+factor+' · nguồn: '+quote.source+' · xem ngày '+day(quote.observed_on)+(quote.conditions?' · '+quote.conditions:''));
    if(line.aged)add(row,'p','Báo giá đã '+line.age_days+' ngày, cũ hơn mức bạn chọn. Nên xem lại giá.','rival-warning');
  }
  function drawCard(parent,card,quotes,decide) {
    const box=add(parent,'section',null,'engine-card'), prices=card.prices, now=prices.comparison;
    add(box,'h4',card.product+' · '+card.audience);add(box,'span',states[prices.status],'state-chip');
    if(card.chosen_text)add(box,'p',card.chosen_text);
    if(now) {
      if(prices.status==='outdated') {
        add(box,'p','Lần so giá và lượt duyệt này không còn hiệu lực: '+[...prices.reasons.map(r=>r.competitor+' ('+why[r.reason]+')'),...(prices.our_price==='withdrawn'?['giá của mình không còn được duyệt']:[])].join(', ')+'.','rival-warning');
      }
      if(prices.our_price==='unchecked')add(box,'p','Tài khoản này không đọc được nguồn giá của mình, nên chưa kiểm được giá đó còn được duyệt hay không.');
      add(box,'p','Giá của mình: '+offer(now.ours.price)+(now.ours.price.conditions.length?' · '+now.ours.price.conditions.join(' · '):''));
      for(const line of now.lines)drawLine(box,line,now.ours);
      if(prices.status==='awaiting_approval'&&decide) {
        if([now.author,card.author].includes(actor))add(box,'p','Cần một người duyệt khác: không phải người lập thẻ hay người so giá.');
        else command(add(box,'div'),'Duyệt thẻ với bảng giá này',()=>['/gtm/battlecards/'+card.id+'/approve',{card_digest:card.digest,comparison:now.id,comparison_digest:now.digest}]);
      }
    } else for(const own of card.our_prices)add(box,'p','Giá của mình: '+offer(own.price));
    if(!decide)return;
    if(!card.our_prices.length){add(box,'p','Brief đã duyệt của thẻ này không có giá để so.');return;}
    if(!quotes.length){add(box,'p','Thêm báo giá đối thủ ở phần bên dưới để so.');return;}
    const form=formIn(fold(box,now?'Quy đổi và so lại':'Quy đổi và so giá'),'prices:'+card.id), used=new Set(now?.lines.map(l=>l.quote.id));
    const marks=quotes.map(quote=>{const label=add(form,'label',null,'rival-check'), check=add(label,'input');check.type='checkbox';check.checked=check.defaultChecked=used.has(quote.id);
      add(label,'span',quote.competitor+' · '+offer(quote));return check;});
    const own=card.our_prices.length>1?pick(form,'Giá của mình',card.our_prices.map(p=>[p.fact,offer(p.price)]),now?.ours.fact):null;
    const age=field(form,'Báo giá quá bao nhiêu ngày thì coi là cũ','number',String(now?.max_age_days||90));age.min='1';age.max='730';age.step='1';
    command(form,'Quy đổi và so giá',()=>{
      const chosen=quotes.filter((_,i)=>marks[i].checked);
      if(!chosen.length||chosen.length>12)throw Error('Chọn từ 1 đến 12 báo giá.');
      return ['/gtm/battlecards/'+card.id+'/prices',{card_digest:card.digest,quotes:chosen.map(q=>({quote:q.id,digest:q.digest})),max_age_days:age.valueAsNumber,...(own?{fact:own.value}:{})}];
    });
  }
  function drawDrafts(parent,drafts,choices) {
    const box=add(parent,'section',null,'engine-card'), name=d=>d.text.slice(0,80);
    add(box,'h4','Lập thẻ bán hàng');add(box,'p','Thẻ chọn giữa hai câu định vị đã duyệt của cùng một brief.');
    for(const draft of drafts.filter(d=>d.status!=='approved')) {
      const row=add(box,'div',null,'rival-item');add(row,'p',draft.text);
      if(draft.author===actor)add(row,'small','Chờ một người khác duyệt.');
      else command(row,'Duyệt câu định vị',()=>['/gtm/positionings/'+draft.id+'/approve',{expected_digest:draft.digest}]);
    }
    if(choices.length) {
      const form=formIn(fold(box,'Viết câu định vị'),'draft'), brief=pick(form,'Brief đã duyệt',choices.map(c=>[c.id,c.product+' · '+c.audience+' · '+c.workflow.split('/')[0]]));
      const text=add(add(form,'label','Câu định vị'),'textarea');text.required=true;text.maxLength=600;
      command(form,'Gửi câu định vị',()=>['/gtm/positionings',{manifest_id:brief.value,text:text.value}]);
    } else add(box,'p','Chưa có brief nào được duyệt cho chiến dịch này.');
    const ready=drafts.filter(d=>d.status==='approved');
    if(ready.length<2)return;
    const form=formIn(fold(box,'Lập thẻ từ hai câu đã duyệt'),'card'), items=ready.map(d=>[d.id,name(d)]);
    const left=pick(form,'Câu thứ nhất',items,items[0][0]), right=pick(form,'Câu thứ hai',items,items[1][0]), digest=e=>ready.find(d=>d.id===e.value).digest;
    command(form,'Lập thẻ',()=>['/gtm/battlecards',{left:left.value,right:right.value,left_digest:digest(left),right_digest:digest(right)}]);
  }
  function draw(desk,drafts,choices) {
    const decide=desk.can_decide, cards=[...desk.cards].reverse(), grid=document.createElement('div');grid.className='engine-grid';
    if(!cards.length)add(add(grid,'section',null,'engine-card'),'p','Chiến dịch này chưa có thẻ bán hàng.');
    for(const card of cards)drawCard(grid,card,desk.quotes,decide);
    const list=add(grid,'section',null,'engine-card'), wanted=[...new Set(cards.flatMap(c=>c.our_prices.map(p=>p.price.unit)))];
    add(list,'h4','Báo giá đối thủ');
    if(!desk.quotes.length)add(list,'p','Chưa có báo giá nào.');
    for(const quote of desk.quotes)drawQuote(list,quote,wanted,decide);
    if(decide){quoteForm(fold(list,'Thêm báo giá'),'quote:new','/gtm/rival-quotes');drawDrafts(grid,drafts,choices);}
    board.replaceChildren(grid);
  }
  async function load(saved=null,done='') {
    if(!selector.value){epoch++;board.replaceChildren();board.style.minHeight=status.textContent='';return;}
    const mine=++epoch, at=route(), get=path=>api(at+path,'GET',null,false);
    status.textContent=done?done+' Đang đọc lại…':'Đang đọc báo giá…';panel.setAttribute('aria-busy','true');
    try {
      const desk=await get('/gtm/rival-prices');
      const [drafts,planner]=desk.can_decide?await Promise.all([get('/gtm/positionings'),get('/planner')]):[[],{choices:[]}];
      if(mine!==epoch)return;
      const kept=typed(saved);draw(desk,drafts,planner.choices);restore(kept);status.textContent=done;
      if(done){status.tabIndex=-1;status.focus({preventScroll:true});}
    } catch(error) {
      if(mine!==epoch)return;
      status.textContent=(done?done+' ':'')+'Chưa đọc lại được: '+say(error.message)+' ';
      add(status,'button','Thử tải lại').onclick=()=>load(saved);
    } finally {if(mine===epoch){panel.removeAttribute('aria-busy');board.style.minHeight='';}}
  }
  selector.addEventListener('change',()=>{board.style.minHeight=board.offsetHeight+'px';board.replaceChildren();load();}); // what stands below stays in place
  by('rival-again').onclick=()=>load();
  function scope(nextTenant,nextRole,rows,userId) {
    const same=nextTenant===tenant&&nextRole===role&&userId===actor, held=selector.value;
    tenant=nextTenant;role=nextRole;actor=userId;campaigns=rows;panel.hidden=!rows.length;
    selector.replaceChildren(new Option('Chọn chiến dịch',''),...campaigns.map(c=>new Option(c.name,c.id)));
    if(same&&rows.some(c=>c.id===held))selector.value=held;
    else{epoch++;board.replaceChildren();board.style.minHeight=status.textContent='';panel.removeAttribute('aria-busy');}
  }
  return {scope};
}
