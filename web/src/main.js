import * as THREE from 'three';
import { createCampusScene } from './scene.js';
import { createExplorerControls } from './controls.js';
import { createMinimap } from './minimap.js';
import { captureCheckinPostcard } from './postcard.js';
import { LANDMARKS, findNearestLandmark } from './landmarks.js';

const container = document.getElementById('canvas-container');
const splash = document.getElementById('splash');
const progressFill = document.getElementById('progress-fill');
const loadingText = document.getElementById('loading-text');
const btnEnter = document.getElementById('btn-enter');
const locationLabel = document.getElementById('location-label');
const btnLighting = document.getElementById('btn-lighting');
const btnMode = document.getElementById('btn-mode');
const btnPhoto = document.getElementById('btn-photo');
const btnHelp = document.getElementById('btn-help');
const reticle = document.getElementById('reticle');
const dock = document.getElementById('landmark-dock');
const postcardModal = document.getElementById('postcard-modal');
const postcardImg = document.getElementById('postcard-img');
const btnDownloadPostcard = document.getElementById('btn-download-postcard');
const btnCloseModal = document.getElementById('btn-close-modal');
const helpModal = document.getElementById('help-modal');
const btnCloseHelp = document.getElementById('btn-close-help');

const campus = createCampusScene(container);

function updateModeButton(mode) {
  btnMode.textContent = mode === 'fly' ? '🕊 自由航拍' : '🚶 第一人称步行';
}

const controls = createExplorerControls(
  campus.camera,
  campus.renderer.domElement,
  campus.colliders,
  updateModeButton
);

controls.bindJoystick(
  document.getElementById('joystick-base'),
  document.getElementById('joystick-knob')
);

// Start at iconic Main Gate looking into Dexin Building
let activeLandmark = LANDMARKS[0];
controls.setLookAt(activeLandmark.pos, activeLandmark.lookAt);

// Build landmark teleport dock
const lmButtons = new Map();
for (const lm of LANDMARKS) {
  const btn = document.createElement('button');
  btn.className = 'lm-btn' + (lm.id === activeLandmark.id ? ' active' : '');
  btn.textContent = `${lm.icon} ${lm.name}`;
  btn.addEventListener('click', () => {
    activeLandmark = lm;
    controls.teleportTo(lm);
    setActiveDock(lm.id);
    locationLabel.textContent = `📍 当前位置：${lm.name}`;
  });
  dock.appendChild(btn);
  lmButtons.set(lm.id, btn);
}

function setActiveDock(id) {
  for (const [k, b] of lmButtons.entries()) {
    b.classList.toggle('active', k === id);
  }
}

// Interactive minimap (click anywhere on map to teleport smoothly)
const minimap = createMinimap(document.getElementById('minimap'), (wx, wz) => {
  const y = controls.getMode() === 'fly' ? Math.max(campus.camera.position.y, 18) : 1.75;
  controls.teleportTo({
    pos: [wx, y, wz],
    lookAt: [wx, y - 0.5, wz - 25],
    mode: controls.getMode(),
  });
});

// Top HUD buttons
btnLighting.addEventListener('click', () => {
  const next = campus.getLightingPreset() === 'afternoon' ? 'sunset' : 'afternoon';
  campus.setLightingPreset(next);
  btnLighting.textContent = next === 'sunset' ? '🌅 金色黄昏' : '☀ 晴朗午后';
});

btnMode.addEventListener('click', () => {
  controls.toggleMode();
});

btnPhoto.addEventListener('click', () => {
  // Ensure fresh frame before capture
  campus.renderer.render(campus.scene, campus.camera);
  const nearest = findNearestLandmark(campus.camera.position);
  const dataUrl = captureCheckinPostcard(
    campus.renderer.domElement,
    nearest,
    campus.getLightingPreset()
  );
  postcardImg.src = dataUrl;
  btnDownloadPostcard.href = dataUrl;
  btnDownloadPostcard.download = `永和高中-${nearest.name}-打卡明信片.png`;
  postcardModal.hidden = false;
  if (document.pointerLockElement && document.exitPointerLock) {
    document.exitPointerLock();
  }
});

btnCloseModal.addEventListener('click', () => {
  postcardModal.hidden = true;
});
postcardModal.addEventListener('click', (e) => {
  if (e.target === postcardModal) postcardModal.hidden = true;
});

btnHelp.addEventListener('click', () => {
  helpModal.hidden = false;
});
btnCloseHelp.addEventListener('click', () => {
  helpModal.hidden = true;
});
helpModal.addEventListener('click', (e) => {
  if (e.target === helpModal) helpModal.hidden = true;
});

btnEnter.addEventListener('click', () => {
  splash.classList.add('hidden');
});

document.addEventListener('pointerlockchange', () => {
  reticle.hidden = document.pointerLockElement !== campus.renderer.domElement;
});

// Load campus GLB
campus
  .loadCampusModel((pct) => {
    const p = Math.round(pct * 100);
    progressFill.style.width = `${Math.max(8, p)}%`;
    loadingText.textContent = `正在加载 3D 校园模型… ${p}%`;
  })
  .then(() => {
    progressFill.style.width = '100%';
    loadingText.textContent = '北永和 3D 校园加载完成！';
    btnEnter.hidden = false;
  })
  .catch((err) => {
    console.error('Campus model load error:', err);
    loadingText.textContent = '模型加载失败，请刷新重试。';
  });

// Main animation loop
const clock = new THREE.Clock();
let lastLocCheck = 0;

function animate() {
  requestAnimationFrame(animate);
  const dt = clock.getDelta();
  const elapsed = clock.elapsedTime;

  controls.update(dt);
  campus.updateEnvironment(elapsed);
  campus.renderer.render(campus.scene, campus.camera);
  minimap.render(campus.camera.position, controls.getYaw());

  // Update nearest landmark label every 0.4s
  if (elapsed - lastLocCheck > 0.4) {
    lastLocCheck = elapsed;
    const nearest = findNearestLandmark(campus.camera.position);
    if (nearest.id !== activeLandmark.id) {
      activeLandmark = nearest;
      locationLabel.textContent = `📍 当前位置：${nearest.name}`;
      setActiveDock(nearest.id);
    }
  }
}

animate();
