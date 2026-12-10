/* Summarize only the records already available to the current workspace reader. */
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
