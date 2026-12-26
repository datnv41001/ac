/* More attempts for an action that used up its own, and the attempts it had before. Another team's file draws the action row, so this
   file extends its three global helpers by name and adds one section to the row. The server opens a budget only for an entitled person. */
(() => {
  const message=campaignOperationMessage, refusal=campaignRefusal, retarget=campaignRetarget, forms=campaignOperationForms;
  const known=[
    ['The action changed after you read it','Có người vừa đổi việc này sau khi bạn mở màn hình. Tải lại trạng thái để đọc bản mới rồi quyết định.'],
    ['Name the revision of the action you read','Tải lại trạng thái để đọc bản mới nhất của việc này rồi quyết định.'],
  ];
  const places={sandbox_page:'Trang web',sandbox_search:'Kết quả tìm kiếm',sandbox_social:'Bài mạng xã hội',sandbox_ad_slot:'Vị trí quảng cáo',sandbox_review:'Duyệt nội bộ'};
  const closed={retarget_action:'đổi đích đến',authorize:'cho phép chạy lại'};
  campaignOperationMessage=text=>known.find(([start])=>String(text).startsWith(start))?.[1]||message(text);
  campaignRefusal=(action,kind,reason)=>kind==='execute' && reason.startsWith('Execution is not due') && action.attempts>=3
    ?'Đã dùng hết lượt thử nên việc này không tự chạy lại. Đổi đích đến, hoặc nhờ một người duyệt cho phép thêm lượt.':refusal(action,kind,reason);
  // A move names the state of the action that was read, so two people cannot move it over each other.
  campaignRetarget=args=>retarget({...args,sandbox:(plan,payload)=>args.sandbox(plan,{...payload,expected_revision:args.action.revision||0})});
  function attempts({plan,ops,actions,add,details,command,sandbox,actor},action) {
    const spent=ops.attempt_budgets?.[action.id], before=action.earlier_attempts||[], open=action.attempt_budget;
    if(!spent && !before.length)return;
    const line=Array.from(actions.querySelectorAll('[data-entity]')).find(node=>node.dataset.entity===action.id);
    if(!line)return;
    const row=line.firstElementChild, who=id=>campaignPerson(ops.people?.[id],id,actor), when=value=>new Date(value).toLocaleString('vi-VN');
    if(open && !spent)add(row,'small','Đợt thử '+open.number+': đã dùng '+action.attempts+'/'+open.limit+' lượt.');
    if(before.length){
      const box=details(row,'Các đợt thử trước ('+before.length+')');
      for(const old of before)add(box,'small',['Đợt '+old.number+': đã dùng '+old.used+'/'+old.limit+' lượt',places[old.destination],
        old.authorized_by && 'cho phép chạy: '+who(old.authorized_by),'kết thúc lúc '+when(old.closed_at)+' khi '+who(old.closed_by)+' '+closed[old.closed_with]]
        .filter(Boolean).join(' · '));
    }
    if(!spent || action.plan_id!==plan.id)return;
    if(!spent.refusal)command(row,'Cho phép thêm '+spent.limit+' lượt thử',()=>sandbox(plan,{kind:'authorize',action_id:action.id,expected_revision:action.revision||0,
      ...(action.target?{target_digest:action.target.capability_digest}:{})}));
    else add(row,'small',[action.scheduled_by,action.retargeted_by].includes(actor)?'Bạn đã lên lịch hoặc đổi đích, nên cần một người duyệt khác cho phép thêm lượt thử.'
      :campaignRefusal(action,'authorize',spent.refusal));
  }
  campaignOperationForms=context=>{
    for(const action of context.ops.actions)attempts(context,action);
    forms(context);
  };
})();
