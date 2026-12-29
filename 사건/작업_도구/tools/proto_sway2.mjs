import { begin, put, shot, sleep } from './proto_game.mjs';
const { browser, page } = await begin({ map: '3d' }); await sleep(3300);
for (const [s, x, n] of [[2, 312, 'R200'], [2, 8, 'L200'], [1, 312, 'R100'], [1, 8, 'L100']]) { await page.evaluate(async (s) => { (await import('/js/settings.js')).settings.set('sway', s); }, s); await put(page, x, 150, 'side', x < 100, 2200); await shot(page, `sway_${n}`); }
await browser.close();
