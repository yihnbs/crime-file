// 2 조사: 걸어가서 빛나고, 눌러서 다가갔다가 돌아오는 장면 녹화. 인자: old|new, 3d|2d, 물건, 들르기(앞에 거칠 물건)
import { boot, stamp, record, go, goTo, sleep, flush, closed, OLD, NEW } from './polish_lib.mjs';
const [which = 'new', map = '3d', id = 'trophy', via = ''] = process.argv.slice(2); const place = id.startsWith('l_') ? 'lobby' : id.startsWith('g_') ? 'gukbap' : 'office';
const { browser, page, errors } = await boot({ url: which === 'old' ? OLD : NEW, map }); await sleep(700); await page.addStyleTag({ content: '#toast{display:none}' });
if (place !== 'office') await go(page, 'lobby'); if (place === 'gukbap') await go(page, 'gukbap'); if (via) await goTo(page, via.includes(':') ? via : `spot:${via}`);
await stamp(page, which === 'old' ? '전' : '후');
await record(page, `2_${id}_${which}`, async () => { const r = await goTo(page, `spot:${id}`); console.log(r.ok); await sleep(650); await page.keyboard.press('Space'); await sleep(1500); await page.keyboard.press('Space'); await sleep(350); await flush(page); await sleep(700); });
console.log(errors); await browser.close();
