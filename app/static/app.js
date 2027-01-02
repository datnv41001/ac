(() => {
  const state = { memberships: [], readOnly: false, token: null, tenantId: null, mode: null, email: null, clients: [], brands: [], campaigns: [] };
  const $ = id => document.getElementById(id);
  let invitation = new URLSearchParams(location.hash.slice(1)).get('invite');
  if (invitation !== null) {
    document.body.classList.add('invitation-entry');
    history.replaceState(null, '', location.pathname + location.search);
    $('link-hint').classList.remove('hidden');
  }
  let workspaceRequest = null;
  let workspaceGeneration = 0;
  let overviewRequest = 0;
  let refreshSequence = 0;
  let profileRemoved = false;
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const msg = (text, error=false) => { $('notice').textContent = text; $('notice').className = error ? 'error' : 'ok'; };
  function validationMessage(detail) {
    const fallback = 'Dữ liệu chưa hợp lệ. Kiểm tra các trường bắt buộc và định dạng đã nhập.';
    if (typeof detail === 'string') {
      if (detail.includes("Check the objective's parent and campaign scope") || detail.includes('Objective hierarchy or parent identity differs')) {
        return 'Kiểm tra mục tiêu cha và chiến dịch. Mục tiêu thương hiệu cần mục tiêu doanh nghiệp làm cha. Mục tiêu chiến dịch cần mục tiêu thương hiệu và chiến dịch tương ứng.';
      }
      // Some older commands serialize Pydantic errors as text. They can include raw inputs.
      const trimmed = detail.trimStart();
      return trimmed.startsWith('[') || trimmed.startsWith('{') ? fallback : detail || fallback;
    }
    if (!Array.isArray(detail)) return fallback;
    const labels = {name:'Tên', sector:'Lĩnh vực', title:'Tên bản nháp', email:'Email', password:'Mật khẩu', amount:'Giá', currency:'Tiền tệ',
      parent:'Mục tiêu cha', campaign_id:'Chiến dịch', owner:'Người phụ trách', valid_from:'Ngày bắt đầu', valid_until:'Ngày kết thúc',
      phone:'Số điện thoại', need:'Nhu cầu', received_at:'Ngày nhận', recipient_id:'Người nhận', assignee_id:'Người được giao', owner_id:'Người phụ trách',
      client_id:'Khách hàng', brand_id:'Thương hiệu', due:'Hạn', new_due:'Hạn mới', due_at:'Hạn', deadline:'Hạn', response_due_at:'Hạn phản hồi', required_date:'Ngày cần',
      expires_at:'Ngày hết hạn', quantity:'Số lượng', unit:'Đơn vị', budget_vnd:'Ngân sách', budget:'Ngân sách', amount_vnd:'Số tiền', amount_minor:'Số tiền',
      price_amount:'Giá', note:'Ghi chú', reason:'Lý do', scope:'Phạm vi', description:'Mô tả', objective:'Mục tiêu', message:'Lời nhắn', page_url:'Địa chỉ trang', sku:'Mã sản phẩm'};
    const fields = [...new Set(detail.flatMap(issue => (Array.isArray(issue?.loc) ? issue.loc : [])
      .filter(key => Object.hasOwn(labels, key)).map(key => labels[key])))];
    return fields.length ? 'Kiểm tra trường ' + fields.join(', ') + ' rồi thử lại.' : fallback;
  }
  const claims = token => JSON.parse(atob(token.split('.')[1].replace(/-/g,'+').replace(/_/g,'/')));
  const cookie = name => document.cookie.split('; ').find(v => v.startsWith(name+'='))?.slice(name.length+1);
  let accountGeneration = 0, browserContext = null, switching = false;
  const changed = () => new Error('Phiên hoặc tài khoản đã thay đổi. Vui lòng đăng nhập lại.');
  function checkAccount(generation) {
    if (generation !== accountGeneration || switching || (browserContext && browserContext !== cookie('__Host-amc-context'))) throw changed();
  }
  function familyLock(sid, task) {
    if (!navigator.locks) throw Error('Trình duyệt cần hỗ trợ khóa phiên. Vui lòng đăng nhập lại trên HTTPS.');
    return navigator.locks.request('amc-device-'+sid, task);
  }
  const later = response => {
    const delay = Number(response.headers.get('Retry-After'));
    return Object.assign(new Error(Number.isInteger(delay) && delay > 0 ? `Vui lòng thử lại sau ${delay} giây.` : 'Vui lòng thử lại sau.'),{status:429});
  };
  let refreshing = null;
  async function renew(generation) {
    if (refreshing?.generation === generation) return refreshing.promise;
    const sid = claims(state.token).sid;
    const promise = familyLock(sid, async () => {
      checkAccount(generation);
      const csrf = cookie('__Host-amc-csrf-'+sid);
      if (!csrf) throw changed();
      const response = await fetch('/api/auth/refresh', {method:'POST', headers:{'X-AMC-CSRF':csrf,'X-AMC-Session':sid}});
      if (response.status === 429) throw later(response);
      if (!response.ok) throw Error('Vui lòng đăng nhập lại để tiếp tục.');
      const token = (await response.json()).access_token;
      checkAccount(generation);
      if (claims(token).sid !== sid) throw changed();
      state.token = token;
    }).finally(() => { if (refreshing?.generation === generation) refreshing = null; });
    refreshing = {generation, promise};
    return promise;
  }
  const api = async (path, method='GET', body=null, withCursor=false, signal) => {
    const generation = accountGeneration;
    checkAccount(generation);
    if (state.token && claims(state.token).exp <= Date.now()/1000 + 15) await renew(generation);
    checkAccount(generation);
    const response = await fetch(path, {method, signal, headers: {'Content-Type':'application/json', ...(state.token ? {'Authorization':`Bearer ${state.token}`} : {})}, ...(body ? {body: JSON.stringify(body)} : {})});
    const result = await response.json().catch(() => ({}));
    checkAccount(generation);
    if (response.status === 413) throw Object.assign(new Error('Nội dung gửi lên quá lớn nên hệ thống không nhận. Hãy rút ngắn hoặc chia nhỏ rồi gửi lại.'),{status:413});
    if (response.status === 429) throw later(response);
    const reference = response.headers.get('X-Error-Reference');
    if (reference) {
      const text = `Hệ thống gặp lỗi ngoài dự kiến. Hãy gửi mã ${reference} cho bộ phận hỗ trợ.`;
      msg(text,true); // some screens answer a failed load with words of their own
      throw Object.assign(new Error(text),{status:response.status,reference});
    }
    if(!response.ok) throw Object.assign(new Error(response.status === 422 ? validationMessage(result.detail) :
      typeof result.detail === 'string' ? revisionRoundText(result.detail) : `HTTP ${response.status}`),{status:response.status});
    return withCursor ? {items:result, next:response.headers.get("X-Next-Cursor")} : result;
  };
  const knowledge = createKnowledgePanel($('knowledge-panel'), api, refreshWorkforce);
  createKnowledgeWatch(api, () => ({tenant:state.tenantId, role:state.role}));
  createFigureSnapshots(api, () => ({tenant:state.tenantId, role:state.role}));
  createStoreOrders(api, () => ({tenant:state.tenantId, role:state.role}));
  createIcpProfile(api, () => ({tenant:state.tenantId, role:state.role}));
  const campaignLab = createCampaignLab(api);
  amcStaff.connect(api);
  const staffName = createStaffName(api);
  const quarterStrategy = createQuarterStrategy(api, keeps=>unsaved.mayLeave(keeps));
  const campaignEngine = createCampaignEngine(quarterStrategy.planApi, id=>{
    const params=screens.params();
    return document.body.dataset.screen==='campaigns' && params.get('campaign')===id ? params.get('area') : null;
  },(campaign,area)=>screens.context(campaign.brand_id,campaign.id,true,area));
  const campaignDesk = createCampaignRoleDesk(api, options=>unsaved.mayLeave(options));
  const claimSheets = createClaimSheets(api);
  const rivalPrices = createRivalPrices(api);
  const postBoard = createPostBoard(api, options=>unsaved.mayLeave(options));
  const postedLog = createPostedLog(api);
  const meetingTasks = createMeetingTasks(api, options=>unsaved.mayLeave(options), ()=>$('post-board-reload').click());
  const brandMemory = createBrandMemory(api, options=>unsaved.mayLeave(options), board=>unsaved.hasPending(board));
  const optimizationQuestions = createOptimizationQuestions(api);
  const weeklyHandover = createWeeklyHandover(api, options=>unsaved.mayLeave(options));
  const supportDesk = createSupportDesk(api);
  const supportOps = createSupportOps(api);
  const commercialDesk = createCommercialDesk(api);
  const revisionRounds = createRevisionRounds(api, async id => {
    if (!await unsaved.mayLeave({keeps:refreshKeeps + ',#rounds-desk'})) return;
    commercialDesk.scope(state.tenantId, state.role, state.readOnly ? [] : state.clients, state.userId, id);
  });
  const quoteDesk = createQuoteDesk(api, () => {
    commercialDesk.scope(state.tenantId, state.role, state.readOnly ? [] : state.clients, state.userId);
    screens.navigate('commercial');
  });
  const contractDesk = createContractDesk(api);
  const leadDesk = createLeadDesk(api);
  const billingDesk = createBillingDesk(api);
  const influenceDesk = createInfluenceDesk(api);
  const webhookDesk = createWebhookDesk(api);
  function restoreCampaignPlan(params,focus=false) {
    const campaign=state.campaigns.find(c=>c.id===params.get('campaign') &&
      (!params.get('brand') || c.brand_id===params.get('brand')));
    if(campaign)campaignEngine.openPlan(campaign.id,focus ? params.get('area') : null);
    if(campaign)brandMemory.follow(campaign.id,focus && params.get('area')==='memory');
    if(campaign)optimizationQuestions.follow(campaign.id);
    if(focus)void weeklyHandover.follow(params);
    if(focus)void postBoard.follow(params);
    if(focus)void meetingTasks.follow(params);
    if(campaign)claimSheets.follow(campaign.id);
  }
  const screens = createWorkspaceScreens(id => {
    const membership=state.memberships.find(m=>m.tenant_id===id);
    if(!membership) return false;
    unsaved.mayLeave().then(ok=>ok ? enter(state.token,membership,state.email) :
      state.tenantId && screens.switching(state.tenantId)).catch(e=>msg(e.message,true));
    return true;
  },params=>restoreCampaignPlan(params,true));
  const command = createCommandCenter(api,screens);
  const requestReader = createRequestReader(api,{go:view=>screens.navigate(view),say:msg});
  const translations = createTranslationDesk(api,screens.params);
  const unsaved = createUnsavedGuard({open:view=>screens.navigate(view)});
  const researchDesk = createResearchDesk(api, () => ({tenant:state.tenantId, role:state.role, user:state.userId}), unsaved);
  const changeSets = createChangeSets(api,unsaved);
  const ownerOverview = createOwnerOverview(api,unsaved,(tenant,item,active)=>
    workforce.openWaiting(tenant,item,active,()=>screens.navigate('workforce')));
  const myWork = createMyWork(api,params=>{
    screens.navigate('campaigns',{params});
    const pick=$('desk-campaign');
    if(pick.value!==params.get('campaign')){pick.value=params.get('campaign');pick.dispatchEvent(new Event('change'));}
    pick.focus();
  });
  // refresh() draws the other panels again and leaves these forms as they are.
  const refreshKeeps = '#workspace-forms,#onboarding,#staff-name,#knowledge-edit,#knowledge-new-brief,#weekly-report,#icp-profile,#research-desk,#request-reader,#weekly-handover,#post-board,#meeting-tasks';
  $('engine-select').addEventListener('change',()=>{
    const campaign=state.campaigns.find(c=>c.id===$('engine-select').value);
    screens.context(campaign?.brand_id || '',campaign?.id || '');
  });
  $('command-plan-link').addEventListener('click',event=>{
    if(event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button!==0)return;
    const link=event.currentTarget;
    if(!link.hash.startsWith('#/campaigns?'))return;
    const query=new URLSearchParams(link.hash.split('?')[1]);
    const campaign=state.campaigns.find(c=>c.id===query.get('campaign') && c.brand_id===query.get('brand'));
    if(!campaign)return;
    event.preventDefault();
    screens.navigate('campaigns',{params:query});
  });
  const workforce = createWorkforce($('workforce-panel'),api,msg,(tenant,briefs,runs)=>command.activity(tenant,briefs,runs));
  const changePoints = createChangePoints($('review-panel'),$('change-points'),api,msg);
  const portal = createReviewPanel($('review-panel'),changePoints.api,msg,changePoints.attach);
  const weeklyReport = createWeeklyReport($('weekly-report'),$('weekly-report-reader'),api);
  const handoffDesk = createHandoffDesk($('handoff-desk'),$('handoff-runs'),api,row=>{
    screens.navigate('reviews');
    const pick=$('review-panel').querySelector('select[aria-label="Bản làm việc"]');
    if(!pick || ![...pick.options].some(o=>o.value===row.document.id)){msg('Hãy làm mới workspace rồi mở lại bản cần sửa.',true);return;}
    pick.closest('details').open=true;
    pick.value=row.document.id;pick.dispatchEvent(new Event('change'));pick.focus();
    msg('Khách trả lại phiên bản '+row.decision.version+'. Lý do: '+row.returned.reason);
  },async()=>!unsaved.unsaved().length && (await refresh(),true),id=>{
    screens.navigate('reviews');
    portal.open(id);
  },unsaved);
  const accessPanel = createRecipientPanel($('recipient-panel'), api, msg, async tenantId => {
    invitation = null;
    document.body.classList.remove('invitation-entry');
    $('leave-invite').classList.add('hidden');
    $('link-hint').classList.add('hidden');
    $('onboarding').classList.remove('hidden');
    $('entry-title').textContent = 'Tài khoản của bạn';
    const me = await api('/api/me');
    state.memberships = me.tenants;
    $('workspace-select').replaceChildren(...me.tenants.map(m => new Option(m.organization_name, m.tenant_id)));
    $('workspace-choice').classList.toggle('hidden', me.tenants.length < 2);
    await enter(state.token, me.tenants.find(m => m.tenant_id === tenantId), me.email);
  });
  let operationsRequest=0;
  function clearOperations(){
    $('operations-values').replaceChildren();
    $('operations-diagnostics').replaceChildren();
    $('operations-detail').hidden=true;
    $('operations-detail').open=false;
    $('operations-month').textContent='';
    delete $('operations-month').dataset.tone;
  }
  const operations = async () => {
    if (!['owner','admin'].includes(state.role)) return;
    const tenant = state.tenantId;
    const generation = workspaceGeneration;
    const sequence=++operationsRequest;
    const current=()=>workspaceGeneration===generation && state.tenantId===tenant && sequence===operationsRequest;
    let data;
    try { data=await api(tenantPath('operations')); } catch(error) {
      if(!current())return;
      clearOperations();
      $('operations-month').textContent='Chưa tải được số liệu của kỳ này.';
      throw error;
    }
    if (!current()) return;
    if (!data.available) {
      clearOperations();
      $('operations-month').textContent='Môi trường này chưa cung cấp số liệu điều hành agency.';
      $('operations-panel').classList.remove('hidden');
      return;
    }
    $('operations-month').textContent = 'Kỳ UTC ' + data.month + (data.enabled ? ' · Đang điều phối' : ' · Chưa bật pool');
    const atLimit=data.ceiling!=null && data.held+data.spent>=data.ceiling;
    $('operations-month').dataset.tone=atLimit?'attention':'neutral';
    if (atLimit) $('operations-month').textContent+=' · Đã chạm hạn mức';
    const primary={'Hạn mức (micro-USD)':data.ceiling ?? 'Chưa thiết lập','Đã ghi chi (micro-USD)':data.spent,
      'Đang giữ (micro-USD)':data.held,'Đang xử lý':data.active};
    const diagnostics={'Lượt xử lý':data.attempts,...data.outcomes};
    if (data.director_first_total) diagnostics['Director đạt lần đầu'] = data.director_first_ok + '/' + data.director_first_total;
    if (data.input_tokens || data.output_tokens) diagnostics['Token đầu vào / đầu ra'] = data.input_tokens + ' / ' + data.output_tokens;
    function display(id,values){$(id).replaceChildren(...Object.entries(values).map(([label,value]) => {
      const group=document.createElement('div');
      const term = document.createElement('dt'), number = document.createElement('dd');
      term.textContent = label; number.textContent = typeof value==='number'?value.toLocaleString('vi-VN'):String(value);
      group.append(term,number);return group;
    }));}
    display('operations-values',primary);
    display('operations-diagnostics',diagnostics);
    $('operations-detail').hidden=false;
    $('operations-panel').classList.remove('hidden');
  };
  $('operations-refresh').addEventListener('click', () => operations().catch(e => msg(e.message,true)));
  const tenantPath = name => `/api/tenants/${state.tenantId}/${name}`;
  const fromForm = form => Object.fromEntries(new FormData(form).entries());
  const process = (form, handler) => form.addEventListener('submit', async event => { event.preventDefault(); try { await handler(fromForm(form)); } catch (e) { msg(e.message, true); } });
  const enter = async (token, membership, email='', lostProfile=false) => {
    checkAccount(accountGeneration);
    const tenantId = membership.tenant_id;
    const entry = ++workspaceGeneration;
    profileRemoved = lostProfile;
    overviewRequest++;
    command.clear();
    $('workspace').dataset.loading='true';
    document.body.dataset.access = membership.role === 'client_viewer' ? 'portal' : 'staff';
    document.body.dataset.role = membership.role;
    screens.enter(membership,lostProfile);
    $('workspace-choice').classList.remove('hidden');
    knowledge.reset();
    $('review-panel').before($('recipient-panel'));
    state.token = token; state.tenantId = tenantId; state.mode = membership.mode; state.email = email;
    portal.setContext({tenant:tenantId,role:membership.role,actor:state.userId});
    $('operations-panel').classList.add('hidden'); clearOperations();
    accessPanel.reset(); workforce.reset(); handoffDesk.reset(); weeklyReport.reset();
    changePoints.reset();
    state.role = membership.role;
    state.readOnly = ['viewer', 'client_viewer'].includes(membership.role);
    $('workspace-select').value = tenantId;
    unsaved.forget();
    $('workspace-forms').classList.toggle('hidden', state.readOnly);
    $('client-scope').classList.toggle('hidden', !state.readOnly);
    state.clients = []; state.brands = []; state.campaigns = [];
    render([], []);
    $('who').textContent = email || `Tenant ${tenantId.slice(0,8)}`;
    $('auth').classList.add('hidden'); $('workspace').classList.remove('hidden');
    msg('');
    try { await refresh(); }
    finally {
      if (entry===workspaceGeneration) {
        delete $('workspace').dataset.loading;
        if(document.body.dataset.screen==='campaigns')restoreCampaignPlan(screens.params(),true);
      }
    }
  };
  const session = async (result, email) => {
    checkAccount(accountGeneration);
    clearWorkspacePresentation();
    document.body.dataset.access = 'account';
    $('workspace-choice').classList.add('hidden');
    state.userId = result.user_id || result.id;
    state.token = result.access_token;
    state.email = email;
    $('login-form').elements.password.value = '';
    $('verify-form').reset();
    $('verify-form').classList.toggle('hidden', Boolean(result.email_verified));
    $('verify-address').textContent = email;
    $('auth').classList.add('hidden');
    $('switch-account').classList.remove('hidden');
    $('device-panel').classList.remove('hidden');
    $('leave-invite').classList.toggle('hidden', invitation === null);
    $('who').textContent = email;
    $('onboarding').classList.toggle('hidden', !result.email_verified || invitation !== null);
    $('entry-title').textContent = result.tenants.length ? 'Tài khoản của bạn' : 'Bạn chưa tham gia workspace nào';
    if (invitation !== null) {
      $('workspace').classList.add('hidden');
      $('workspace').before($('recipient-panel'));
      if (!result.email_verified) { msg('Hãy xác minh email nhận lời mời.'); return; }
      msg('');
      try {
        await accessPanel.linked(invitation, () => {
          $('link-hint').textContent = 'Lời mời này không còn hiệu lực. Hãy mở lời mời mới nhất của workspace.';
          msg('Quyền truy cập của bạn chưa thay đổi.', true);
        });
        $('link-hint').textContent = 'Kiểm tra phạm vi và quyền trước khi tham gia.';
      } catch (error) {
        $('link-hint').textContent = error.message + ' Bạn có thể đổi tài khoản hoặc yêu cầu gửi lại.';
      }
      return;
    }
    if (!result.tenants.length) {
      $('workspace').classList.add('hidden');
      if (result.email_verified) {
        $('workspace').before($('recipient-panel'));
        await accessPanel.show(null, null, [], [], []);
        msg('Tài khoản chưa thuộc workspace nào. Bạn có thể nhận lời mời tại đây.');
      } else {
        msg('Hãy xác minh địa chỉ email của bạn.');
      }
      return;
    }
    state.memberships = result.tenants;
    $('workspace-select').replaceChildren(...result.tenants.map(m => new Option(m.organization_name, m.tenant_id)));
    $('workspace-choice').classList.toggle('hidden', result.tenants.length < 2);
    const linked=new URLSearchParams(location.search).get('workspace');
    await enter(result.access_token,result.tenants.find(m=>m.tenant_id===linked)||result.tenants[0],email);
    if(linked && !result.tenants.some(m=>m.tenant_id===linked)) msg('Bạn không có quyền mở liên kết của workspace này.',true);
  };
  function showEntry(register) {
    $('login-form').hidden = $('jump-register').parentElement.hidden = register;
    $('register-form').hidden = $('jump-login').parentElement.hidden = !register;
    const inactive = register ? $('login-form') : $('register-form');
    inactive.elements.password.value = '';
  }
  function entrySubmit(form, handler) {
    process(form, async data => {
      if (form.hidden || form.hasAttribute('aria-busy')) return;
      form.setAttribute('aria-busy', 'true');
      const controls = form.querySelectorAll('input, button');
      for (const control of controls) control.disabled = true;
      $('jump-login').disabled = $('jump-register').disabled = true;
      try { await handler(data); }
      finally {
        form.removeAttribute('aria-busy');
        for (const control of controls) control.disabled = false;
        $('jump-login').disabled = $('jump-register').disabled = false;
      }
    });
  }
  entrySubmit($('register-form'), async data => {
    await api('/api/auth/register', 'POST', data);
    $('register-form').reset();
    showEntry(false);
    const login = $('login-form');
    login.elements.email.value = data.email;
    login.elements.password.value = '';
    login.elements.password.focus();
    msg('Đã nhận yêu cầu. Đăng nhập để tiếp tục xác minh hoặc mở tài khoản của bạn.');
  });
  $('leave-invite').onclick = async () => {
    invitation = null;
    document.body.classList.remove('invitation-entry');
    $('link-hint').classList.add('hidden');
    try { await session({...await api('/api/me'), access_token:state.token},state.email); }
    catch (error) { msg(error.message, true); }
  };
  function leaveTab() {
    unsaved.forget();
    ++accountGeneration;
    switching = true;
    workspaceGeneration++;
    overviewRequest++;
    command.clear();
    knowledge.reset();
    if (invitation !== null) history.replaceState(null, '', location.pathname + '#invite=' + encodeURIComponent(invitation));
    location.reload();
  }
  $('leave-tab').onclick = async () => { if (await unsaved.mayLeave()) leaveTab(); };
  $('switch-account').onclick = async () => {
    if (switching || !await unsaved.mayLeave()) return;
    ++accountGeneration;
    switching = true;
    try {
      if (state.token) {
        const token = state.token, sid = claims(token).sid;
        const logout = async () => {
          let response = await fetch('/api/auth/logout',{method:'POST',headers:{Authorization:'Bearer '+token}});
          const csrf = cookie('__Host-amc-csrf-'+sid);
          if (response.status === 401 && csrf) {
            response = await fetch('/api/auth/logout-cookie',{method:'POST',headers:{'X-AMC-CSRF':csrf,'X-AMC-Session':sid}});
          }
          if (!response.ok) throw Error('Máy chủ chưa xác nhận thu hồi phiên này. Bạn có thể thử lại hoặc về đăng nhập trên tab này.');
        };
        await (navigator.locks ? familyLock(sid, logout) : logout());
      }
      leaveTab();
    } catch(error) { switching = false; $('leave-tab').classList.remove('hidden'); msg(error.message,true); }
  };
  async function deviceList() {
    const list = $('device-list');
    const devices = await api('/api/me/sessions');
    list.replaceChildren();
    for (const device of devices) {
      const row = document.createElement('li');
      row.append(document.createTextNode(device.device+' · '+new Date(device.last_seen*1000).toLocaleString()+(device.current?' · Phiên hiện tại ': ' ')));
      if (!device.current) {
        const button = document.createElement('button');
        button.type = 'button'; button.textContent = 'Thu hồi';
        button.onclick = async () => {
          try { await api('/api/me/sessions/'+device.id,'DELETE'); await deviceList(); }
          catch(error) { msg(error.message,true); }
        };
        row.append(button);
      }
      list.append(row);
    }
  }
  $('device-panel').ontoggle = () => { if ($('device-panel').open) deviceList().catch(error=>msg(error.message,true)); };
  process($('device-reauth'),async data => {
    try { await api('/api/auth/reauthenticate','POST',data); msg('Đã xác thực lại. Bạn có thể thu hồi phiên khác.'); }
    finally { $('device-reauth').reset(); }
  });
  $('workspace-form').addEventListener('input', () => { workspaceRequest = null; });
  process($('workspace-form'), async data => {
    if (!await unsaved.mayLeave({keeps:'#workspace-form'})) return;
    workspaceRequest ||= crypto.randomUUID();
    const button = $('workspace-form').querySelector('button');
    button.disabled = true;
    try {
      const result = await api('/api/me/workspaces', 'POST', {...data, request_id:workspaceRequest});
      const me = await api('/api/me');
      await session({...me,access_token:state.token},me.email);
      await enter(state.token,me.tenants.find(m => m.tenant_id === result.tenant_id),me.email);
      $('workspace-form').reset(); $('new-workspace').open = false; workspaceRequest = null;
    } finally { button.disabled = false; }
  });
  entrySubmit($('login-form'), async data => {
    const generation = ++accountGeneration;
    const login = async () => {
      checkAccount(generation);
      const result = await api('/api/auth/login', 'POST', data);
      if (result.browser_context !== cookie('__Host-amc-context')) throw changed();
      browserContext = result.browser_context;
      return result;
    };
    const result = await (navigator.locks ? navigator.locks.request('amc-account-login',login) : login());
    checkAccount(generation);
    await session(result,data.email);
  });
  process($('verify-form'), async data => {
    await api('/api/auth/verify-email', 'POST', data);
    await session({...await api('/api/me'), access_token:state.token}, state.email);
  });
  $('resend-proof').onclick = async () => {
    try { await api('/api/auth/request-verification', 'POST'); msg('Đã gửi mã mới vào hộp thư phát triển.'); }
    catch (error) { msg(error.message, true); }
  };
  // Before these handlers exist, a native submission must never put credentials in the URL.
  for (const id of ['register-form', 'login-form', 'verify-form', 'device-reauth']) {
    for (const control of $(id).elements) control.disabled = false;
  }
  for (const mode of ['login', 'register']) {
    const button = $('jump-' + mode);
    button.onclick = () => {
      showEntry(mode === 'register');
      $(mode + '-form').elements.email.focus();
    };
    button.disabled = false;
  }
  $('auth-starting').remove();
  $('workspace-select').addEventListener('change', async event => {
    const membership = state.memberships.find(m => m.tenant_id === event.target.value);
    if (membership) {
      if (!await unsaved.mayLeave()) { if (state.tenantId) $('workspace-select').value = state.tenantId; return; }
      screens.switching(membership.tenant_id);
      enter(state.token, membership, state.email).catch(e => msg(e.message, true));
    }
  });
  process($('client-form'), async data => {
    if (!await unsaved.mayLeave({keeps:refreshKeeps})) return;
    await api(tenantPath('clients'), 'POST', data);
    $('client-form').reset(); msg('Đã tạo khách hàng.'); await refresh();
  });
  process($('brand-form'), async data => {
    if (!await unsaved.mayLeave({keeps:refreshKeeps})) return;
    await api(tenantPath('brands'), 'POST', data);
    $('brand-form').reset(); msg('Đã tạo thương hiệu và ghi nhận Brand Kit.'); await refresh();
  });
  process($('campaign-form'), async data => {
    if (!await unsaved.mayLeave({keeps:refreshKeeps})) return;
    await api(tenantPath('campaigns'), 'POST', data);
    $('campaign-form').reset(); msg('Đã tạo chiến dịch.'); await refresh();
  });
  const option = (items, id, empty) => {
    const chosen = $(id).value;
    $(id).innerHTML = `<option value="">${esc(empty)}</option>` + items.map(i=>`<option value="${esc(i.id)}">${esc(i.name)}</option>`).join('');
    if (items.some(i=>i.id===chosen)) $(id).value = chosen;
  };
  const render = (actions, deliverables, manualRefresh=false) => {
    $('settings-client-count').textContent=state.clients.length;
    $('settings-brand-count').textContent=state.brands.length;
    $('settings-campaign-count').textContent=state.campaigns.length;
    $('client-scope').textContent = state.readOnly
      ? [...state.clients.map(c => c.name), ...state.brands.map(b => b.name)].join(' · ')
      : '';
    option(state.clients, 'brand-client', 'Chọn khách hàng'); option(state.brands, 'campaign-brand', 'Chọn thương hiệu');
    amcStaff.scope(state.tenantId,state.role,state.userId);
    staffName.scope(state.tenantId,state.role,state.userId);
    myWork.scope(state.tenantId,state.role,state.userId);
    requestReader.scope(state.tenantId,state.role,state.campaigns,state.brands);
    campaignLab.scope(state.tenantId, state.readOnly ? [] : state.campaigns);
    quarterStrategy.scope(state.tenantId,state.role,state.campaigns,state.brands,state.userId,manualRefresh);
    campaignEngine.scope(state.tenantId, state.role, state.readOnly ? [] : state.campaigns, state.userId, state.brands);
    brandMemory.scope(state.tenantId,state.role,state.campaigns,state.brands,state.userId);
    optimizationQuestions.scope(state.tenantId,state.role,state.readOnly ? [] : state.campaigns,state.userId);
    weeklyHandover.scope(state.tenantId,state.role,state.role==='client_viewer' ? [] : state.campaigns,state.userId); // every member of staff reads it
    claimSheets.scope(state.tenantId,state.role,state.role==='client_viewer' ? [] : state.campaigns,state.userId); // sales staff read it
    if(document.body.dataset.screen==='campaigns')restoreCampaignPlan(screens.params());
    campaignDesk.scope(state.tenantId,state.role,state.campaigns,state.userId,manualRefresh);
    rivalPrices.scope(state.tenantId,state.role,state.role==='client_viewer' ? [] : state.campaigns,state.userId); // sales staff read it
    postBoard.scope(state.tenantId,state.role,state.brands,state.userId);
    postedLog.scope(state.tenantId,state.role,state.brands,state.userId);
    meetingTasks.scope(state.tenantId,state.role,state.brands,state.userId);
    supportDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId);
    supportOps.scope(state.tenantId,state.role,state.userId,state.readOnly ? [] : state.clients);
    commercialDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId);
    revisionRounds.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId);
    quoteDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId);
    contractDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId);
    leadDesk.scope(state.tenantId,state.role,state.clients,state.brands,state.userId); // a viewer reads the leads too, masked
    billingDesk.scope(state.tenantId,state.role,state.userId);
    influenceDesk.scope(state.tenantId,state.role,state.readOnly ? [] : state.clients,state.userId,state.readOnly ? [] : state.brands);
    webhookDesk.scope(state.tenantId,state.role,state.userId);
    researchDesk();
    changeSets.scope(state.tenantId,state.role,state.campaigns,state.userId);
    translations.scope(state.tenantId,state.role,deliverables,state.campaigns,state.brands,state.clients);
    ownerOverview.scope(state.tenantId,state.role,state.userId,state.readOnly ? [] : state.clients);
    const campaignStatus = {draft:'Nháp', planned:'Đã lập kế hoạch', active:'Đang triển khai', completed:'Hoàn tất'};
    $('campaigns-list').innerHTML = state.campaigns.length ? state.campaigns.map(c=>{
      const query=new URLSearchParams({brand:c.brand_id,campaign:c.id});
      return `<div class="item campaign-entry">
        <div><a class="campaign-name" href="#/overview?${esc(query.toString())}">${esc(c.name)}</a><small>${esc(c.objective)}</small></div>
        <div class="item-actions"><span class="state-chip" data-tone="${workspaceTone(campaignStatus[c.status])}">${esc(campaignStatus[c.status] || c.status)}</span>
          <button class="small secondary ${state.readOnly ? 'hidden' : ''}" data-action="plan" data-id="${esc(c.id)}">Phân rã việc</button></div></div>`;
    }).join('') : (state.readOnly ? '<div class="empty">Chưa có chiến dịch.</div>' :
      '<div class="empty">Chưa có chiến dịch. Tạo chiến dịch trong Thiết lập nghiệp vụ.</div>');
    $('actions-list').innerHTML = actions.length ? actions.map(a=>`<div class="item"><div><strong>${esc(a.action_kind)}</strong><small>${esc(a.state)} · ${esc(a.id.slice(0,8))}</small></div><span class="tag">${esc(a.state)}</span></div>`).join('') : '<div class="empty">Chưa có yêu cầu hành động.</div>';
    const scope=deliveryScope(state,deliverables);
    $('deliverables-list').innerHTML = deliverables.length ? deliverables.map(a=>{
      const stage=deliverableStage(a);
      return `<div class="item"><div><strong>${esc(a.title)}</strong><small>${esc(scope.document(a))}</small></div><span class="state-chip" data-tone="${workspaceTone(stage)}">${esc(stage)}</span></div>`;
    }).join('') : '<div class="empty">Chưa có tài liệu.</div>';
    if (deliverables.length) showWorkspaceDistribution($('deliverables-list'),'Tài liệu theo trạng thái',deliverables.map(deliverableStage));
    if (state.campaigns.length) showWorkspaceDistribution($('campaigns-list'),'Chiến dịch theo trạng thái',state.campaigns.map(c=>campaignStatus[c.status] || c.status));
    return scope;
  };
  function clearWorkspacePresentation() {
    workspaceGeneration++;
    refreshSequence++;
    overviewRequest++;
    profileRemoved=false;
    screens.reset();
    command.clear(); knowledge.reset(); workforce.reset(); accessPanel.reset(); portal.setContext(null); handoffDesk.reset(); weeklyReport.reset();
    changePoints.reset();
    state.clients=[]; state.brands=[]; state.campaigns=[];
    render([],[]);
    $('operations-panel').classList.add('hidden');
    clearOperations();
    $('workspace').classList.add('hidden');
    for (const form of document.querySelectorAll('#workspace-forms form,#workspace-form')) form.reset();
    unsaved.forget();
    delete $('workspace').dataset.loading;
    $('workspace-choice').classList.add('hidden');
  }
  function authLost() {
    clearWorkspacePresentation();
    state.token=null; state.tenantId=null; state.role=null; state.email=null; state.userId=null; state.memberships=[];
    delete document.body.dataset.access; delete document.body.dataset.role;
    $('workspace-select').replaceChildren(); $('who').textContent='Chưa đăng nhập';
    for (const id of ['onboarding','switch-account','verify-form']) $(id).classList.add('hidden');
    $('auth').classList.remove('hidden');
    msg('Phiên hoặc quyền truy cập đã thay đổi. Hãy đăng nhập lại để tiếp tục.',true);
  }
  async function changeMembership(me, membership) {
    if (!membership) {
      await session({...me,access_token:state.token},state.email);
      msg('Quyền truy cập workspace đã thay đổi.',true);
      return;
    }
    const lostProfile=document.body.dataset.access==='staff' && membership.role==='client_viewer';
    state.memberships=me.tenants;
    $('workspace-select').replaceChildren(...me.tenants.map(m=>new Option(m.organization_name,m.tenant_id)));
    $('workspace-choice').classList.toggle('hidden',me.tenants.length<2);
    // Keep the chosen tenant on a role change. A fresh login or explicit workspace switch resets this notice.
    await enter(state.token,membership,state.email,lostProfile);
  }
  // `pressed`: the person asked for it, so what they typed while it was loading is asked about before the panels are drawn again.
  const refresh = async (selected=null, pressed=false) => {
    workforce.pause();
    portal.select(selected);
    const tenantId = state.tenantId;
    const generation = workspaceGeneration;
    const sequence = ++refreshSequence;
    const dashboardTicket = ++overviewRequest;
    try {
      const me = await api('/api/me');
      if (generation !== workspaceGeneration || sequence !== refreshSequence) return;
      const membership = me.tenants.find(m=>m.tenant_id===tenantId);
      if (!membership || membership.role!==state.role) {
        await changeMembership(me,membership);
        return;
      }
      const [clients,brands,campaigns,actions,deliverables] = await Promise.all(
        ['clients','brands','campaigns','actions','deliverables'].map(n=>api(tenantPath(n)))
      );
      const go = !pressed || await unsaved.mayLeave({keeps:refreshKeeps});
      if (generation !== workspaceGeneration || sequence !== refreshSequence) return;
      if (!go) { await refreshWorkforce(tenantId); return; }
      state.clients=clients;state.brands=brands;state.campaigns=campaigns;
      const scope=render(actions,deliverables,pressed);
      await Promise.all([myWork.first(), dashboardTicket===overviewRequest ? showCommand({clients,brands,campaigns,deliverables}) : null, profileRemoved ? knowledge.permissionChanged() : knowledge.show({
        tenant: tenantId, actor: state.userId, role: state.role, mode: state.mode, campaigns,
        requestedBrand: document.body.dataset.screen==='knowledge' ? screens.params().get('brand') : null,
        organization: state.memberships.find(m => m.tenant_id === tenantId)?.organization_name || '',
        clients, brands
      }), operations(), refreshWorkforce(tenantId),portal.show(deliverables,campaigns,refresh,scope),handoffDesk.show(tenantId,state.role,scope,clients),weeklyReport.show(tenantId,state.role,campaigns,state.userId),
        changePoints.show(tenantId,state.role,undefined,scope),
        accessPanel.show(tenantId, state.role, clients, brands, campaigns,membership.organization_name)]);
    } catch (error) {
      if (generation !== workspaceGeneration || sequence !== refreshSequence) return;
      if ([401,403].includes(error.status)) { authLost(); return; }
      // A network or server fault or a rate limit says nothing about rights: text nobody agreed to drop stays.
      if ((error instanceof TypeError || error.status === 429 || error.status >= 500) && unsaved.unsaved().length) { workforce.reset(); throw error; }
      state.clients = []; state.brands = []; state.campaigns = [];
      render([], []);
      command.clear();
      $('operations-panel').classList.add('hidden'); clearOperations();
      knowledge.reset(); accessPanel.reset(); workforce.reset(); handoffDesk.reset(); weeklyReport.reset();
      changePoints.reset();
      $('review-panel').replaceChildren();
      throw error;
    }
  };
  function refreshWorkforce(tenant) {
    if (tenant !== state.tenantId) return;
    const campaigns=state.campaigns.map(c=>({...c,client_id:state.brands.find(b=>b.id===c.brand_id)?.client_id}));
    return workforce.show(tenant,state.role,campaigns,undefined,state.mode);
  }
  function showCommand(data) {
    if (document.hidden) { command.clear(); return; }
    return command.show({...data,tenant:state.tenantId,role:state.role,mode:state.mode,
      organization:state.memberships.find(m=>m.tenant_id===state.tenantId)?.organization_name,
      onRestricted:code=>[401,403].includes(code) ? authLost() : msg('Chiến dịch không còn hiển thị. Làm mới workspace để cập nhật.',true)});
  }
  async function refreshCommand() {
    const generation = workspaceGeneration, ticket = ++overviewRequest;
    const current = () => generation === workspaceGeneration && ticket === overviewRequest;
    if (document.body.dataset.access !== 'staff') return;
    const button=$('command-refresh');
    button.disabled=true;
    void myWork.load();
    try {
      const me = await api('/api/me');
      if (!current()) return;
      const membership = me.tenants.find(m=>m.tenant_id===state.tenantId);
      if (!membership || membership.role!==state.role) {
        await changeMembership(me,membership);
        return;
      }
      const result = await Promise.all(['clients','brands','campaigns','deliverables'].map(name=>api(tenantPath(name))));
      if (!current()) return;
      const [clients,brands,campaigns,deliverables]=result;
      await showCommand({clients,brands,campaigns,deliverables});
      if (!current() || !campaigns.length) return;
      const base=tenantPath('workforce');
      try {
        const [briefs,runs]=await Promise.all([api(base+'/briefs'),api(base+'/runs')]);
        if (current()) command.activity(state.tenantId,briefs,runs);
      } catch(error) {
        if (!current()) return;
        if ([401,403].includes(error.status)) { authLost(); return; }
        command.activity(state.tenantId,null,null);
      }
    } catch (error) {
      if (!current()) return;
      if ([401,403].includes(error.status)) { authLost(); return; }
      command.clear();
      if (!error.reference) msg('Chưa tải được dữ liệu điều hành. Hãy làm mới workspace.',true);
    } finally {
      if (current()) button.disabled=false;
    }
  }
  $('command-refresh').addEventListener('click',refreshCommand);
  document.addEventListener('visibilitychange',()=>{
    if (document.hidden && document.body.dataset.access==='staff') {
      overviewRequest++;
      refreshSequence++;
      command.clear();
    } else if (!document.hidden) void refreshCommand();
  });
  $('refresh').addEventListener('click', async () => {
    if (await unsaved.mayLeave({keeps:refreshKeeps})) refresh(null,true).catch(e=>msg(e.message, true));
  });
  $('campaigns-list').addEventListener('click', async event => {
    const button=event.target.closest('button[data-action]');if(!button)return;
    const id=button.dataset.id;
    if (!await unsaved.mayLeave({keeps:refreshKeeps})) return;
    button.disabled=true;
    try {
      if(button.dataset.action==='plan') {
        const result = await api(tenantPath(`campaigns/${id}/plan`),'POST');
        msg(`Tạo ${result.created_count} nhiệm vụ thuộc workflow. Đây là phân rã theo quy tắc, không phải kết quả AI.`);

      }
      await refresh();
    } catch(e) { msg(e.message,true); }
    finally {button.disabled=false;}
  });
})();
