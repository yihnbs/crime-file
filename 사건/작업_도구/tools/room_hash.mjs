// 방 그림(인물 없이 640×360)의 지문을 찍는다. 고치기 전후가 같은지 볼 때 쓴다.
//   node room_hash.mjs "<주소 뒤에 붙일 것, 예: v=ab 또는 room=lobby>" [저장할 png]
import fs from 'node:fs';
import crypto from 'node:crypto';
import { launch } from './drive.mjs';
const [q = 'v=ab', file] = process.argv.slice(2); const BASE = process.env.BASE || 'http://127.0.0.1:8744';
const { browser, page, errors } = await launch();
try {
  await page.goto(`${BASE}/proto3d/index.html?${q}`);
  await page.waitForFunction(() => window.proto?.ready, null, { timeout: 30000 });
  const out = await page.evaluate(() => {
    const { room } = window.proto; room.run(false); const { alive, pipe } = room.set;
    alive.time = 0; alive.beat = -1; alive.step(0, null); room.dirty = true; room.draw();
    const px = pipe.read(); const c = Object.assign(document.createElement('canvas'), { width: 640, height: 360 }); c.getContext('2d').putImageData(new ImageData(px, 640, 360), 0, 0);
    return { url: c.toDataURL('image/png'), bytes: Array.from(px) };
  });
  console.log(q, crypto.createHash('md5').update(Buffer.from(out.bytes)).digest('hex'), 'errors', JSON.stringify(errors));
  if (file) fs.writeFileSync(file, Buffer.from(out.url.split(',')[1], 'base64'));
} finally { await browser.close(); }
