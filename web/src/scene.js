import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { enhanceCampusMaterials } from './textures.js';

const LIGHTING_PRESETS = {
  afternoon: {
    skyTop: 0x2d6cb4,
    skyHorizon: 0xcbe2f5,
    fogColor: 0xcfe2f2,
    fogNear: 210,
    fogFar: 620,
    sunColor: 0xfff4e0,
    sunIntensity: 2.6,
    sunPos: [140, 175, 115],
    hemiSky: 0x9ec9f5,
    hemiGround: 0x605446,
    hemiIntensity: 0.95,
    exposure: 1.05,
  },
  sunset: {
    skyTop: 0x24345c,
    skyHorizon: 0xf4a261,
    fogColor: 0xe9a978,
    fogNear: 180,
    fogFar: 560,
    sunColor: 0xff9b54,
    sunIntensity: 2.8,
    sunPos: [-190, 58, 70],
    hemiSky: 0xffb88c,
    hemiGround: 0x3b2c35,
    hemiIntensity: 0.85,
    exposure: 1.02,
  },
};

function createSkyDome() {
  const geo = new THREE.SphereGeometry(900, 32, 20);
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      topColor: { value: new THREE.Color(LIGHTING_PRESETS.afternoon.skyTop) },
      horizonColor: { value: new THREE.Color(LIGHTING_PRESETS.afternoon.skyHorizon) },
    },
    vertexShader: `
      varying vec3 vWorldPos;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform vec3 topColor;
      uniform vec3 horizonColor;
      varying vec3 vWorldPos;
      void main() {
        float h = normalize(vWorldPos).y;
        float t = pow(max(h, 0.0), 0.55);
        vec3 col = mix(horizonColor, topColor, t);
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  return new THREE.Mesh(geo, mat);
}

// Objects to ignore when building walking collision boxes
const NON_COLLIDER_RE =
  /Ground|Road|Plaza|Lawn|Track|Pond|Water|Lotus|Tree|Shrub|Lamp|Bollard|Sphere|Sign|Text|Plaque|Slogan|Flag|Yield|Car|EBike|Solar|RoofTank|Planter|Pocket|Arch|Dome|Pergola|Tower|Connector|GlassLink|Telecom|Floodlight|Fence|Rostrum|Bleacher|Kindergarten|Parking|Court/i;

export function createCampusScene(container) {
  const isMobile = /Mobi|Android|iPhone|iPad/i.test(navigator.userAgent) || window.innerWidth < 820;

  const renderer = new THREE.WebGLRenderer({
    antialias: !isMobile,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isMobile ? 1.5 : 2));
  renderer.setSize(container.clientWidth, container.clientHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = LIGHTING_PRESETS.afternoon.exposure;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(
    LIGHTING_PRESETS.afternoon.fogColor,
    LIGHTING_PRESETS.afternoon.fogNear,
    LIGHTING_PRESETS.afternoon.fogFar
  );

  // Subtle environment reflections for gold signage, glass & metallic dome
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.45;
  pmrem.dispose();

  const camera = new THREE.PerspectiveCamera(
    60,
    container.clientWidth / container.clientHeight,
    0.2,
    1200
  );

  const sky = createSkyDome();
  scene.add(sky);

  // Primary directional sun + hemisphere sky/ground bounce
  const sun = new THREE.DirectionalLight(0xfff4e0, 2.6);
  sun.position.set(140, 175, 115);
  sun.castShadow = true;
  const shadowRes = isMobile ? 1024 : 2048;
  sun.shadow.mapSize.set(shadowRes, shadowRes);
  sun.shadow.camera.near = 20;
  sun.shadow.camera.far = 650;
  const d = 240;
  sun.shadow.camera.left = -d;
  sun.shadow.camera.right = d;
  sun.shadow.camera.top = d;
  sun.shadow.camera.bottom = -d;
  sun.shadow.bias = -0.0005;
  sun.target.position.set(-20, 0, -160);
  scene.add(sun);
  scene.add(sun.target);

  const hemi = new THREE.HemisphereLight(0x9ec9f5, 0x605446, 0.95);
  scene.add(hemi);

  let currentPreset = 'afternoon';
  function setLightingPreset(name) {
    const p = LIGHTING_PRESETS[name];
    if (!p) return;
    currentPreset = name;
    sky.material.uniforms.topColor.value.setHex(p.skyTop);
    sky.material.uniforms.horizonColor.value.setHex(p.skyHorizon);
    scene.fog.color.setHex(p.fogColor);
    scene.fog.near = p.fogNear;
    scene.fog.far = p.fogFar;
    sun.color.setHex(p.sunColor);
    sun.intensity = p.sunIntensity;
    sun.position.set(...p.sunPos);
    hemi.color.setHex(p.hemiSky);
    hemi.groundColor.setHex(p.hemiGround);
    hemi.intensity = p.hemiIntensity;
    renderer.toneMappingExposure = p.exposure;
  }

  const colliders = [];
  let waterMaterials = [];

  function loadCampusModel(onProgress) {
    return new Promise((resolve, reject) => {
      const draco = new DRACOLoader();
      draco.setDecoderPath('./draco/');
      draco.setDecoderConfig({ type: 'wasm' });

      const loader = new GLTFLoader();
      loader.setDRACOLoader(draco);

      loader.load(
        './models/campus.glb',
        (gltf) => {
          const root = gltf.scene;
          const res = enhanceCampusMaterials(root);
          waterMaterials = res.waterMaterials;

          root.traverse((obj) => {
            if (!obj.isMesh) return;
            const n = obj.name || '';
            const isGroundLike = /Ground|Road|Plaza|Lawn|Track|Pond|Water|Court|Kindergarten|Parking/i.test(n);
            obj.receiveShadow = true;
            obj.castShadow = !isGroundLike && !/Lotus|Sign|Text|Plaque/i.test(n);

            // Build simplified horizontal AABB colliders for solid buildings
            if (!NON_COLLIDER_RE.test(n)) {
              obj.updateWorldMatrix(true, false);
              const box = new THREE.Box3().setFromObject(obj);
              const size = new THREE.Vector3();
              box.getSize(size);
              if (size.y > 2.5 && size.x > 2.5 && size.z > 2.5 && box.min.y < 2.2) {
                colliders.push(box);
              }
            }
          });

          scene.add(root);
          draco.dispose();
          resolve({ root, colliders });
        },
        (evt) => {
          if (onProgress && evt.total > 0) {
            onProgress(Math.min(1, evt.loaded / evt.total));
          }
        },
        (err) => reject(err)
      );
    });
  }

  function onResize() {
    const w = container.clientWidth;
    const h = container.clientHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  }
  window.addEventListener('resize', onResize);

  function updateEnvironment(elapsed) {
    // Subtle organic shimmer on water surfaces
    for (const wm of waterMaterials) {
      wm.roughness = 0.07 + Math.sin(elapsed * 1.4) * 0.015;
    }
  }

  return {
    scene,
    camera,
    renderer,
    colliders,
    loadCampusModel,
    setLightingPreset,
    getLightingPreset: () => currentPreset,
    updateEnvironment,
  };
}
