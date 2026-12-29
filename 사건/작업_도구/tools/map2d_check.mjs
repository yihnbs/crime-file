// ?map=2d 예비 화면: 방마다 2D 로 열리고, 3D 에만 있는 물건이 길을 안 막는지
import { launch, toOffice } from './drive.mjs';
const U = process.env.GAME; const out = process.argv[2]; const { browser, page, errors } = await launch(); let bad = 0; const sleep = (n) => new Promise((r) => setTimeout(r, n));
try { await toOffice(page, U + '?map=2d'); for (const id of ['lobby', 'gukbap']) { await page.evaluate(async (to) => { const s = await import('/js/stage.js'); await s.view().travel(to); }, id); await sleep(1300);
  const r = await page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); const w = v.world; return { three: !!v.set, place: w.id, extra: w.blocks.length - w.place.blocks.length }; }); const ok = !r.three && r.place === id && r.extra === 0; if (!ok) bad++; console.log(ok ? '통과' : '*** 실패', id, JSON.stringify(r)); await page.screenshot({ path: `${out}/2d_${id}.png` }); } } catch (e) { bad++; console.log('*** 멈춤', e.message.split('\n')[0]); }
console.log('에러', JSON.stringify(errors.slice(0, 5)), bad ? `실패 ${bad}` : '전부 통과'); await browser.close();
