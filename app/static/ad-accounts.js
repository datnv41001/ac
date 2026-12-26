/* The ad accounts of a customer on the campaign screen: the list two people keep, and the account each paid action pays from. */
const adPlatforms=[['google_ads','Google Ads'],['meta_ads','Meta Ads'],['tiktok_ads','TikTok Ads'],['zalo_ads','Zalo Ads']];
const adZones=[['Asia/Ho_Chi_Minh','Việt Nam'],['Asia/Bangkok','Thái Lan'],['Asia/Singapore','Singapore'],['Asia/Tokyo','Nhật Bản'],['Asia/Seoul','Hàn Quốc'],
  ['Australia/Sydney','Sydney'],['Europe/London','London'],['America/New_York','New York'],['America/Los_Angeles','Los Angeles'],['UTC','Giờ quốc tế']];
const adUnread='The ad account is not the one you read';
let adReturn=false;  // a decision on the list was sent: the keyboard goes back to the list when the screen is drawn again
function adAccountText(account) {
  const platform=adPlatforms.find(([id])=>id===account.platform)?.[1]||account.platform;
  const number=account.platform==='google_ads'?account.number.replace(/^(\d{3})(\d{3})(\d{4})$/,'$1-$2-$3'):account.number;
  return platform+' '+number+' · '+account.name+' · '+account.currency+' · múi giờ '+account.time_zone
    +' · thuộc '+account.customer.name+' ('+account.customer.brand+')';
}
function adUsable(ops) {
  return (ops.ad_accounts||[]).filter(account=>account.usable);
}
function adRef(account) {
  return {account_id:account.account_id||account.id,digest:account.digest};
}
// The optional choice in a form that books work. An empty choice stays possible: work that costs nothing needs no account.
function adAccountChoice(form,ops,pick) {
  const accounts=adUsable(ops);
  const choice=pick(form,'Tài khoản quảng cáo (cần khi có chi phí hoặc là quảng cáo)',
    [['',accounts.length?'Chưa chọn':'Chưa có tài khoản nào được duyệt'],...accounts.map((a,i)=>[String(i),adAccountText(a)])]);
  return ()=>choice.value===''?{}:{ad_account:adRef(accounts[Number(choice.value)])};
}
function adAccountOfAction({box,action,plan,ops,who,add,details,pick,command,sandbox}) {
  const pending=['scheduled','authorized','failed'].includes(action.state) && action.plan_id===plan.id;
  const paid=action.cost_vnd>0 || action.target?.channel==='paid_media';
  if(action.ad_account && paid)add(box,'small','Trả từ tài khoản quảng cáo: '+adAccountText(action.ad_account)
    +(action.account_named_by?' · Ghi tài khoản: '+who(action.account_named_by):''));
  const shown=box.querySelector('.engine-preview'), seen=action.preview?.effect.ad_account;
  if(shown && seen)add(shown,'p','Tài khoản quảng cáo sẽ trả tiền: '+adAccountText(seen));
  if(!pending || !paid)return;
  if(!action.ad_account)add(box,'small','Việc này chưa ghi tài khoản quảng cáo nên chưa được chạy.');
  if(action.state==='scheduled' && ops.action_refusals?.[action.id]?.authorize?.startsWith(adUnread))
    command(box,'Cho phép chạy với tài khoản này',()=>sandbox(plan,{kind:'authorize',action_id:action.id,account_digest:action.ad_account.digest,
      ...(action.target?{target_digest:action.target.capability_digest}:{})}));
  // Without its document or its plan the work only waits to be cancelled; an account does not help it.
  if(ops.action_refusals?.[action.id]?.retarget_action)return;
  const others=adUsable(ops).filter(account=>account.digest!==action.ad_account?.digest);
  if(!others.length){
    if(!action.ad_account)add(box,'small','Thương hiệu này chưa có tài khoản dùng được. Thêm và duyệt ở mục «Tài khoản quảng cáo của thương hiệu».');
    return;
  }
  const form=add(details(box,action.ad_account?'Đổi tài khoản quảng cáo':'Ghi tài khoản quảng cáo'),'form');
  add(form,'small','Lượt cho phép chạy hiện có sẽ bị hủy. Một người duyệt khác cần đọc tài khoản rồi cho phép lại.');
  const choice=pick(form,'Tài khoản đã duyệt',others.map((account,i)=>[String(i),adAccountText(account)]));
  command(form,'Lưu tài khoản cho việc này',()=>sandbox(plan,{kind:'name_account',action_id:action.id,ad_account:adRef(others[Number(choice.value)]),
    ...(action.ad_account?{account_digest:action.ad_account.digest}:{})}),{form:true});
}
function adAccountForm({parent,title,old,add,details,field,pick,command}) {
  const form=add(details(parent,title),'form');
  let platform,number;
  if(!old){
    platform=pick(form,'Nền tảng',adPlatforms);
    number=field(form,'Số tài khoản trên nền tảng','text');
    add(form,'small','Google Ads có 10 chữ số. Meta có thể viết act_ ở trước.');
  }
  const name=field(form,'Tên gọi','text',old?.name||'');name.maxLength=160;
  const currency=pick(form,'Đơn vị tiền',['VND','USD','EUR','JPY','GBP','AUD','CAD','SGD','THB'].map(c=>[c,c+(c==='VND'?'':' (chưa dùng được cho kế hoạch tính bằng VND)')]));
  const known=adZones.some(([id])=>id===(old?.time_zone||'Asia/Ho_Chi_Minh'));
  const zone=pick(form,'Múi giờ của tài khoản',[...(known?[]:[[old.time_zone,old.time_zone]]),...adZones.map(([id,place])=>[id,place+' ('+id+')'])]);
  if(old){currency.value=old.currency;zone.value=old.time_zone;}
  command(form,old?'Gửi thay đổi chờ duyệt':'Gửi tài khoản chờ duyệt',()=>{
    const kind=old?.platform||platform.value, typed=old?.number||number.value.replace(/[ -]/g,'').replace(kind==='meta_ads'?/^act_/:/^$/,'');
    if(!(kind==='google_ads'?/^[0-9]{10}$/:/^[1-9][0-9]{4,19}$/).test(typed))
      throw Error(kind==='google_ads'?'Số tài khoản Google Ads có đúng 10 chữ số.':'Số tài khoản chỉ gồm chữ số, từ 5 đến 20 số.');
    adReturn=true;
    return {path:'/ad-accounts',idField:'key',payload:{expected_revision:old?.latest_revision||0,platform:kind,number:typed,name:name.value,
      currency:currency.value,time_zone:zone.value}};
  },{form:true});
}
function campaignAdAccounts({plan,ops,actions,who,add,details,field,pick,command,sandbox,actor}) {
  for(const action of ops.actions){
    const row=Array.from(actions.querySelectorAll('.engine-row')).find(node=>node.dataset.entity===action.id);
    if(row)adAccountOfAction({box:row.firstElementChild,action,plan,ops,who,add,details,pick,command,sandbox});
  }
  const accounts=ops.ad_accounts||[], waiting=accounts.filter(a=>a.waiting).length;
  const list=details(actions,'Tài khoản quảng cáo của thương hiệu · '+accounts.filter(a=>a.state==='approved').length+' đã duyệt'+(waiting?' · '+waiting+' chờ duyệt':''));
  const summary=list.querySelector('summary');
  if(adReturn && document.activeElement===document.body)setTimeout(()=>{if(summary.isConnected && document.activeElement===document.body)summary.focus();});
  adReturn=false;
  add(list,'p','Quảng cáo và việc có chi phí chỉ chạy bằng một tài khoản trong danh sách này. Một người duyệt ghi tài khoản, một người duyệt khác đối chiếu với nền tảng rồi đồng ý. AMC không kết nối tới nền tảng.');
  const decide=(box,title,entry,decision)=>command(box,title,()=>{adReturn=true;
    return {path:'/ad-accounts/'+encodeURIComponent(entry.id)+'/decisions',idField:'key',payload:{decision,digest:entry.digest}};});
  for(const account of accounts){
    const box=details(list,adAccountText(account)+' · '+{approved:'đã duyệt',proposed:'chờ duyệt',withdrawn:account.approved_by?'đã ngừng dùng':'đề xuất đã bỏ'}[account.state]);
    add(box,'small','Người ghi: '+who(account.proposed_by)+(account.approved_by?' · Người duyệt: '+who(account.approved_by):''));
    if(account.state==='approved'){
      if(!account.usable)add(box,'small','Tài khoản này không trả bằng VND nên chưa dùng được cho kế hoạch.');
      decide(box,'Ngừng dùng tài khoản này',account,'withdraw');
    }
    if(account.waiting){
      if(account.waiting.digest!==account.digest)add(box,'p','Thay đổi chờ duyệt: '+adAccountText(account.waiting)+' · Người ghi: '+who(account.waiting.proposed_by));
      if(account.waiting.proposed_by===actor)add(box,'small','Cần một người duyệt khác đồng ý.');
      else decide(box,'Duyệt tài khoản này',account.waiting,'approve');
      decide(box,'Bỏ đề xuất này',account.waiting,'withdraw');
    }
    adAccountForm({parent:box,title:account.state==='withdrawn'?'Đề xuất dùng lại':'Sửa thông tin',old:account,add,details,field,pick,command});
  }
  adAccountForm({parent:list,title:'Thêm tài khoản quảng cáo',add,details,field,pick,command});
}
