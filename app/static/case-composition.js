/* What one case holds, inside the catalog form of a product or variant: the total of pieces and the pieces of each SKU. A figure left
   empty stays "not stated" and becomes a question for Catalog. The server checks the same rules again. */
function createCaseComposition(form, record, {el, button, search, read, states}) {
  const block=el('fieldset'), rows=el('div'), sum=el('p'), lines=[], held=record?.data.composition;
  block.className='catalog-kpi-definition catalog-case';
  block.append(el('legend','Quy cách thùng'),el('p','Chỉ điền khi mã này là một thùng hoặc một bộ. Để trống tổng số cái và danh sách nếu không phải.'));
  const input=(parent,title,type)=>{const label=el('label',title), node=el('input');node.type=type;label.append(node);parent.append(label);return node;};
  const count=node=>{node.min='1';node.max='1000000';node.step='1';node.inputMode='numeric';return node;};
  const total=count(input(block,'Tổng số cái trong thùng','number'));
  total.name='case_total';total.value=held?.total_units??'';
  sum.setAttribute('aria-live','polite');  // the pane has one status line already
  const stated=()=>lines.reduce((n,line)=>n+(line.units.value?line.units.valueAsNumber:0),0);
  const blank=()=>lines.filter(line=>!line.units.value).length;
  const describe=row=>[row.label,row.code||row.sku,row.state==='approved'?'':states[row.state]].filter(Boolean).join(' · ');
  function tell() {
    total.setCustomValidity('');
    sum.textContent=lines.length?'Đã nêu '+stated()+(total.value?' trên '+total.value:'')+' cái'+(blank()?', '+blank()+' mã chưa rõ số.':'.'):'Chưa có mã hàng nào trong thùng.';
  }
  function add(ref,units,row) {
    const line={ref}, box=el('div');
    box.className='catalog-case-line';
    const name=el('span'), field=el('label');
    line.units=count(el('input'));line.units.type='number';line.units.value=units??'';line.units.placeholder='chưa rõ';
    field.append(name,line.units);
    const drop=button('Bỏ',()=>{lines.splice(lines.indexOf(line),1);box.remove();tell();finder.focus();});
    line.show=found=>{line.subject=found?.subject;const text=found?describe(found):'Mã hàng bạn không có quyền đọc';
      name.textContent=text+' · số cái';drop.setAttribute('aria-label','Bỏ '+text);};
    if(row)line.show(row);else name.textContent='Đang tải tên mã hàng…';
    line.units.addEventListener('input',tell);
    box.append(field,drop);rows.append(box);lines.push(line);
    return line;
  }
  const picker=el('div'), finder=input(picker,'Tìm mã hàng để thêm','search'), wrap=el('label','Mã hàng'), choice=el('select');
  picker.className='catalog-case-line';choice.name='case_sku';wrap.append(choice);
  let found=[], call=0;
  async function look() {
    const seq=++call, all=await search(finder.value);
    if(seq!==call || !choice.isConnected)return;
    found=all.filter(row=>row.subject!==record?.subject);
    choice.replaceChildren(...found.map((row,i)=>new Option(describe(row),String(i))));
    if(!found.length)choice.add(new Option('Không có mã phù hợp',''));
  }
  picker.append(wrap,button('Thêm vào thùng',()=>{
    const row=found[Number(choice.value)];
    if(!choice.value || !row)return;
    // One SKU takes one line: adding it again moves the line to its current revision and keeps the figure.
    let line=lines.find(item=>item.subject===row.subject);
    if(line){line.ref={[row.kind]:row.id};line.show(row);}
    else line=add({[row.kind]:row.id},null,row);
    tell();line.units.focus();
  }));
  finder.addEventListener('input',()=>look().catch(()=>{}));
  // Enter in the search box looks; it must not save the form.
  finder.addEventListener('keydown',event=>{if(event.key==='Enter')event.preventDefault();});
  total.addEventListener('input',tell);
  block.append(rows,picker,sum);form.append(block);
  const loads=(held?.lines||[]).map(part=>{
    const kind=part.product?'product':'variant', line=add({[kind]:part[kind]},part.units);
    return read(part[kind]).then(line.show);
  });
  tell();
  function value() {
    const size=total.valueAsNumber, known=stated();
    const wrong=!total.value?(lines.length?'Nhập tổng số cái trong thùng.':''):
      known+blank()>size || (lines.length && !blank() && known!==size)?'Số cái của từng mã cộng lại là '+known+', chưa khớp tổng '+size+' cái.':'';
    total.setCustomValidity(wrong);
    if(wrong){total.reportValidity();return undefined;}
    return total.value?{total_units:size,lines:lines.map(line=>({...line.ref,units:line.units.value?line.units.valueAsNumber:null}))}:null;
  }
  return {value,ready:Promise.all([look(),...loads])};
}
