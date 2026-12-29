// 읽는 글씨체 후보를 실제 게임 화면에 입혀서 찍는다: node font_try.mjs <저장폴더> [dpr]
import { launch, toOffice } from './drive.mjs';
import { goTo, sleep } from './proto_game.mjs';
const [out, dpr = '1'] = process.argv.slice(2); const U = process.env.GAME || 'http://127.0.0.1:8742/';
const V = { now: '', A: "--font: Galmuri14, sans-serif; --dot: 11.25; --font-small: Galmuri11, sans-serif; --dot-small: 9;", B: "--font: Galmuri11, sans-serif; --dot: 10.5; --font-small: Galmuri11, sans-serif; --dot-small: 9;", C: "--font: Galmuri11, sans-serif; --dot: 12; --font-small: Galmuri11, sans-serif; --dot-small: 9;", D: "--font: Galmuri14, sans-serif; --dot: 11.25; --font-small: Galmuri14, sans-serif; --dot-small: 11.25;" };
const { browser, page, errors } = await launch();
if (dpr !== '1') { const c = await page.context().newCDPSession(page); await c.send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: +dpr, mobile: false }); }
await toOffice(page, U); await sleep(600); const ids = await page.evaluate(async () => (await import('/js/stage.js')).view().world.place.spots.map((s) => s.id)); let r; for (const id of ids) { r = await goTo(page, `spot:${id}`, { tries: 2 }); if (r.ok) break; } console.log('at', r.ok, r.target);
await page.keyboard.press('Space'); await sleep(2600);
let tag = null; const use = async (k) => { if (tag) await tag.evaluate((n) => n.remove()); tag = V[k] ? await page.addStyleTag({ content: `:root{${V[k]}}` }) : null; await sleep(500); };
for (const k of Object.keys(V)) { await use(k); await page.screenshot({ path: `${out}/${k}_dialog_${dpr}.png` }); }
for (let i = 0; i < 30; i++) { if (await page.evaluate(() => document.getElementById('dialog').classList.contains('hidden'))) break; await page.keyboard.press('Space'); await sleep(150); } await sleep(500); await page.keyboard.press('n'); await sleep(1500);
for (const k of Object.keys(V)) { await use(k); await page.screenshot({ path: `${out}/${k}_book_${dpr}.png` }); }
console.log('errors', JSON.stringify(errors.slice(0, 4))); await browser.close();
