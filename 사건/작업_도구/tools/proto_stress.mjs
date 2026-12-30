// js/world.js 스트레스: 세 장소에서 마구 걷기 (대표 순찰 포함). 시작 화면에서 모듈만 불러 돌린다
import { launch } from './drive.mjs';
const { browser, page, errors } = await launch(); await page.goto('http://127.0.0.1:8742/?map=2d'); await page.waitForTimeout(400);
const r = await page.evaluate(async () => {
  const { World } = await import('/js/world.js'); const { blocked } = await import('/js/walk.js'); let s = 5; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const key = (type, code) => window.dispatchEvent(new KeyboardEvent(type, { code, key: code, bubbles: true })); const K = ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'KeyW', 'KeyA', 'KeyS', 'KeyD']; const out = {};
  for (const [id, sims] of [['office', 6], ['lobby', 3], ['gukbap', 3]]) {
    let steps = 0; let wall = 0; let over = 0; let trapped = 0; let bossTrips = 0; const seen = new Set(); let near = 0; let mism = 0;
    for (let n = 0; n < sims; n++) { const w = new World(id); w.travel = () => {}; let hold = []; let wasTo = w.patrol?.to; let still = 0;
      for (let i = 0; i < 30000; i++) { if (rnd() < 0.05) { hold.forEach((k) => key('keyup', k)); hold = []; const m = (rnd() * 3) | 0; for (let j = 0; j < m; j++) { const k = K[(rnd() * 8) | 0]; hold.push(k); key('keydown', k); } }
        const ox = w.me.x; const oy = w.me.y; const dt = rnd() < 0.02 ? 0.05 + rnd() * 0.2 : 1 / 60; w.step(dt); steps++; const me = w.me; if (blocked(w.place.blocks, me.x, me.y)) wall++;
        const hitN = w.cast.some((c) => Math.abs(c.x - me.x) < 12 && Math.abs(c.y - me.y) < 6); if (hitN) over++;
        if (hold.length && me.x === ox && me.y === oy) still++; else still = 0; if (still > 0 && hitN) { // 겹친 채 사방이 막혔나
          const free = [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => !w.hit(me.x + a, me.y + b)); if (!free) trapped++; }
        if (w.target) seen.add(`${w.target.kind}:${w.target.id}`); if (w.sweat) near++; if (w.sweat !== (id === 'office' && Math.hypot(w.who('sua').x - w.who('boss').x, w.who('sua').y - w.who('boss').y) < 70)) mism++;
        if (w.patrol && w.patrol.to !== wasTo) { bossTrips++; wasTo = w.patrol.to; } }
      hold.forEach((k) => key('keyup', k)); }
    out[id] = { 걸음: steps, 벽속: wall, 인물과겹침: over, 갇힘: trapped, 대표왕복: bossTrips, 식은땀비율: +(near / steps).toFixed(2), 식은땀판정어긋남: mism, 가리킨것: seen.size };
  }
  return out;
});
console.log(JSON.stringify(r, null, 1), errors.length); await browser.close();
