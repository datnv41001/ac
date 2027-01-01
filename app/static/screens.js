/* Only the active membership may resolve a deep link. Identifiers in a URL
   select an already authorized option, never a new API resource. */
function createWorkspaceScreens(onHistoryScope,onCampaignPlan) {
  const el = id => document.getElementById(id);
  const setupChoices=el('workspace-forms').querySelectorAll('.settings-picker button');
  function selectSetup(id) {
    for(const choice of setupChoices) {
      const target=choice.getAttribute('aria-controls');
      choice.setAttribute('aria-pressed',String(target===id));
      el(target).hidden=target!==id;
    }
  }
  for(const choice of setupChoices) choice.onclick=()=>selectSetup(choice.getAttribute('aria-controls'));
  selectSetup('client-form');
  const legacy = {'#command-center':'overview','#knowledge-title':'knowledge','#campaigns-list':'campaigns',
    '#workspace-forms':'settings','#workforce-panel':'workforce','#review-panel':'reviews','#deliverables-list':'deliverables',
    '#client-form':'settings','#brand-form':'settings','#campaign-form':'settings','#onboarding':'account'};
  let tenant = '', role = '', mode = '', screen = '', revoked = false, onContext = null;
  const parse = () => {
    const [path, query] = location.hash.slice(1).split('?');
    return {view: path.startsWith('/') ? path.slice(1) : legacy[location.hash], params: new URLSearchParams(query)};
  };
  const preferred = () => role === 'client_viewer' ? 'reviews' : 'overview';
  const allowed = view => {
    if (!view) return false;
    if (role === 'client_viewer') return ['reviews','workforce','account','support','support-ops','commercial','quotes','contracts','influence'].includes(view);
    if (view === 'operations') return ['admin','owner'].includes(role) && mode === 'agency';
    if (view === 'settings' && role === 'viewer') return false;
    return [...document.querySelectorAll('a[data-route]')].some(a=>a.dataset.route===view);
  };
  function url(view, params, workspace=tenant) {
    const next = new URL(location.href);
    params = new URLSearchParams(params);
    if(view!=='campaigns')params.delete('area');
    if(view!=='deliverables')for(const key of ['translations','document','locale','translation'])params.delete(key);
    if (view!=='reviews' || next.searchParams.get('workspace')!==workspace) next.searchParams.delete('review');
    next.searchParams.set('workspace',workspace);
    const query = params.toString();
    next.hash = '/' + view + (query ? '?' + query : '');
    return next;
  }
  function write(next, replace) {
    if (location.href !== next.href) history[replace ? 'replaceState':'pushState'](null,'',next);
    const query=next.hash.includes('?') ? next.hash.slice(next.hash.indexOf('?')) : '';
    for(const link of document.querySelectorAll('a[data-route]')) link.setAttribute('href','#/'+link.dataset.route+query);
  }
  function closeMenus() {
    document.querySelectorAll('.tool-popover:popover-open').forEach(menu=>menu.hidePopover());
    if (el('menu-toggle').getAttribute('aria-expanded') === 'true') el('menu-close').click();
  }
  // Jump only to rendered controls. A shortcut never changes the selected campaign
  // or opens a report, and never makes a request on behalf of the user.
  const jumpMenu=el('section-menu'), jumpTrigger=el('section-trigger');
  function clearJumps() {
    if(jumpMenu.matches(':popover-open')) jumpMenu.hidePopover();
    jumpMenu.replaceChildren();
  }
  function filterJumps(title,buttons) {
    // Work only on the currently rendered labels, never on hidden or server-side data.
    const fold=text=>text.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'').replaceAll('đ','d');
    const options=buttons.map(button=>({button,name:fold(button.textContent)}));
    const search=document.createElement('input'), result=document.createElement('p');
    search.type='search';
    search.placeholder='Tìm mục trong trang';
    search.setAttribute('aria-label',search.placeholder);
    search.autocomplete='off';
    search.maxLength=80;
    search.enterKeyHint='go';
    result.setAttribute('role','status');
    title.after(search,result);
    search.oninput=()=>{
      const phrase=fold(search.value.trim()).replace(/\s+/g,' ');
      let found=0;
      for(const {button,name} of options) {
        button.hidden=!name.includes(phrase);
        if(!button.hidden)found++;
      }
      result.textContent=!found?'Không tìm thấy mục.':search.value.trim()?found+' mục':'';
    };
    search.onkeydown=event=>{
      if(event.isComposing)return;
      if(event.key==='Escape'){
        event.preventDefault();
        clearJumps();
        jumpTrigger.focus();
      } else if(event.key==='Enter' || event.key==='ArrowDown'){
        event.preventDefault();
        const matches=buttons.filter(button=>!button.hidden);
        if(event.key==='Enter' && matches.length===1)matches[0].click();
        else matches[0]?.focus();
      }
    };
  }
  jumpMenu.addEventListener('beforetoggle', event=>{
    if(event.newState!=='open') return;
    jumpMenu.replaceChildren();
    const title=document.createElement('h3');
    title.textContent='Đến mục trong trang';
    jumpMenu.append(title);
    const targets=document.querySelectorAll(
      '#workspace > section[data-screen] :is(h2,h3)[id], #desk-outcomes > summary, #desk-revops > summary, #desk-forecast > summary');
    for(const target of targets){
      const pane=target.closest('[data-screen]');
      if(!pane || pane.dataset.screen!==screen || !target.getClientRects().length) continue;
      if(target.tagName!=='SUMMARY' && target!==pane.querySelector('h2,h3')) continue;
      const button=document.createElement('button');
      button.type='button';
      button.textContent=target.textContent.trim();
      if(!button.textContent) continue;
      button.onclick=()=>{
        clearJumps();
        if(!target.isConnected || !target.getClientRects().length || pane.dataset.screen!==screen){
          jumpTrigger.focus();
          return;
        }
        if(!target.hasAttribute('tabindex') && target.tagName!=='SUMMARY') target.tabIndex=-1;
        target.focus({preventScroll:true});
        target.scrollIntoView({block:'center',behavior:'instant'});
      };
      jumpMenu.append(button);
    }
    const buttons=[...jumpMenu.querySelectorAll('button')];
    if(!buttons.length)title.textContent='Chưa có mục nào để chuyển đến.';
    if(buttons.length>4)filterJumps(title,buttons);
  });
  jumpMenu.addEventListener('toggle',event=>{
    if(event.newState==='closed') jumpMenu.replaceChildren();
  });
  function draw(view, focus=false) {
    clearJumps();
    jumpTrigger.hidden=role==='client_viewer' || !['campaigns','commercial','knowledge'].includes(view);
    screen = view;
    document.body.dataset.screen = view;
    const title=document.querySelector('a[data-route="'+view+'"]')?.getAttribute('aria-label');
    document.title=(title ? title+' · ' : '')+'AMC';
    el('workspace-location').textContent=title || '';
    el('workspace-location').hidden=!title;
    for(const pane of document.querySelectorAll('[data-screen]:not(body)')){
      const notice=revoked && pane.id==='knowledge-panel';
      pane.classList.toggle('screen-off',pane.dataset.screen!==view && !notice);
    }
    for(const link of document.querySelectorAll('a[data-route]')){
      if(link.dataset.route===view) link.setAttribute('aria-current','page'); else link.removeAttribute('aria-current');
    }
    el('toolbar-brand-choice').hidden = screen!=='overview' || role==='client_viewer';
    if (focus) {
      closeMenus();
      const pane=[...document.querySelectorAll('[data-screen]:not(body)')].find(p=>p.dataset.screen===view && p.getClientRects().length);
      if(pane){pane.tabIndex=-1; pane.focus({preventScroll:true});}
      window.scrollTo({top:0,behavior:'instant'});
    }
  }
  function navigate(view, {replace=false,focus=true,params=parse().params}={}) {
    if(!tenant) return;
    const target=allowed(view) ? view : preferred();
    write(url(target,params),replace);
    draw(target,focus);
    if(target==='reviews')document.dispatchEvent(new CustomEvent('amc-open-reviews',{detail:{history:replace}}));
    if(target==='campaigns')onCampaignPlan?.(parse().params);
    if(target==='knowledge') document.dispatchEvent(new CustomEvent('amc-open-brand',{detail:parse().params.get('brand')}));
    if(target==='overview') onContext?.(parse().params);
  }
  function enter(membership, lost=false) {
    const loc = new URL(location.href);
    const matches=loc.searchParams.get('workspace') === membership.tenant_id;
    const requestedSetup=[...setupChoices].find(choice=>'#'+choice.getAttribute('aria-controls')===loc.hash);
    selectSetup(matches && requestedSetup ? requestedSetup.getAttribute('aria-controls') : 'client-form');
    for(const form of el('workspace-forms').querySelectorAll('form'))form.reset();
    const link=parse();
    tenant=membership.tenant_id; role=membership.role; mode=membership.mode; revoked=lost; onContext=null;
    const target=(matches && allowed(link.view)) ? link.view : (matches && loc.searchParams.has('review')?'reviews':preferred());
    write(url(target,matches && role!=='client_viewer' ? link.params : new URLSearchParams()),true);
    el('scope-trigger').hidden=false; el('refresh').hidden=false;
    el('scope-label').textContent=membership.organization_name || 'Không gian làm việc';
    document.body.dataset.workspaceMode=mode;
    draw(target);
  }
  function reset() {
    clearJumps();jumpTrigger.hidden=true;
    tenant=role=screen=''; revoked=false; onContext=null;
    delete document.body.dataset.screen; delete document.body.dataset.workspaceMode;
    el('scope-trigger').hidden=true; el('refresh').hidden=true; el('scope-label').textContent='Không gian làm việc';
    el('toolbar-brand').replaceChildren(); el('toolbar-brand-choice').hidden=true;
    document.querySelectorAll('.screen-off').forEach(p=>p.classList.remove('screen-off'));
    document.title='AMC | AI Marketing & Sales Company';
    el('workspace-location').hidden=true;
    el('workspace-location').textContent='';
    for(const link of document.querySelectorAll('a[data-route]')){
      link.setAttribute('href','#/'+link.dataset.route);
      link.removeAttribute('aria-current');
    }
    closeMenus();
  }
  function context(brand,campaign,replace=true,area) {
    if (!tenant || role==='client_viewer') return;
    const params = new URLSearchParams();
    if (brand) params.set('brand',brand);
    if (campaign) params.set('campaign',campaign);
    const previous=parse().params;
    if(screen==='deliverables' && previous.has('translations')){
      for(const key of ['translations','document','locale','translation'])if(previous.has(key))params.set(key,previous.get(key));
    }
    if (area===undefined && previous.get('campaign')===campaign) area=previous.get('area');
    if (area && screen==='campaigns') params.set('area',area);
    write(url(screen,params),replace);
  }
  document.addEventListener('amc-brand-selection',event=>{
    const previous=parse().params.get('brand');
    if (screen==='knowledge' && tenant===event.detail.tenant && previous && previous!==event.detail.brand)
      context(event.detail.brand,'');
  });
  document.addEventListener('click',event=>{
    const link=event.target.closest('a[href^="#"]');
    if(!link || !tenant || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const target=link.dataset.route || legacy[link.hash];
    if(!target) return;
    event.preventDefault(); navigate(target);
    if(legacy[link.hash]){
      const targetEl=el(link.hash.slice(1));
      if(targetEl?.matches('#workspace-forms form')) selectSetup(targetEl.id);
      if (targetEl?.id==='campaign-form'){
        const brand=parse().params.get('brand'), select=el('campaign-brand');
        if(brand && [...select.options].some(option=>option.value===brand)) select.value=brand;
      }
      const focus=targetEl?.querySelector('input:not([disabled])') || targetEl;
      focus?.focus();
    }
  });
  window.addEventListener('popstate',()=>{
    if(!tenant) return;
    const requested=new URL(location.href).searchParams.get('workspace');
    if (requested && requested!==tenant && onHistoryScope(requested)) return;
    const parsed=parse();
    navigate(parsed.view,{replace:true});
    if(screen!=='overview') onContext?.(parsed.params);
  });
  return {enter,reset,navigate,context,params:()=>parse().params,bindContext:fn=>{onContext=fn;},
    switching(id){ closeMenus();write(url(screen || preferred(),new URLSearchParams(),id),false); }};
}
