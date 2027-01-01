/* Summarize only the records already available to the current workspace reader. */
// Display only. Commands and navigation always use full IDs. Expand a shared prefix
// for every matching record, independent of the order in which the API returns it.
function workspaceCodes(ids) {
  const prefixes=new Map();
  for(const id of new Set(ids)) {
    const key=id.slice(0,8);
    prefixes.set(key,(prefixes.get(key)||0)+1);
  }
  return id=>prefixes.get(id.slice(0,8))>1?id:id.slice(0,8);
}

// Labels are rebuilt from the current membership's roster on every refresh.
// Only full IDs select a document, a campaign or a review.
function deliveryScope({clients,brands,campaigns,role},docs) {
  const byId=rows=>new Map(rows.map(row=>[row.id,row]));
  const customers=byId(clients), products=byId(brands), documents=byId(docs);
  const labels=new Map(), counts=new Map(), code=workspaceCodes(campaigns.map(c=>c.id));
  for(const campaign of campaigns){
    const brand=products.get(campaign.brand_id), client=customers.get(brand?.client_id);
    const name=[client?.name,brand?.name,campaign.name].filter(Boolean).join(' · ');
    labels.set(campaign.id,name);
    counts.set(name,(counts.get(name)||0)+1);
  }
  function campaign(id) {
    const name=labels.get(id);
    if(!name)return 'Chiến dịch ' + id;
    return counts.get(name)>1 ? name+' · '+code(id) : name;
  }
  const documentCode=workspaceCodes(docs.map(d=>d.id));
  function document(row) {
    const id=row.deliverable_id || row.id;
    const campaignId=row.campaign_id || documents.get(id)?.campaign_id;
    const ref='Bản '+(documents.has(id)?documentCode(id):id);
    return role==='client_viewer' || !campaignId ? ref : campaign(campaignId)+' · '+ref;
  }
  return {campaign,document};
}

function labelCampaignRow(button,title,campaignId,campaigns,scope) {
  const label=document.createElement('span');
  label.className='workspace-row-label';
  label.textContent=title;
  if(!scope){
    const campaign=campaigns.find(c=>c.id===campaignId);
    if(campaign){
      const sameName=campaigns.some(c=>c.id!==campaign.id && c.name===campaign.name);
      scope=sameName?campaign.name+' · '+campaign.id.slice(0,8):campaign.name;
    }
  }
  if(scope){
    const detail=document.createElement('small');
    detail.textContent=scope;
    label.append(detail);
  }
  button.replaceChildren(label);
}
function workspaceTone(stage) {
  if (['Đã qua QA','Hoàn tất','Đã nhận brief','Đã bàn giao'].includes(stage)) return 'done';
  if (['Chờ QA','Cần sửa','Chờ brief'].includes(stage)) return 'attention';
  if (['Đã lập kế hoạch','Đang triển khai'].includes(stage)) return 'active';
  return 'neutral';
}

function showWorkspaceDistribution(host, title, stages) {
  const figure = document.createElement('figure');
  figure.className = 'workspace-distribution';
  const heading = document.createElement('figcaption');
  heading.textContent = title;
  const count = document.createElement('strong');
  count.textContent = stages.length;
  heading.append(count);
  figure.append(heading);
  const groups = new Map();
  for (const stage of stages) groups.set(stage, (groups.get(stage) || 0) + 1);
  if (groups.size) {
    const track = document.createElement('div');
    track.className = 'distribution-track';
    track.setAttribute('aria-hidden','true');
    const legend = document.createElement('ul');
    for (const [stage, quantity] of groups) {
      const segment = document.createElement('span');
      segment.dataset.tone = workspaceTone(stage);
      segment.style.flexGrow = quantity;
      track.append(segment);
      const key = document.createElement('li');
      key.dataset.tone = segment.dataset.tone;
      key.textContent = stage + ' · ' + quantity;
      legend.append(key);
    }
    figure.append(track, legend);
  }
  host.prepend(figure);
}
