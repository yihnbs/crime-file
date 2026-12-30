// 시안을 켜지 않았을 때 방이 예전과 한 점도 다르지 않은지: 시간을 멈추고 그려서 방·인물 층을 통째로 비교
import { launch } from './drive.mjs'; import { createHash } from 'crypto';
const grab = async (url) => { const { browser, page, errors } = await launch(); await page.goto(url + '?map=3d'); const got = {};
  await page.evaluate(async () => { const s = await import('/js/stage.js'); if (window.game instanceof HTMLElement) await s.start({ place: 'office', x: 160, y: 140, row: 'down', flip: false }); });
  for (const id of ['office', 'lobby', 'gukbap', 'ward', 'hall']) got[id] = await page.evaluate(async (id) => {
    const s = await import('/js/stage.js'); const { PLACES } = await import('/js/places.js'); await s.reopen(id, { x: 160, y: 150, row: 'down', flip: false }); const v = s.view(); v.frozen = true;
    for (const p of v.world.people) { const n = PLACES[id].npcs.find((q) => q.id === p.id); if (n) { p.x = n.x; p.y = n.y; } p.col = 0; p.up = false; }
    const a = v.set.alive; a.time = 0; a.beat = -1; a.step(0.01, null); v.set.mark(v.set.spots[0]); v.pipe.mCompose.uniforms.uGlow.value = 0.6; v.dirty = true; v.draw();
    const pack = (u8) => { let t = ''; for (let i = 0; i < u8.length; i += 8192) t += String.fromCharCode(...u8.subarray(i, i + 8192)); return btoa(t); };
    const room = v.pipe.read(); const c = new Uint8Array(1280 * 720 * 4); v.pipe.renderer.readRenderTargetPixels(v.pipe.castOut, 0, 0, 1280, 720, c); const r = [pack(room), pack(c)]; v.frozen = false; return r;
  }, id);
  await browser.close(); return { got, errors }; };
const [a, b] = await Promise.all([grab('http://localhost:8737/'), grab('http://localhost:8735/')]);
for (const id of Object.keys(a.got)) { const r = [0, 1].map((i) => { const [p, q] = [a.got[id][i], b.got[id][i]].map((t) => Buffer.from(t, 'base64')); let n = 0; let lit = 0; for (let k = 0; k < p.length; k += 4) { if (p[k] !== q[k] || p[k + 1] !== q[k + 1] || p[k + 2] !== q[k + 2] || p[k + 3] !== q[k + 3]) n++; if (p[k] + p[k + 1] + p[k + 2] > 30) lit++; } return `다른 점 ${n} / 그려진 점 ${lit}`; }); console.log(id, '방:', r[0], '| 인물:', r[1]); }
console.log('에러', a.errors.length, b.errors.length);
