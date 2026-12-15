import * as THREE from 'three';
import { CAMPUS_BOUNDS } from './landmarks.js';

const EYE_HEIGHT = 1.75;
const WALK_SPEED = 7.2;
const FLY_SPEED = 24.0;
const SPRINT_MULT = 2.15;
const PLAYER_RADIUS = 0.65;

export function createExplorerControls(camera, domElement, colliders, onModeChange) {
  let mode = 'walk'; // 'walk' | 'fly'
  let yaw = 0;
  let pitch = 0;
  let walkBobPhase = 0;

  const keys = new Set();
  const velocity = new THREE.Vector3();
  const forward = new THREE.Vector3();
  const right = new THREE.Vector3();
  const joyVec = { x: 0, y: 0 }; // x: strafe (-1..1), y: forward (-1..1)

  // Smooth teleport transition state
  let tween = null;

  function setLookAt(posArr, targetArr) {
    camera.position.set(posArr[0], posArr[1], posArr[2]);
    const dir = new THREE.Vector3(
      targetArr[0] - posArr[0],
      targetArr[1] - posArr[1],
      targetArr[2] - posArr[2]
    ).normalize();
    yaw = Math.atan2(-dir.x, -dir.z);
    pitch = Math.asin(THREE.MathUtils.clamp(dir.y, -0.98, 0.98));
    applyOrientation();
  }

  function applyOrientation() {
    const euler = new THREE.Euler(pitch, yaw, 0, 'YXZ');
    camera.quaternion.setFromEuler(euler);
  }

  function setMode(nextMode) {
    mode = nextMode;
    if (mode === 'walk' && camera.position.y > EYE_HEIGHT + 0.2) {
      camera.position.y = EYE_HEIGHT;
    } else if (mode === 'fly' && camera.position.y < 8) {
      camera.position.y = Math.max(camera.position.y, 12);
    }
    if (onModeChange) onModeChange(mode);
  }

  function toggleMode() {
    setMode(mode === 'walk' ? 'fly' : 'walk');
  }

  function teleportTo(landmark) {
    const startPos = camera.position.clone();
    const endPos = new THREE.Vector3(...landmark.pos);
    const dir = new THREE.Vector3(
      landmark.lookAt[0] - landmark.pos[0],
      landmark.lookAt[1] - landmark.pos[1],
      landmark.lookAt[2] - landmark.pos[2]
    ).normalize();
    const endYaw = Math.atan2(-dir.x, -dir.z);
    const endPitch = Math.asin(THREE.MathUtils.clamp(dir.y, -0.98, 0.98));

    // Shortest angular delta for yaw
    let dyaw = endYaw - yaw;
    while (dyaw > Math.PI) dyaw -= Math.PI * 2;
    while (dyaw < -Math.PI) dyaw += Math.PI * 2;

    if (landmark.mode && landmark.mode !== mode) {
      mode = landmark.mode;
      if (onModeChange) onModeChange(mode);
    }

    tween = {
      t: 0,
      duration: 0.85,
      startPos,
      endPos,
      startYaw: yaw,
      dyaw,
      startPitch: pitch,
      endPitch,
    };
  }

  // --- Keyboard ---
  window.addEventListener('keydown', (e) => {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
    keys.add(e.code);
    if (e.code === 'KeyF') {
      toggleMode();
    }
  });
  window.addEventListener('keyup', (e) => {
    keys.delete(e.code);
  });

  // --- Mouse drag & optional Pointer Lock ---
  let isPointerDragging = false;
  let lastMouseX = 0;
  let lastMouseY = 0;

  domElement.addEventListener('mousedown', (e) => {
    if (e.button !== 0) return;
    tween = null;
    isPointerDragging = true;
    lastMouseX = e.clientX;
    lastMouseY = e.clientY;
  });

  window.addEventListener('mouseup', () => {
    isPointerDragging = false;
  });

  window.addEventListener('mousemove', (e) => {
    if (document.pointerLockElement === domElement) {
      tween = null;
      yaw -= e.movementX * 0.0022;
      pitch = THREE.MathUtils.clamp(pitch - e.movementY * 0.0022, -Math.PI * 0.47, Math.PI * 0.47);
      applyOrientation();
    } else if (isPointerDragging) {
      const dx = e.clientX - lastMouseX;
      const dy = e.clientY - lastMouseY;
      lastMouseX = e.clientX;
      lastMouseY = e.clientY;
      yaw -= dx * 0.0032;
      pitch = THREE.MathUtils.clamp(pitch - dy * 0.0032, -Math.PI * 0.47, Math.PI * 0.47);
      applyOrientation();
    }
  });

  // Double-click canvas on desktop to engage immersive Pointer Lock
  domElement.addEventListener('dblclick', () => {
    if (document.pointerLockElement !== domElement && domElement.requestPointerLock) {
      domElement.requestPointerLock();
    }
  });

  // Mouse wheel adjusts height in Fly mode or gentle forward nudge in Walk mode
  domElement.addEventListener(
    'wheel',
    (e) => {
      tween = null;
      if (mode === 'fly') {
        camera.position.y = THREE.MathUtils.clamp(
          camera.position.y + e.deltaY * 0.04,
          3.0,
          CAMPUS_BOUNDS.maxY
        );
      }
    },
    { passive: true }
  );

  // --- Touch Look (canvas swipe, multi-touch safe) ---
  let lookTouchId = null;
  let lastTouchX = 0;
  let lastTouchY = 0;

  domElement.addEventListener(
    'touchstart',
    (e) => {
      tween = null;
      if (lookTouchId === null && e.changedTouches.length > 0) {
        const t = e.changedTouches[0];
        lookTouchId = t.identifier;
        lastTouchX = t.clientX;
        lastTouchY = t.clientY;
      }
    },
    { passive: true }
  );

  domElement.addEventListener(
    'touchmove',
    (e) => {
      for (const t of e.changedTouches) {
        if (t.identifier === lookTouchId) {
          const dx = t.clientX - lastTouchX;
          const dy = t.clientY - lastTouchY;
          lastTouchX = t.clientX;
          lastTouchY = t.clientY;
          yaw -= dx * 0.0042;
          pitch = THREE.MathUtils.clamp(pitch - dy * 0.0042, -Math.PI * 0.46, Math.PI * 0.46);
          applyOrientation();
          break;
        }
      }
    },
    { passive: true }
  );

  const endLookTouch = (e) => {
    for (const t of e.changedTouches) {
      if (t.identifier === lookTouchId) {
        lookTouchId = null;
        break;
      }
    }
  };
  domElement.addEventListener('touchend', endLookTouch, { passive: true });
  domElement.addEventListener('touchcancel', endLookTouch, { passive: true });

  // --- Virtual Thumb Joystick binding (Mobile) ---
  function bindJoystick(baseEl, knobEl) {
    if (!baseEl || !knobEl) return;
    let joyTouchId = null;
    const maxR = 42;

    const updateStick = (clientX, clientY) => {
      const rect = baseEl.getBoundingClientRect();
      const cx = rect.left + rect.width * 0.5;
      const cy = rect.top + rect.height * 0.5;
      let dx = clientX - cx;
      let dy = clientY - cy;
      const dist = Math.hypot(dx, dy);
      if (dist > maxR) {
        dx = (dx / dist) * maxR;
        dy = (dy / dist) * maxR;
      }
      knobEl.style.transform = `translate(${dx}px, ${dy}px)`;
      joyVec.x = dx / maxR;
      joyVec.y = -dy / maxR;
    };

    const resetStick = () => {
      joyTouchId = null;
      joyVec.x = 0;
      joyVec.y = 0;
      knobEl.style.transform = 'translate(0px, 0px)';
    };

    baseEl.addEventListener(
      'touchstart',
      (e) => {
        e.stopPropagation();
        tween = null;
        if (joyTouchId === null && e.changedTouches.length > 0) {
          const t = e.changedTouches[0];
          joyTouchId = t.identifier;
          updateStick(t.clientX, t.clientY);
        }
      },
      { passive: true }
    );

    baseEl.addEventListener(
      'touchmove',
      (e) => {
        e.stopPropagation();
        for (const t of e.changedTouches) {
          if (t.identifier === joyTouchId) {
            updateStick(t.clientX, t.clientY);
            break;
          }
        }
      },
      { passive: true }
    );

    baseEl.addEventListener('touchend', (e) => {
      for (const t of e.changedTouches) {
        if (t.identifier === joyTouchId) resetStick();
      }
    });
    baseEl.addEventListener('touchcancel', resetStick);
  }

  function collidesAt(x, z) {
    for (let i = 0; i < colliders.length; i++) {
      const b = colliders[i];
      if (
        x + PLAYER_RADIUS > b.min.x &&
        x - PLAYER_RADIUS < b.max.x &&
        z + PLAYER_RADIUS > b.min.z &&
        z - PLAYER_RADIUS < b.max.z
      ) {
        return true;
      }
    }
    return false;
  }

  function update(dt) {
    const safeDt = Math.min(dt, 0.05);

    if (tween) {
      tween.t += safeDt / tween.duration;
      const u = Math.min(1, tween.t);
      const ease = 1 - Math.pow(1 - u, 3);
      camera.position.lerpVectors(tween.startPos, tween.endPos, ease);
      yaw = tween.startYaw + tween.dyaw * ease;
      pitch = THREE.MathUtils.lerp(tween.startPitch, tween.endPitch, ease);
      applyOrientation();
      if (u >= 1) tween = null;
      return;
    }

    let moveF = joyVec.y;
    let moveR = joyVec.x;
    let moveU = 0;

    if (keys.has('KeyW') || keys.has('ArrowUp')) moveF += 1;
    if (keys.has('KeyS') || keys.has('ArrowDown')) moveF -= 1;
    if (keys.has('KeyD') || keys.has('ArrowRight')) moveR += 1;
    if (keys.has('KeyA') || keys.has('ArrowLeft')) moveR -= 1;
    if (mode === 'fly') {
      if (keys.has('Space') || keys.has('KeyE')) moveU += 1;
      if (keys.has('KeyC') || keys.has('KeyQ') || keys.has('ControlLeft')) moveU -= 1;
    }

    const len = Math.hypot(moveF, moveR);
    if (len > 1) {
      moveF /= len;
      moveR /= len;
    }

    const sprint = keys.has('ShiftLeft') || keys.has('ShiftRight') ? SPRINT_MULT : 1.0;
    const baseSpeed = (mode === 'fly' ? FLY_SPEED : WALK_SPEED) * sprint;

    forward.set(-Math.sin(yaw), 0, -Math.cos(yaw));
    right.set(Math.cos(yaw), 0, -Math.sin(yaw));

    const targetVx = (forward.x * moveF + right.x * moveR) * baseSpeed;
    const targetVz = (forward.z * moveF + right.z * moveR) * baseSpeed;
    const targetVy = mode === 'fly' ? moveU * baseSpeed * 0.75 : 0;

    const damp = 1 - Math.exp(-12 * safeDt);
    velocity.x += (targetVx - velocity.x) * damp;
    velocity.z += (targetVz - velocity.z) * damp;
    velocity.y += (targetVy - velocity.y) * damp;

    const nextX = THREE.MathUtils.clamp(camera.position.x + velocity.x * safeDt, CAMPUS_BOUNDS.minX, CAMPUS_BOUNDS.maxX);
    const nextZ = THREE.MathUtils.clamp(camera.position.z + velocity.z * safeDt, CAMPUS_BOUNDS.minZ, CAMPUS_BOUNDS.maxZ);

    if (mode === 'walk') {
      // Smooth wall-sliding collision check on X and Z independently
      if (!collidesAt(nextX, camera.position.z)) {
        camera.position.x = nextX;
      }
      if (!collidesAt(camera.position.x, nextZ)) {
        camera.position.z = nextZ;
      }
      const horizSpeed = Math.hypot(velocity.x, velocity.z);
      if (horizSpeed > 0.35) {
        walkBobPhase += safeDt * (sprint > 1 ? 11.5 : 8.0);
      }
      const bob = horizSpeed > 0.35 ? Math.sin(walkBobPhase) * 0.045 : 0;
      camera.position.y += (EYE_HEIGHT + bob - camera.position.y) * Math.min(1, safeDt * 12);
    } else {
      camera.position.x = nextX;
      camera.position.z = nextZ;
      camera.position.y = THREE.MathUtils.clamp(
        camera.position.y + velocity.y * safeDt,
        2.5,
        CAMPUS_BOUNDS.maxY
      );
    }
  }

  return {
    setLookAt,
    setMode,
    toggleMode,
    getMode: () => mode,
    getYaw: () => yaw,
    teleportTo,
    bindJoystick,
    update,
  };
}
