// 병실을 같은 자리에서 찍는다: node m_shot.mjs <저장폴더> <이름> <2d|3d> [장] [x y]
import { launch } from './drive.mjs'; import { sleep } from './proto_game.mjs';
const [out, name, map, ch = '2', x = '150', y = '152', place = 'ward'] = process.argv.slice(2);
const { browser, page, errors } = await launch(); const url = process.env.GAME + '?map=' + map + (process.env.ART ? '&art=' + process.env.ART : '');
const ui = () => page.evaluate(async () => { const v = (s) => !document.querySelector(s).classList.contains('hidden'); return { free: (await import('/js/witness/main.js')).free(), dialog: v('#dialog') || v('#film') }; });
const calm = async () => { for (let i = 0; i < 300; i++) { const u = await ui(); if (u.free) return; if (u.dialog) await page.keyboard.press('Space'); await sleep(80); } throw new Error('안 풀림'); };
await page.goto(url); await sleep(2500); await page.keyboard.press('ArrowDown');
for (let i = 0; i < 3; i++) { if (await page.evaluate(() => document.getElementById('cases').classList.contains('on'))) break; const on = await page.evaluate(() => document.querySelector('#home .start.on')?.textContent); await page.keyboard.press(/새로/.test(on) ? 'Space' : 'ArrowUp'); await sleep(900); }
for (let i = 0; i < 3; i++) { if (/목격자/.test(await page.locator('#cases .case.on').textContent())) break; await page.keyboard.press('ArrowRight'); await sleep(300); } await sleep(500); await page.keyboard.press('Space');
await page.waitForFunction(() => document.querySelector('#wtitle').classList.contains('on')); await sleep(5200); await page.keyboard.press('Space'); await sleep(1500); await calm(); await sleep(600);
await page.evaluate(async ([ch, x, y, place]) => { const { seat } = await import('/js/witness/places.js'); const s = await import('/js/stage.js'); seat(+ch); await s.reopen(place, { x: +x, y: +y, row: 'side', flip: false }); }, [ch, x, y, place]); await sleep(1500);
await page.screenshot({ path: `${out}/${name}.png` });
await page.addStyleTag({ content: 'body *:not(:has(canvas)):not(canvas){visibility:hidden!important}' }); await sleep(120);
await page.screenshot({ path: `${out}/${name}_깨끗.png` });
console.log(name, '에러', errors.length, errors.slice(0, 4)); await browser.close();
