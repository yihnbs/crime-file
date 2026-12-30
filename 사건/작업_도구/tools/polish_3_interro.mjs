// 3·4 심문실 구도만 빨리 보기 (진짜 심문은 proto_play 로 확인). 용의자마다 넓게·말할 때·모순
import { boot, sleep, SHOTS } from './polish_lib.mjs';
const { browser, page, errors, warns } = await boot({ map: '2d' }); await sleep(600); await page.addStyleTag({ content: '#toast,#hud,#prompt{display:none}' });
for (const id of ['sua', 'boss', 'sunja']) {
  await page.evaluate(async (id) => { const s = await import('/js/stage.js'); await s.enterInterro(id); }, id); await sleep(400); await page.screenshot({ path: `${SHOTS}/3_in_${id}_a.png` });
  await page.evaluate(async (id) => { const s = await import('/js/stage.js'); await s.view().focus(id, 'talk'); }, id); await sleep(80); await page.screenshot({ path: `${SHOTS}/3_in_${id}_b.png` });
  await page.evaluate(async (id) => { const s = await import('/js/stage.js'); s.view().setEmotion('shocked'); await s.view().focus(id, 'close'); }, id); await sleep(80); await page.screenshot({ path: `${SHOTS}/3_in_${id}_c.png` });
}
console.log('에러', errors, warns); await browser.close();
