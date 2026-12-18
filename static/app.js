const form = document.querySelector('#downloadForm');
const urlInput = document.querySelector('#videoUrl');
const statusBox = document.querySelector('#status');
const preview = document.querySelector('#preview');
const modes = [...document.querySelectorAll('.mode')];
let mode = 'video';
let currentInfo = null;

modes.forEach(button => button.addEventListener('click', () => {
  modes.forEach(item => item.classList.toggle('active', item === button));
  mode = button.dataset.mode;
}));

document.querySelector('#pasteBtn').addEventListener('click', async () => {
  try {
    urlInput.value = await navigator.clipboard.readText();
    urlInput.focus();
    setStatus('Link pasted. Ready when you are.', 'success');
  } catch {
    urlInput.focus();
    setStatus('Clipboard access is unavailable. Paste your link into the field.', '');
  }
});

function setStatus(message, type = '') {
  statusBox.textContent = message;
  statusBox.className = `status ${type}`;
}

async function postJSON(path, payload) {
  const response = await fetch(path, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
  return data;
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  const url = urlInput.value.trim();
  if (!url) return;
  const button = form.querySelector('.download-btn');
  button.disabled = true;
  button.querySelector('span').textContent = 'Checking link…';
  preview.classList.add('hidden');
  setStatus('Connecting to TikTok and checking your video…', 'loading');
  try {
    currentInfo = await postJSON('/api/info', {url});
    document.querySelector('#previewTitle').textContent = currentInfo.title || 'TikTok video';
    document.querySelector('#previewCreator').textContent = currentInfo.creator ? `by ${currentInfo.creator}` : '';
    const image = document.querySelector('#previewImage');
    if (currentInfo.thumbnail) { image.src = currentInfo.thumbnail; image.hidden = false; } else image.hidden = true;
    preview.classList.remove('hidden');
    setStatus('Video found. Preparing your download…', 'success');
    button.querySelector('span').textContent = 'Downloading…';
    const response = await fetch('/api/download', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({url, mode})});
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.error || 'Download failed. Please try another link.');
    }
    const blob = await response.blob();
    const disposition = response.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename\*?=(?:UTF-8''|\")?([^;\"]+)/i);
    const filename = match ? decodeURIComponent(match[1].replaceAll('"','')) : `astri-tiktok-${mode}.${mode === 'audio' ? 'm4a' : 'mp4'}`;
    const objectUrl = URL.createObjectURL(blob);
    const anchor = document.createElement('a'); anchor.href = objectUrl; anchor.download = filename; document.body.appendChild(anchor); anchor.click(); anchor.remove();
    setTimeout(() => URL.revokeObjectURL(objectUrl), 30000);
    setStatus('Your file is ready — the download should start automatically.', 'success');
  } catch (error) {
    setStatus(error.message, 'error');
  } finally {
    button.disabled = false;
    button.querySelector('span').textContent = 'Get download';
  }
});
