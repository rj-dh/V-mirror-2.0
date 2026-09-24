const video = document.getElementById('webcam');
const outputFrame = document.getElementById('outputFrame');
const captureBtn = document.getElementById('captureBtn');
const clothButtons = document.getElementById('clothButtons');
const gallery = document.getElementById('gallery');
const hiddenCanvas = document.createElement('canvas');
const hiddenCtx = hiddenCanvas.getContext('2d');
let selectedCloth = 'shirt1';
let streaming = false;
let clothes = [];

async function fetchClothes() {
  const response = await fetch('/clothes');
  const data = await response.json();
  clothes = data.items;
  renderClothButtons();
}

function renderClothButtons() {
  clothButtons.innerHTML = '';
  clothes.forEach(item => {
    const button = document.createElement('button');
    button.className = 'cloth-button';
    button.textContent = item.label;
    button.dataset.id = item.id;
    if (item.id === selectedCloth) button.classList.add('active');
    button.addEventListener('click', () => {
      selectedCloth = item.id;
      document.querySelectorAll('.cloth-button').forEach(el => el.classList.remove('active'));
      button.classList.add('active');
    });
    clothButtons.appendChild(button);
  });
}

async function initWebcam() {
  const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 720, height: 520 }, audio: false });
  video.srcObject = stream;
  await video.play();
  streaming = true;
  hiddenCanvas.width = video.videoWidth;
  hiddenCanvas.height = video.videoHeight;
  requestAnimationFrame(processFrame);
}

async function processFrame() {
  if (!streaming) return;
  hiddenCtx.drawImage(video, 0, 0, hiddenCanvas.width, hiddenCanvas.height);
  const frameData = hiddenCanvas.toDataURL('image/jpeg', 0.75);

  try {
    const response = await fetch('/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ frame: frameData, cloth: selectedCloth }),
    });
    const payload = await response.json();
    if (payload.frame) {
      outputFrame.src = payload.frame;
    }
  } catch (error) {
    console.error('Processing error', error);
  }

  requestAnimationFrame(processFrame);
}

captureBtn.addEventListener('click', () => {
  if (!outputFrame.src) return;
  const image = new Image();
  image.src = outputFrame.src;
  image.onload = () => {
    const snapshotCanvas = document.createElement('canvas');
    snapshotCanvas.width = image.naturalWidth;
    snapshotCanvas.height = image.naturalHeight;
    snapshotCanvas.getContext('2d').drawImage(image, 0, 0);
    const snapshot = snapshotCanvas.toDataURL('image/png');
    const thumb = document.createElement('img');
    thumb.src = snapshot;
    gallery.prepend(thumb);
  };
});

window.addEventListener('load', async () => {
  await fetchClothes();
  await initWebcam();
});
