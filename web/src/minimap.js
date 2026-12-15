import { CAMPUS_BOUNDS, LANDMARKS } from './landmarks.js';

/**
 * Lightweight 2D Interactive Campus Minimap (Canvas)
 * Shows stylized campus zones, landmark pins, live player position + heading cone,
 * and supports click/tap-to-teleport!
 */
export function createMinimap(canvas, onTeleportPoint) {
  const ctx = canvas.getContext('2d');
  const W = canvas.width;
  const H = canvas.height;
  const pad = 10;

  const spanX = CAMPUS_BOUNDS.maxX - CAMPUS_BOUNDS.minX;
  const spanZ = CAMPUS_BOUNDS.maxZ - CAMPUS_BOUNDS.minZ;

  function worldToMap(wx, wz) {
    const u = (wx - CAMPUS_BOUNDS.minX) / spanX;
    const v = (wz - CAMPUS_BOUNDS.minZ) / spanZ; // minZ is North (top), maxZ is South (bottom)
    return [pad + u * (W - pad * 2), pad + v * (H - pad * 2)];
  }

  function mapToWorld(mx, my) {
    const u = (mx - pad) / (W - pad * 2);
    const v = (my - pad) / (H - pad * 2);
    return [
      CAMPUS_BOUNDS.minX + Math.max(0, Math.min(1, u)) * spanX,
      CAMPUS_BOUNDS.minZ + Math.max(0, Math.min(1, v)) * spanZ,
    ];
  }

  canvas.addEventListener('click', (e) => {
    const rect = canvas.getBoundingClientRect();
    const mx = ((e.clientX - rect.left) / rect.width) * W;
    const my = ((e.clientY - rect.top) / rect.height) * H;
    const [wx, wz] = mapToWorld(mx, my);
    if (onTeleportPoint) onTeleportPoint(wx, wz);
  });

  function drawBox(x1, yB1, x2, yB2, fill) {
    // yB is Blender Y; Three.js Z = -yB
    const [p1x, p1y] = worldToMap(x1, -yB2);
    const [p2x, p2y] = worldToMap(x2, -yB1);
    ctx.fillStyle = fill;
    ctx.fillRect(p1x, p1y, Math.max(2, p2x - p1x), Math.max(2, p2y - p1y));
  }

  function render(playerPos, yaw) {
    ctx.clearRect(0, 0, W, H);

    // Background turf & subtle frame
    ctx.fillStyle = '#18241d';
    ctx.fillRect(0, 0, W, H);

    // Key campus zones (schematic blueprint)
    drawBox(-180, -45, 80, -10, '#2c3036');       // Beihuan Road
    drawBox(-15, 0, 15, 92, '#4a4e54');           // Entry Plaza + Flag Plaza
    drawBox(-12, 115, 8, 445, '#464a50');         // Central N-S Avenue
    drawBox(-60, 10, -28, 38, '#1d5b49');         // West Heart Pond
    drawBox(30, 8, 68, 38, '#1d5b49');            // East Heart Pond
    drawBox(-162, 140, -90, 278, '#7a2b25');      // 300m Running Track
    drawBox(-152, 158, -100, 260, '#2e6a32');     // Track Infield
    drawBox(-168, 42, -88, 128, '#266a68');       // SW Sports Courts
    drawBox(-72, 92, 72, 162, '#9e3830');         // Dexin + Teaching Complex
    drawBox(8, 215, 68, 345, '#9e3830');          // South & North Canteens
    drawBox(-74, 215, -14, 378, '#8d352e');       // Central Dorms
    drawBox(8, 355, 68, 448, '#8d352e');          // East Dorms + Mini Pitch

    // Landmark pins
    for (const lm of LANDMARKS) {
      if (lm.id === 'aerial-view') continue;
      const [lx, ly] = worldToMap(lm.pos[0], lm.pos[2]);
      ctx.fillStyle = 'rgba(245, 200, 102, 0.85)';
      ctx.beginPath();
      ctx.arc(lx, ly, 2.5, 0, Math.PI * 2);
      ctx.fill();
    }

    // Player heading cone + bright dot
    const [px, py] = worldToMap(playerPos.x, playerPos.z);
    // In Three.js forward = (-sin(yaw), -cos(yaw)) in (X, Z) => on minimap (dx, dy) = (-sin(yaw), -cos(yaw))
    const angle = Math.atan2(-Math.cos(yaw), -Math.sin(yaw));
    ctx.save();
    ctx.translate(px, py);
    ctx.rotate(angle);
    ctx.fillStyle = 'rgba(255, 215, 110, 0.35)';
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, 18, -0.45, 0.45);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    ctx.fillStyle = '#ffd56b';
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(px, py, 4.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }

  return { render };
}
