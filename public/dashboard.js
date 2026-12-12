const tabs = [...document.querySelectorAll('[data-tab]')];
function showPanel() {
  const requested = new URLSearchParams(location.search).get('tab');
  const active = tabs.some(tab => tab.dataset.tab === requested) ? requested : 'overview';
  for (const tab of tabs) {
    if (tab.dataset.tab === active) tab.setAttribute('aria-current', 'page');
    else tab.removeAttribute('aria-current');
  }
  for (const panel of document.querySelectorAll('[data-panel]')) {
    panel.hidden = panel.dataset.panel !== active;
  }
}
showPanel();
window.addEventListener('popstate', showPanel);
for (const tab of tabs) {
  tab.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    history.pushState(null, '', tab.href);
    showPanel();
  });
}
function filterPrompts() {
  const stage = document.querySelector('#stage').value;
  const priority = document.querySelector('#priority').value;
  let count = 0;
  for (const row of document.querySelectorAll('#questions tbody tr')) {
    row.hidden = Boolean((stage && row.cells[3].textContent !== stage) ||
                         (priority && row.cells[5].textContent !== priority));
    if (!row.hidden) count++;
  }
  document.querySelector('#count').textContent = count + (count === 1 ? ' prompt' : ' prompts');
  document.querySelector('#empty').hidden = count > 0;
}
document.querySelector('#stage').onchange = filterPrompts;
document.querySelector('#priority').onchange = filterPrompts;
async function activateRecording() {
  try {
    const response = await fetch('/media/presentation.mp4', {method: 'HEAD'});
    if (!response.ok || !response.headers.get('content-type')?.startsWith('video/')) return;
    const video = document.createElement('video');
    video.controls = true;
    video.playsInline = true;
    video.preload = 'metadata';
    video.poster = '/media/presentation-poster.jpg';
    video.src = '/media/presentation.mp4';
    video.setAttribute('aria-label', 'Hamilton Pinto’s Mercury CRM walkthrough');
    document.querySelector('#recording').replaceChildren(video);
  } catch { /* Keep the recording-ready frame while the media is unavailable. */ }
}
activateRecording();
