// 메뉴를 건너뛰고 방만 찍는다: node m_fast.mjs <저장파일> <2d|3d> <art|-> [장=2] [x=150] [y=152] [방=ward] [빛낼 물건]
import { launch } from './drive.mjs'; import { sleep } from './proto_game.mjs';
const [out, map, art, ch = '2', x = '150', y = '152', place = 'ward', hot = ''] = process.argv.slice(2);
const { browser, page, errors } = await launch(); page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log('콘솔', m.text().slice(0, 600)); });
try {
  await page.goto(`${process.env.GAME}?map=${map}${art === '-' ? '' : '&art=' + art}`);
  await page.evaluate(async ([ch, x, y, place]) => { const { seat } = await import('/js/witness/places.js'); const s = await import('/js/stage.js'); if (window.game instanceof HTMLElement) await s.start({ place, x: +x, y: +y, row: 'side', flip: false }); seat(+ch); await s.reopen(place, { x: +x, y: +y, row: 'side', flip: false }); }, [ch, x, y, place]);
  await page.addStyleTag({ content: 'body *:not(:has(canvas)):not(canvas){visibility:hidden!important} #home,#cases,#cover{display:none!important} #game{filter:none!important;opacity:1!important;visibility:visible!important} #game canvas:not(.off){visibility:visible!important}' });
  await sleep(500); await page.screenshot({ path: out });
} catch (e) { console.log('실패', String(e).slice(0, 400)); await page.screenshot({ path: out }); }
console.log(out.split('/').pop(), '에러', errors.length, errors.slice(0, 3)); await browser.close();
