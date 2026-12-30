// 결과물: 시안_AB.png(가운데) + 시안_AB_시야변화.png(왼쪽 끝·가운데·오른쪽 끝 나란히)
import fs from 'node:fs'; import { open, save } from './proto_lib.mjs';
const D = '/Users/yubin/whiteout/design/3d_시안'; const { browser, page, errors } = await open('ab');
try {
  await save(page, `${D}/시안_AB.png`, { k: 2 });
  const [url, size] = await page.evaluate(() => {
    const { stage, play } = window.proto; const at = [[8, 130, '왼쪽 끝에 섰을 때'], [160, 150, '가운데'], [312, 150, '오른쪽 끝에 섰을 때']]; const [w, top, h, bar, gap] = [640, 48, 264, 44, 12]; const Z = [222, 84, 320, 176];   // 확대할 자리
    const c = Object.assign(document.createElement('canvas'), { width: w * 3 + gap * 4, height: bar + h + Z[3] * 2 + gap * 3 }); const g = c.getContext('2d'); g.fillStyle = '#1a1d27'; g.fillRect(0, 0, c.width, c.height); g.imageSmoothingEnabled = false; g.textBaseline = 'middle';
    at.forEach(([x, z, name], i) => { play.put(x, z); stage.render(); const s = Object.assign(document.createElement('canvas'), { width: 640, height: 360 }); s.getContext('2d').putImageData(new ImageData(stage.pipe.read(), 640, 360), 0, 0); const X = gap + i * (w + gap); const t = Math.round(stage.rig.turn);
      g.fillStyle = '#ffffff'; g.font = 'bold 24px Galmuri11'; g.fillText(name, X + 6, bar / 2 + 6); const q = g.measureText(name).width; g.fillStyle = '#aab4cc'; g.font = '24px Galmuri11'; g.fillText(t ? `시야 ${t < 0 ? '왼쪽' : '오른쪽'}으로 ${Math.abs(t)}°` : '시야 정면 0°', X + 24 + q, bar / 2 + 6);
      g.drawImage(s, 0, top, w, h, X, bar + gap, w, h); g.drawImage(s, ...Z, X, bar + h + gap * 2, Z[2] * 2, Z[3] * 2); });
    return [c.toDataURL('image/png'), [c.width, c.height]]; });
  fs.writeFileSync(`${D}/시안_AB_시야변화.png`, Buffer.from(url.split(',')[1], 'base64')); console.log(size, '오류', errors.length);
} finally { await browser.close(); }
