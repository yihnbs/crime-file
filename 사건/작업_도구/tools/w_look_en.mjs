// 전구와 설명을 눈으로 본다: node w_look.mjs <저장폴더>
import { launch } from './drive.mjs'; import { sleep } from './proto_game.mjs';
const out = process.argv[2]; const { browser, page, errors } = await launch(); const shot = (n) => page.screenshot({ path: `${out}/${n}.png` });
const ui = () => page.evaluate(async () => { const v = (s) => !document.querySelector(s).classList.contains('hidden'); return { free: (await import('/js/witness/main.js')).free(), dialog: v('#dialog') || v('#film') }; });
const calm = async () => { for (let i = 0; i < 300; i++) { const u = await ui(); if (u.free) return; if (u.dialog) await page.keyboard.press('Space'); await sleep(80); } throw new Error('안 풀림'); };
await page.goto(process.env.GAME); await sleep(2500); await page.keyboard.press('ArrowDown');
for (let i = 0; i < 3; i++) { if (await page.evaluate(() => document.getElementById('cases').classList.contains('on'))) break; const on = await page.evaluate(() => document.querySelector('#home .start.on')?.textContent); await page.keyboard.press(/새로|New/.test(on) ? 'Space' : 'ArrowUp'); await sleep(900); }
for (let i = 0; i < 3; i++) { if (/목격자|Witness/.test(await page.locator('#cases .case.on').textContent())) break; await page.keyboard.press('ArrowRight'); await sleep(300); } await sleep(500); await page.keyboard.press('Space');
await page.waitForFunction(() => document.querySelector('#wtitle').classList.contains('on')); await sleep(5200); await page.keyboard.press('Space'); await sleep(1500); await calm(); await sleep(600); await shot('병실1장');
await page.evaluate(async () => { const { seat } = await import('/js/witness/places.js'); const s = await import('/js/stage.js'); seat(2); await s.reopen('ward', { x: 60, y: 140, row: 'side', flip: false }); }); await sleep(2500); await shot('병실2장a'); await sleep(6000); await shot('병실2장b');
await page.evaluate(async () => { const s = await import('/js/stage.js'); await s.reopen('hall', { x: 40, y: 90, row: 'down', flip: false }); }); await sleep(2500); await shot('복도a'); for (let i = 0; i < 6; i++) { await sleep(900); await shot('걷기' + i); }
console.log('에러', errors.length, errors.slice(0, 4)); await browser.close();
