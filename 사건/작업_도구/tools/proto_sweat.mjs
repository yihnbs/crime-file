// 식은땀 네 박자를 3배로 확대해서 2D/3D 나란히. 인자: 저장 이름
import fs from 'node:fs';
import { begin, put, sleep, OUT } from './proto_game.mjs';
const shots = [];
for (const map of ['3d', '2d']) {
  const { browser, page } = await begin({ map }); await sleep(3000);
  await page.evaluate(async () => { const s = (await import('/js/stage.js')).view().world; Object.assign(s.who('boss'), { x: 140, y: 147, flip: true }); s.patrol = { to: 'home', wait: 99 }; });
  await put(page, 170, 160, 'side', true, 900);
  const at = await page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); const s = v.world.who('sua'); if (v.set) { const [x, y] = v.set.rig.project(s.x, 0, s.y); return [x * 2, y * 2]; } return [(0.5 + ((s.x - 160) * 1.5) / 640) * 1280, (0.5 + ((s.y - 90) * 1.5) / 360) * 720]; });
  for (let i = 0; i < 4; i++) { shots.push((await page.screenshot({ clip: { x: Math.round(at[0]) - 60, y: Math.round(at[1]) - 125, width: 160, height: 140 } })).toString('base64')); await sleep(210); }
  if (map === '3d') {
    const h = await page.evaluate((shots) => null, null);
  }
  if (map === '2d') { await page.setContent(`<body style="margin:0;background:#222;display:grid;grid-template-columns:repeat(4,320px);gap:6px;width:1300px">${shots.map((s) => `<img src="data:image/png;base64,${s}" style="width:320px;height:280px;image-rendering:pixelated">`).join('')}</body>`); await page.setViewportSize({ width: 1300, height: 580 }); await sleep(200); await page.screenshot({ path: `${OUT}/${process.argv[2] || 'sweat'}.png` }); }
  await browser.close();
}
