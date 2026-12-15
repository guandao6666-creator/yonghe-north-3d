/**
 * Curated alumni check-in landmarks for 固始县永和高级中学（北永和 / 校本部）
 * Coordinate mapping from Blender (X, Y, Z_up) -> Three.js (X, Z_up, -Y)
 */
export const LANDMARKS = [
  {
    id: 'main-gate',
    name: '南大门',
    subtitle: '固始永和高级中学 · 校门广场',
    icon: '🏛',
    mode: 'walk',
    pos: [0, 1.75, 22],
    lookAt: [0, 4.2, -12],
  },
  {
    id: 'dexin-plaza',
    name: '德馨楼广场',
    subtitle: '升旗广场 · 永怀梦想 和衷共济',
    icon: '🏫',
    mode: 'walk',
    pos: [0, 1.75, -52],
    lookAt: [0, 12.5, -98],
  },
  {
    id: 'heart-pond',
    name: '西心形湖',
    subtitle: '荷塘柳岸 · 青春记忆',
    icon: '💚',
    mode: 'walk',
    pos: [-23, 1.75, -24],
    lookAt: [-46, 2.2, -23],
  },
  {
    id: 'zhixing-wing',
    name: '知行楼连廊',
    subtitle: '红砖连廊 · 书声琅琅',
    icon: '📚',
    mode: 'walk',
    pos: [18, 1.75, -126],
    lookAt: [42, 8.5, -152],
  },
  {
    id: 'running-track',
    name: '300米跑道',
    subtitle: '红白跑道 · 主席台与篮球场',
    icon: '🏃',
    mode: 'walk',
    pos: [-98, 1.75, -172],
    lookAt: [-136, 3.2, -214],
  },
  {
    id: 'north-canteen',
    name: '日上餐饮',
    subtitle: '北食堂与中轴林荫大道',
    icon: '🍜',
    mode: 'walk',
    pos: [-4, 1.75, -278],
    lookAt: [28, 7.5, -320],
  },
  {
    id: 'aerial-view',
    name: '全景鸟瞰',
    subtitle: '高空俯瞰北永和全貌',
    icon: '🕊',
    mode: 'fly',
    pos: [12, 82, 74],
    lookAt: [-15, 6, -135],
  },
];

// Campus world bounds in Three.js coordinates (x_three = x_blender, z_three = -y_blender)
export const CAMPUS_BOUNDS = {
  minX: -195,
  maxX: 95,
  minZ: -465, // North edge (y_blender ~ 465)
  maxZ: 55,   // South edge (Beihuan Road y_blender ~ -55)
  minY: 1.72,
  maxY: 145,
};

export function findNearestLandmark(pos) {
  let best = LANDMARKS[0];
  let bestD = Infinity;
  for (const lm of LANDMARKS) {
    if (lm.id === 'aerial-view') continue;
    const dx = pos.x - lm.pos[0];
    const dz = pos.z - lm.pos[2];
    const d = dx * dx + dz * dz;
    if (d < bestD) {
      bestD = d;
      best = lm;
    }
  }
  return pos.y > 22 ? LANDMARKS[LANDMARKS.length - 1] : best;
}
