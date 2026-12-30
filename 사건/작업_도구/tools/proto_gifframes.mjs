// 왼쪽 끝 → 오른쪽 끝 걷기 프레임을 PNG 로 뽑는다 (진짜 걷기 계산, 25fps = 프레임마다 1/50초씩 두 번)
import fs from 'node:fs'; import { open } from './proto_lib.mjs';
const D = '/private/tmp/claude-501/s/604077061137/scratchpad/proto_work/gif'; fs.rmSync(D, { recursive: true, force: true }); fs.mkdirSync(D, { recursive: true });
const { browser, page, errors } = await open('ab');
try {
  await page.evaluate(() => { const { play, stage } = window.proto; play.put(8, 130); play.row = 'side'; play.flip = false; play.draw(); const c = Object.assign(document.createElement('canvas'), { width: 640, height: 360 }); const g = c.getContext('2d'); let ms = 0; let still = 0; let n = 0; let end = 0; const log = []; window.shotNext = () => {
    if (end > 14) return null; const w = play.walker; for (let k = 0; k < 2; k++) { ms += 20; const go = n >= 10; const H = play.held; const set = (key, on) => (on ? H.add(key) : H.delete(key)); set('ArrowRight', go && w.x < 306); set('ArrowDown', go && w.x > 184 && w.y < 141.4); for (const [id, a] of Object.entries(stage.actors)) if (id !== 'det') a.breathe(ms); play.step(0.02); }
    if (n > 10 && w.speed === 0) end++; n++; log.push([+w.x.toFixed(1), +w.y.toFixed(1), +stage.rig.turn.toFixed(2)]); stage.render(); g.putImageData(new ImageData(stage.pipe.read(), 640, 360), 0, 0); return c.toDataURL('image/png'); }; window.walkLog = log; });
  let i = 0; for (;; i++) { const u = await page.evaluate(() => window.shotNext()); if (!u || i > 170) break; fs.writeFileSync(`${D}/${String(i).padStart(3, '0')}.png`, Buffer.from(u.split(',')[1], 'base64')); }
  const log = await page.evaluate(() => window.walkLog); console.log('프레임', i, `${(i * 0.04).toFixed(2)}초`, '끝', JSON.stringify(log[log.length - 1]), '중간', JSON.stringify(log.filter((_, k) => k % 14 === 0)), '오류', errors.length);
} finally { await browser.close(); }
