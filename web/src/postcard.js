/**
 * Alumni Check-in Postcard Composer
 * Captures the live WebGL canvas and composites an elegant shareable souvenir postcard
 * with school emblem header, landmark location, and check-in date.
 */
export function captureCheckinPostcard(webglCanvas, landmark, lightingPreset) {
  const outW = 1440;
  const outH = 960;
  const pad = 36;
  const footerH = 144;

  const canvas = document.createElement('canvas');
  canvas.width = outW;
  canvas.height = outH;
  const ctx = canvas.getContext('2d');

  // Warm cream archival postcard paper background
  ctx.fillStyle = '#f8f5ef';
  ctx.fillRect(0, 0, outW, outH);

  // Subtle gold hairline border
  ctx.strokeStyle = 'rgba(155, 45, 36, 0.28)';
  ctx.lineWidth = 2;
  ctx.strokeRect(14, 14, outW - 28, outH - 28);

  // Draw 3D viewport frame (center-cropped to cover cleanly)
  const imgX = pad;
  const imgY = pad;
  const imgW = outW - pad * 2;
  const imgH = outH - pad - footerH;

  const srcW = webglCanvas.width;
  const srcH = webglCanvas.height;
  const srcAspect = srcW / srcH;
  const dstAspect = imgW / imgH;

  let sx = 0, sy = 0, sw = srcW, sh = srcH;
  if (srcAspect > dstAspect) {
    sw = srcH * dstAspect;
    sx = (srcW - sw) * 0.5;
  } else {
    sh = srcW / dstAspect;
    sy = (srcH - sh) * 0.5;
  }

  ctx.save();
  ctx.beginPath();
  ctx.roundRect(imgX, imgY, imgW, imgH, 10);
  ctx.clip();
  ctx.drawImage(webglCanvas, sx, sy, sw, sh, imgX, imgY, imgW, imgH);

  // Subtle cinematic bottom vignette inside photo
  const grad = ctx.createLinearGradient(0, imgY + imgH - 120, 0, imgY + imgH);
  grad.addColorStop(0, 'rgba(0,0,0,0)');
  grad.addColorStop(1, 'rgba(20,10,10,0.42)');
  ctx.fillStyle = grad;
  ctx.fillRect(imgX, imgY + imgH - 120, imgW, 120);

  // Corner badge inside photo
  const moodLabel = lightingPreset === 'sunset' ? '🌅 金色黄昏' : '☀ 晴朗午后';
  ctx.fillStyle = 'rgba(130, 32, 26, 0.82)';
  ctx.beginPath();
  ctx.roundRect(imgX + 22, imgY + 20, 148, 36, 18);
  ctx.fill();
  ctx.fillStyle = '#fff5dc';
  ctx.font = '600 18px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText(moodLabel, imgX + 40, imgY + 44);
  ctx.restore();

  // Footer typography
  const baseY = imgY + imgH + 48;
  ctx.fillStyle = '#7e221b';
  ctx.font = '700 32px "STSong", "SimSun", "Noto Serif SC", serif';
  ctx.fillText('固始县永和高级中学 · 校友云返校', pad + 4, baseY);

  ctx.fillStyle = '#5c524a';
  ctx.font = '500 20px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText(`📍 打卡地标：${landmark.name}（${landmark.subtitle}）`, pad + 4, baseY + 42);

  // Right side date & school motto stamp
  const now = new Date();
  const dateStr = `${now.getFullYear()}.${String(now.getMonth() + 1).padStart(2, '0')}.${String(now.getDate()).padStart(2, '0')}`;
  ctx.textAlign = 'right';
  ctx.fillStyle = '#9e2a22';
  ctx.font = '700 22px "STSong", "SimSun", serif';
  ctx.fillText('永怀梦想 · 和衷共济', outW - pad - 4, baseY - 2);

  ctx.fillStyle = '#82776e';
  ctx.font = '500 18px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText(`北永和 3D 校园漫游 · ${dateStr}`, outW - pad - 4, baseY + 42);

  return canvas.toDataURL('image/png');
}
