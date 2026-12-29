// 2 조사: 처음 볼 때와 이미 본 뒤의 빛 세기, 빛나는 동안의 프레임 시간. 인자: 3d|2d
import { boot, go, goTo, sleep, settle, SHOTS } from './polish_lib.mjs';
const map = process.argv[2] || '3d'; const id = map === '3d' ? 'whiteboard' : 'l_mail'; const { browser, page, errors } = await boot({ map }); await sleep(700); if (map === '2d') await go(page, 'lobby');
await page.addStyleTag({ content: '#toast{display:none}' }); await goTo(page, `spot:${id}`); await sleep(500);
const range = () => page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); let lo = 9; let hi = 0; const t0 = performance.now(); while (performance.now() - t0 < 1700) { lo = Math.min(lo, v.world.glow.power); hi = Math.max(hi, v.world.glow.power); await new Promise(requestAnimationFrame); } return [+lo.toFixed(2), +hi.toFixed(2)]; });
const ft = () => page.evaluate(() => new Promise((done) => { const a = []; let p = performance.now(); const f = (t) => { a.push(t - p); p = t; if (a.length < 150) requestAnimationFrame(f); else { a.shift(); a.sort((x, y) => x - y); done({ 중앙: +a[74].toFixed(1), p99: +a[147].toFixed(1), 최대: +a.at(-1).toFixed(1) }); } }; requestAnimationFrame(f); }));
console.log(map, '처음', await range(), '프레임(ms)', await ft()); await page.screenshot({ path: `${SHOTS}/2_seen_${map}_0.png` }); await page.keyboard.press('Space'); await sleep(300); await settle(page); await sleep(700);
console.log(map, '본 뒤', await range(), '프레임(ms)', await ft()); await page.screenshot({ path: `${SHOTS}/2_seen_${map}_1.png` }); console.log('에러', errors); await browser.close();
