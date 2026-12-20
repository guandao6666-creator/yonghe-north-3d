import * as THREE from 'three';

function makeCanvasTexture(size, drawFn, repeat = 1, isColor = true) {
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  drawFn(ctx, size);
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat, repeat);
  tex.anisotropy = 4;
  if (isColor) {
    tex.colorSpace = THREE.SRGBColorSpace;
  }
  tex.needsUpdate = true;
  return tex;
}

function createBrickTexture(base1, base2, mortar) {
  return makeCanvasTexture(256, (ctx, s) => {
    ctx.fillStyle = mortar;
    ctx.fillRect(0, 0, s, s);
    const rows = 12;
    const cols = 4;
    const rh = s / rows;
    const cw = s / cols;
    const gap = 2;
    let seed = 1337;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let r = 0; r < rows; r++) {
      const offset = (r % 2) * (cw * 0.5);
      for (let c = -1; c <= cols; c++) {
        const x = c * cw + offset;
        const y = r * rh;
        const t = rand();
        ctx.fillStyle = t > 0.5 ? base1 : base2;
        ctx.fillRect(x + gap * 0.5, y + gap * 0.5, cw - gap, rh - gap);
        // Subtle per-brick weathering tint
        ctx.fillStyle = `rgba(0,0,0,${(rand() * 0.14).toFixed(3)})`;
        ctx.fillRect(x + gap * 0.5, y + gap * 0.5, cw - gap, rh - gap);
      }
    }
  }, 0.55, true);
}

function createPaverTexture() {
  return makeCanvasTexture(256, (ctx, s) => {
    ctx.fillStyle = '#7b7974';
    ctx.fillRect(0, 0, s, s);
    const rows = 6;
    const cols = 4;
    const rh = s / rows;
    const cw = s / cols;
    let seed = 42;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let r = 0; r < rows; r++) {
      const off = (r % 2) * (cw * 0.5);
      for (let c = -1; c <= cols; c++) {
        const v = Math.floor(156 + rand() * 24);
        ctx.fillStyle = `rgb(${v},${v - 1},${v - 5})`;
        ctx.fillRect(c * cw + off + 1, r * rh + 1, cw - 2, rh - 2);
      }
    }
  }, 0.35, true);
}

function createNoiseTexture(c1, c2, repeat = 0.25, grain = 18) {
  return makeCanvasTexture(256, (ctx, s) => {
    ctx.fillStyle = c1;
    ctx.fillRect(0, 0, s, s);
    let seed = 99;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let i = 0; i < 650; i++) {
      const x = rand() * s;
      const y = rand() * s;
      const r = 4 + rand() * grain;
      ctx.fillStyle = c2;
      ctx.globalAlpha = 0.06 + rand() * 0.12;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }, repeat, true);
}

function createTurfTexture() {
  return makeCanvasTexture(256, (ctx, s) => {
    for (let i = 0; i < 4; i++) {
      ctx.fillStyle = i % 2 === 0 ? '#2f6d28' : '#3a7f30';
      ctx.fillRect(0, (s / 4) * i, s, s / 4);
    }
    let seed = 77;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let i = 0; i < 900; i++) {
      ctx.fillStyle = rand() > 0.5 ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.07)';
      ctx.fillRect(rand() * s, rand() * s, 2, 4);
    }
  }, 0.08, true);
}

function createRoofTarTexture() {
  return makeCanvasTexture(256, (ctx, s) => {
    ctx.fillStyle = '#383a3e';
    ctx.fillRect(0, 0, s, s);
    // Waterproof membrane seam bands
    ctx.fillStyle = 'rgba(20,22,25,0.45)';
    for (let x = 0; x < s; x += 42) {
      ctx.fillRect(x, 0, 3, s);
    }
    let seed = 2026;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let i = 0; i < 400; i++) {
      ctx.fillStyle = rand() > 0.5 ? 'rgba(95,98,104,0.10)' : 'rgba(15,17,20,0.12)';
      ctx.beginPath();
      ctx.arc(rand() * s, rand() * s, 6 + rand() * 18, 0, Math.PI * 2);
      ctx.fill();
    }
  }, 0.14, true);
}

function createBlackGraniteTexture() {
  return makeCanvasTexture(256, (ctx, s) => {
    ctx.fillStyle = '#272a2e';
    ctx.fillRect(0, 0, s, s);
    const rows = 4;
    const cols = 2;
    const rh = s / rows;
    const cw = s / cols;
    let seed = 8848;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const v = Math.floor(38 + rand() * 16);
        ctx.fillStyle = `rgb(${v},${v + 2},${v + 4})`;
        ctx.fillRect(c * cw + 1, r * rh + 1, cw - 2, rh - 2);
      }
    }
    for (let i = 0; i < 900; i++) {
      const shade = rand() > 0.5 ? 'rgba(120,126,134,0.08)' : 'rgba(12,14,16,0.14)';
      ctx.fillStyle = shade;
      const r = 1 + rand() * 6;
      ctx.fillRect(rand() * s, rand() * s, r, r);
    }
  }, 0.42, true);
}

export function enhanceCampusMaterials(root) {
  const texBrick = createBrickTexture('#7a2b24', '#63221d', '#494442');
  const texBrickDark = createBrickTexture('#682520', '#521d19', '#3f3b3a');
  const texPaver = createPaverTexture();
  const texLawn = createNoiseTexture('#386927', '#538a36', 0.14, 22);
  const texTurf = createTurfTexture();
  const texAsphalt = createNoiseTexture('#3a3c40', '#24262a', 0.35, 10);
  const texRoofTar = createRoofTarTexture();
  const texRoofGrey = createNoiseTexture('#7e807d', '#5c5e5c', 0.18, 20);
  const texTrack = createNoiseTexture('#8c2c24', '#6c201a', 0.40, 8);
  const texBlackGranite = createBlackGraniteTexture();

  const waterMaterials = [];
  const seen = new Set();

  root.traverse((obj) => {
    if (!obj.isMesh || !obj.material) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (seen.has(mat)) continue;
      seen.add(mat);
      const name = mat.name || '';

      if (name === 'Mat_RedBrick_Tile') {
        mat.map = texBrick;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.72;
      } else if (name === 'Mat_RedBrick_Dark') {
        mat.map = texBrickDark;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.78;
      } else if (name === 'Mat_Concrete_Light') {
        mat.map = texPaver;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.84;
      } else if (name === 'Mat_Lawn_Grass') {
        mat.map = texLawn;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.92;
      } else if (name === 'Mat_Turf_Green') {
        mat.map = texTurf;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.88;
      } else if (name === 'Mat_Asphalt') {
        mat.map = texAsphalt;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.90;
      } else if (name === 'Mat_Roof_Tar') {
        mat.map = texRoofTar;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.82;
      } else if (name === 'Mat_Roof_Grey') {
        mat.map = texRoofGrey;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.85;
      } else if (name === 'Mat_Track_Rubber') {
        mat.map = texTrack;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.85;
      } else if (name === 'Mat_Water_Pond' || name === 'Mat_Water_EastPond') {
        mat.color.setHex(name === 'Mat_Water_Pond' ? 0x183828 : 0x1e4327);
        mat.roughness = 0.08;
        mat.metalness = 0.25;
        waterMaterials.push(mat);
      } else if (name === 'Mat_Glass_Teal') {
        mat.color.setHex(0x163948);
        mat.roughness = 0.08;
        mat.metalness = 0.65;
      } else if (name === 'Mat_Gold_Sign') {
        mat.color.setHex(0xebb548);
        mat.roughness = 0.22;
        mat.metalness = 0.92;
      } else if (name === 'Mat_Gold_Calligraphy') {
        mat.color.setHex(0xefd38a);
        mat.roughness = 0.20;
        mat.metalness = 0.88;
      } else if (name === 'Mat_Gate_BlackGranite') {
        mat.map = texBlackGranite;
        mat.color.setHex(0xffffff);
        mat.roughness = 0.36;
        mat.metalness = 0.08;
      } else if (name === 'Mat_Flag_Red') {
        mat.color.setHex(0xffffff);
        mat.roughness = 0.78;
        mat.metalness = 0.0;
        mat.side = THREE.DoubleSide;
      } else if (name === 'Mat_Flag_Blue' || name === 'Mat_Flag_Yellow') {
        mat.side = THREE.DoubleSide;
      } else if (name === 'Mat_Dome_Metal') {
        mat.color.setHex(0xb8c2cc);
        mat.roughness = 0.30;
        mat.metalness = 0.65;
      } else if (name.startsWith('Mat_Foliage_')) {
        // Double-sided leaf blades so foliage never vanishes from below
        mat.side = THREE.DoubleSide;
      }
      mat.needsUpdate = true;
    }
  });

  return { waterMaterials };
}
