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
