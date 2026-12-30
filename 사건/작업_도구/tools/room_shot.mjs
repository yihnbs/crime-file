// 3D 장소 하나를 찍는다 (인물 포함, 1280×720).
//   node room_shot.mjs "<room=lobby&at=100,120>" <out.png> [x,y,w,h 잘라낼 곳] [배율]
//   환경변수 HOT=<조사 지점 id> 를 주면 그 물건의 테두리를 켜고, FOCUS=<id> 면 다가간 구도로 찍는다
import { chromium } from 'playwright';
const [q, file, clip, scale = '1'] = process.argv.slice(2); const BASE = process.env.BASE || 'http://127.0.0.1:8744';
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: +scale });
const errors = []; page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.text().slice(0, 400)); }); page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}\n${(e.stack || '').split('\n').slice(0, 4).join('\n')}`));
try {
  const t0 = Date.now(); await page.goto(`${BASE}/proto3d/index.html?${q}`);
  await page.waitForFunction(() => window.proto?.ready, null, { timeout: 30000 });
  const ms = Date.now() - t0;
  await page.addStyleTag({ content: 'nav,#tip{display:none!important}' + (process.env.PROMPT ? '' : '#prompt{display:none!important}') });
  await page.evaluate(async ({ hot, focus, time }) => {
    const { room, world } = window.proto; room.run(false); const { alive } = room.set;
    alive.time = time; alive.beat = -1; alive.step(0, null);
    if (hot) { room.shine({ id: hot, power: 1 }); }
    if (focus) { world.face(focus); room.focus(focus, 'look'); for (let i = 0; i < 40; i++) { room.lens.step(0.02); } room.set.pipe.look(...room.lens.now); room.shine({ id: focus, power: 1 }); }
    room.dirty = true; room.draw();
  }, { hot: process.env.HOT || null, focus: process.env.FOCUS || null, time: +(process.env.TIME || 0) });
  await page.waitForTimeout(120);
  const c = clip ? clip.split(',').map(Number) : null;
  await page.screenshot({ path: file, ...(c ? { clip: { x: c[0], y: c[1], width: c[2], height: c[3] } } : {}) });
  const info = await page.evaluate(() => { const r = window.proto.room.set.pipe.renderer.info; return { calls: r.render.calls, tris: r.render.triangles }; });
  console.log(q, 'ms', ms, JSON.stringify(info), errors.length ? `\n문제: ${errors.join('\n')}` : '');
} catch (e) { console.log('실패', e.message.split('\n')[0], '\n', errors.join('\n')); } finally { await browser.close(); }
