// 3 대화: 사람마다 다가간 구도를 찍는다. 인자: 3d|2d, 사람 id 들 (쉼표). 질문 하나를 해서 형사 쪽·대답 쪽도 찍는다
import { boot, go, goTo, sleep, menu, settle, SHOTS } from './polish_lib.mjs';
const map = process.argv[2] || '3d'; const ids = (process.argv[3] || 'sua').split(','); const place = ids[0] === 'guard' ? 'lobby' : /owner|kim/.test(ids[0]) ? 'gukbap' : 'office';
const { browser, page, errors, warns } = await boot({ map }); await sleep(700); await page.addStyleTag({ content: '#toast{display:none}' });
if (place !== 'office') await go(page, 'lobby'); if (place === 'gukbap') await go(page, 'gukbap');
const snap = (id, n) => page.screenshot({ path: `${SHOTS}/3_${map}_${id}_${n}.png` });
const lines = async () => { for (let i = 0; i < 80 && !(await page.evaluate(() => { const t = document.querySelector('#dialog .talk'); return !t.classList.contains('hidden') && [...t.querySelectorAll('button')].some((b) => !b.disabled); })); i++) { await page.keyboard.press('Space'); await sleep(60); } };
for (const id of ids) {
  const kind = /guard|owner|kim/.test(id) ? 'extra' : 'npc'; const r = await goTo(page, `${kind}:${id}`); if (!r.ok) { console.log('못 감', id, JSON.stringify(r)); continue; }
  await sleep(250); await page.keyboard.press('Space'); await sleep(700); await snap(id, 'a'); await lines(); await sleep(400); await snap(id, 'b');
  await page.click('#dialog .ask-open', { timeout: 3000 }); await page.click('#dialog .choices button'); await sleep(420); await snap(id, 'c'); await sleep(1500); await snap(id, 'd'); await lines(); await page.click('#dialog .bye'); await sleep(500);
}
console.log(map, ids.join(), '에러', errors.length, errors.slice(0, 3), '경고', warns.length, warns.slice(0, 3)); await browser.close();
