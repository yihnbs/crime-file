// 본 게임의 실제 프레임. 인자: map 너비 높이 dpr
import { begin, fps, sleep, put } from './proto_game.mjs';
const [map = '3d', w = 1280, h = 720, dpr = 1] = process.argv.slice(2);
const { browser, page, errors } = await begin({ map, width: +w, height: +h, dpr: +dpr }); await sleep(3000);
const rec = (ms) => page.evaluate(async (ms) => {
  const v = (await import('/js/stage.js')).view(); const d3 = !!v.set; const cost = []; let restore;
  if (d3) { const s = v.step.bind(v); v.step = (dt) => { const t = performance.now(); s(dt); cost.push(performance.now() - t); }; restore = () => { delete v.step; }; } else { const g = window.game; let t = 0; const a = () => { t = performance.now(); }; const b = () => { cost.push(performance.now() - t); }; g.events.on('prestep', a); g.events.on('postrender', b); restore = () => { g.events.off('prestep', a); g.events.off('postrender', b); }; }
  const n0 = d3 ? v.set.pipe.renderer.info.render.frame : 0; const gaps = []; let last = performance.now(); const end = last + ms; await new Promise((r) => { const f = (t) => { gaps.push(t - last); last = t; if (t < end) requestAnimationFrame(f); else r(); }; requestAnimationFrame((t) => { last = t; requestAnimationFrame(f); }); }); restore();
  const q = (a, p) => { const s = [...a].sort((x, y) => x - y); return +s[Math.min(s.length - 1, Math.floor(s.length * p))].toFixed(2); };
  return { 프레임: gaps.length, 평균fps: +((gaps.length * 1000) / gaps.reduce((a, b) => a + b, 0)).toFixed(1), 간격중앙: q(gaps, 0.5), 간격p99: q(gaps, 0.99), 최대: q(gaps, 1), 늦은프레임: gaps.filter((g) => g > 18).length, CPU중앙: q(cost, 0.5), CPUp99: q(cost, 0.99), 그린횟수: d3 ? v.set.pipe.renderer.info.render.frame - n0 : gaps.length };
}, ms);
console.log('drive.mjs fps():', await fps(page), await fps(page));
await sleep(500); console.log('서 있을 때 ', JSON.stringify(await rec(3000)));
await put(page, 60, 130, 'side'); await page.evaluate(async () => { const x = (await import('/js/stage.js')).view().world; x.who('boss').x = 262; x.patrol.wait = 99; });
const p = rec(5000); for (const k of ['ArrowRight', 'ArrowLeft', 'ArrowRight']) { await page.keyboard.down(k); await sleep(1550); await page.keyboard.up(k); } console.log('걸을 때     ', JSON.stringify(await p));
console.log('drive.mjs fps():', await fps(page), '오류', errors.length); await browser.close();
