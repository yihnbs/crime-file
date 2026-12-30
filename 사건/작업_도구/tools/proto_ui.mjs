// UI 를 겹친 화면 모음: 수첩 / 노트북 / AI 패널+대화 / 물어보기 펼침
import { begin, goTo, menu, shot, sleep } from './proto_game.mjs';
const { browser, page, errors } = await begin({ map: '3d' }); await sleep(3500);
await page.keyboard.press('n'); await sleep(350); await shot(page, 'ui_notebook'); await page.keyboard.press('Escape');
await page.keyboard.press('l'); await sleep(350); await page.fill('#laptop .searchbar input', '출입'); await page.keyboard.press('Enter'); await sleep(500); await shot(page, 'ui_laptop'); await page.keyboard.press('Escape');
await page.keyboard.press('p'); await sleep(200); const r = await goTo(page, 'npc:sunja'); await page.keyboard.press('Space'); await menu(page); await sleep(200); await shot(page, 'ui_panel'); await page.click('#dialog .ask-open'); await sleep(250); await shot(page, 'ui_ask');
console.log(r.ok, errors.length); await browser.close();
