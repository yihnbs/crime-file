import { begin, goTo, menu, sleep } from './proto_game.mjs';
const { browser, page } = await begin({ map: '3d' }); const out = process.argv[2];
await goTo(page, 'npc:sua', { tries: 12 }); await page.keyboard.press('Space'); await menu(page); await sleep(400); await page.screenshot({ path: `${out}/a_메뉴.png` });
await page.click('#dialog .ask-open'); await sleep(300); await page.screenshot({ path: `${out}/b_물어보기.png` });
for (const q of ['어제 이사님 표정이 어땠어요?', '커피는 누가 샀어요?']) { await page.fill('#dialog .free input', q); await page.keyboard.press('Enter'); await sleep(300);
for (let i = 0; i < 60; i++) { const r = await page.evaluate(() => { const d = document.getElementById('dialog'); return !d.querySelector('.talk').classList.contains('hidden') && !d.classList.contains('thinking') && !d.classList.contains('asked'); }); if (r) break; await page.keyboard.press('Space'); await sleep(120); }
console.log(q, '→', await page.locator('#dialog .text').textContent()); if (await page.locator('#dialog .ask-open').isVisible()) await page.click('#dialog .ask-open'); }
await page.screenshot({ path: `${out}/c_답.png` }); await browser.close();
