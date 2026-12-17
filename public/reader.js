const reader = document.querySelector('.reader');
let size = 22;
function resize(change) {
  size = Math.max(16, Math.min(46, size + change));
  reader.style.setProperty('--read-size', size + 'px');
  document.querySelector('#size').textContent = size + ' px';
  document.querySelector('#smaller').disabled = size === 16;
  document.querySelector('#larger').disabled = size === 46;
}
document.querySelector('#smaller').onclick = () => resize(-2);
document.querySelector('#larger').onclick = () => resize(2);
document.querySelector('#theme').onclick = event => {
  const dark = document.body.classList.toggle('dark-reader');
  event.currentTarget.setAttribute('aria-pressed', String(dark));
};
async function activateRecording() {
  try {
    const response = await fetch('/media/presentation.mp4', {method: 'HEAD'});
    if (!response.ok || !response.headers.get('content-type')?.startsWith('video/')) return;
    const video = document.createElement('video');
    video.controls = true;
    video.playsInline = true;
    video.preload = 'metadata';
    video.poster = '/media/presentation-poster.jpg?v=61908123f0';
    video.src = '/media/presentation.mp4';
    video.setAttribute('aria-label', 'Hamilton Pinto’s Mercury CRM walkthrough');
    document.querySelector('#video-status').replaceWith(video);
  } catch { /* Keep the recording-ready frame while the media is unavailable. */ }
}
activateRecording();

