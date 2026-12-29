// 대화를 끝낸 바로 그 순간에 누른 L 이 먹는지 (글 치는 칸이 초점을 쥐고 닫힌 직후)
import { launch, toOffice } from './drive.mjs'; import { goTo, sleep, menu, closed } from './polish_lib.mjs';
const { browser, page } = await launch(); await toOffice(page, `${process.env.GAME}?map=${process.argv[2] || '3d'}`); await sleep(500);
for (const how of ['click', 'esc']) { await goTo(page, 'npc:sunja', { tries: 12 }); await page.keyboard.press('Space'); await menu(page); await sleep(400); if (how === 'click') await page.click('#dialog .bye'); else await page.keyboard.press('Escape'); await closed(page); const f = await page.evaluate(() => document.activeElement.tagName); await page.keyboard.press('l'); await sleep(500); console.log(how, '닫힌 직후 초점', f, '노트북', await page.isVisible('#laptop'), await page.evaluate(() => [document.activeElement.tagName, document.activeElement.className])); if (await page.isVisible('#laptop')) await page.keyboard.press('Escape'); await sleep(300); }
await browser.close();
