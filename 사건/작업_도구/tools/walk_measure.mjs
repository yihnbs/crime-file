// 걷기 재기: 최고 속도, 한 걸음에 가는 칸, 1초에 몇 걸음, 손 뗀 뒤 밀려 나간 칸. 그리고 연속 그림
import { begin, sleep } from './proto_game.mjs';
const [map, out] = process.argv.slice(2); const { browser, page, errors } = await begin({ map });
await page.evaluate(async () => { const w = (await import('/js/stage.js')).view().world; w.me.x = 90; w.me.y = 172; addEventListener('keyup', () => { window.__up = [w.me.x, w.me.y]; }, true); window.__w = w; window.__log = []; const t0 = performance.now(); (function f() { window.__log.push([performance.now() - t0, w.me.x, w.me.col, w.me.speed]); requestAnimationFrame(f); })(); });
await page.keyboard.down('ArrowRight'); await sleep(480); const up = await page.evaluate(() => { const l = window.__log.at(-1); return l; }); await page.keyboard.up('ArrowRight'); await sleep(400);
const L = await page.evaluate(() => window.__log); const end = L.at(-1); const run = L.filter((r) => r[3] > 0 && r[0] <= up[0]); let steps = []; for (let i = 1; i < run.length; i++) if (run[i][2] && !run[i - 1][2]) steps.push(run[i]);
const n = steps.length - 1; const dist = steps.at(-1)[1] - steps[0][1]; const t = (steps.at(-1)[0] - steps[0][0]) / 1000;
console.log(map, `최고 ${Math.max(...run.map((r) => r[3])).toFixed(0)}칸/초 · 한 걸음 ${(dist / n).toFixed(1)}칸 · 1초에 ${(n / t).toFixed(1)}걸음 · 손 뗀 뒤 ${(end[1] - (await page.evaluate(() => window.__up))[0]).toFixed(1)}칸 · 에러 ${errors.length}`);
console.log('  x', L[0][1].toFixed(0), '→', end[1].toFixed(0));
if (out) { await page.evaluate(() => { window.__w.me.x = 90; }); await page.keyboard.down('ArrowRight'); for (let i = 0; i < 8; i++) { await page.screenshot({ path: `${out}/${map}_${i}.png` }); } await page.keyboard.up('ArrowRight'); }
await browser.close();
