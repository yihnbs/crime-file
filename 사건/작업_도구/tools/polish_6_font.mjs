// 글씨체 변수 네 줄만 바꿨을 때 화면이 버티는지. 인자: 큰 글씨체 칸 작은 글씨체 칸
import { launch, toOffice } from './drive.mjs'; import { goTo, sleep, menu, SHOTS } from './polish_lib.mjs';
const [f = 'Galmuri11', d = '16', fs = 'Galmuri11', ds = '12'] = process.argv.slice(2); const { browser, page, errors } = await launch();
await page.addInitScript(([f, d, fs, ds]) => addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = `:root:root{--font:${f};--dot:${d};--font-small:${fs};--dot-small:${ds}}`; document.head.append(s); }), [f, d, fs, ds]);
await toOffice(page, `${process.env.GAME || 'http://127.0.0.1:8771/'}?map=2d`); await page.waitForSelector('#keys'); const shot = (n) => page.screenshot({ path: `${SHOTS}/6_font_${n}.png` }); await shot(1);
await goTo(page, 'npc:sua', { tries: 12 }); await page.keyboard.press('Space'); await menu(page); await sleep(500); await shot(2); await page.keyboard.press('Escape'); await sleep(400); await page.keyboard.press('KeyL'); await sleep(300); await page.keyboard.type('강태오'); await page.keyboard.press('Enter'); await sleep(700); await shot(3); await page.keyboard.press('Escape'); await sleep(300); await page.keyboard.press('KeyN'); await sleep(1500); await shot(4);
console.log(JSON.stringify(errors)); await browser.close();
