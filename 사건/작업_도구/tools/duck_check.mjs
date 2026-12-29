import { launch, toOffice } from './drive.mjs'; import { goTo, sleep } from './proto_game.mjs';
const { browser, page, errors } = await launch(); await page.addInitScript(() => { const A = window.AudioContext; window.__g = []; const G = window.GainNode; window.GainNode = class extends G { constructor(...a) { super(...a); window.__g.push(this); } }; });
await toOffice(page, process.env.GAME); await sleep(500); const g = () => page.evaluate(() => window.__g.slice(0, 5).map((x) => Math.round(x.gain.value * 100) / 100)); console.log('평소', await g());
await goTo(page, 'spot:trophy'); await page.keyboard.press('Space'); for (let i = 0; i < 12; i++) { await sleep(300); console.log(JSON.stringify(await g()), await page.evaluate(() => document.getElementById('closeup').className)); if (i > 1) await page.keyboard.press('Space'); }
console.log(errors); await browser.close();
