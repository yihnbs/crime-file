// 2 조사: 물건마다 다가가서 빛나는 모습과 카메라가 다가간 모습을 찍는다. 인자: 3d|2d, 물건 id 들 (쉼표)
import { boot, go, goTo, sleep, until, flush, SHOTS, closed, peek } from './polish_lib.mjs';
const map = process.argv[2] || '3d'; const ids = (process.argv[3] || 'phone,body').split(','); const place = ids[0].startsWith('l_') ? 'lobby' : ids[0].startsWith('g_') ? 'gukbap' : 'office';
const { browser, page, errors, warns } = await boot({ map }); await sleep(700);
if (place !== 'office') await go(page, 'lobby'); if (place === 'gukbap') await go(page, 'gukbap');
await page.addStyleTag({ content: '#toast{display:none}' });
for (const id of ids) {
  const r = await goTo(page, `spot:${id}`); if (!r.ok) { console.log('못 감', id, JSON.stringify(r)); continue; } await sleep(550);
  await page.screenshot({ path: `${SHOTS}/2_${map}_${id}_a.png` });
  await page.keyboard.press('Space'); await sleep(900); await page.screenshot({ path: `${SHOTS}/2_${map}_${id}_b.png` });
  await flush(page); await sleep(500); if (id === ids[0]) await page.screenshot({ path: `${SHOTS}/2_${map}_${id}_c.png` });
}
console.log('에러', errors.length, errors.slice(0, 3), '경고', warns.length, warns.slice(0, 3)); await browser.close();
