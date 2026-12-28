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

function labelCampaignRow(button,title,campaignId,campaigns) {
  const label=document.createElement('span');
  label.className='workspace-row-label';
  label.textContent=title;
  const campaign=campaigns.find(c=>c.id===campaignId);
  if(campaign){
    const detail=document.createElement('small');
    const sameName=campaigns.some(c=>c.id!==campaign.id && c.name===campaign.name);
    detail.textContent=sameName?campaign.name+' · '+campaign.id.slice(0,8):campaign.name;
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
