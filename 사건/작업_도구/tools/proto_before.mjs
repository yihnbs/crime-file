// 전후 비교용: 사무실 / 수아와 대화 / 대표 모순 순간. 인자: 이름 앞머리, map(2d|3d|빈칸)
import { begin, walkTo, peek, menu, shot, sleep, aim, flush } from './proto_game.mjs';
const tag = process.argv[2] || 'before'; const map = process.argv[3] || '';
const { browser, page, errors, warns } = await begin({ map });
try {
  await sleep(3600);                                   // 안내 토스트가 사라진 뒤
  await shot(page, `${tag}_office`);
  // 노트북에서 주차 기록 열기 (P1)
  await page.keyboard.press('l'); await page.waitForSelector('#laptop:not(.hidden)');
  await page.fill('#laptop .searchbar input', '주차'); await page.keyboard.press('Enter');
  await page.locator('#laptop .result', { hasText: '주차 기록' }).first().click(); await sleep(500); await shot(page, `${tag}_laptop`);
  await page.keyboard.press('Escape'); await sleep(200);
  // 백수아
  let p = await walkTo(page, 122, 151); p = await aim(page, 'npc:sua'); console.log('수아 앞', JSON.stringify(p));
  await page.keyboard.press('Space'); await menu(page); await sleep(250); await shot(page, `${tag}_talk`);
  await page.click('#dialog .bye'); await sleep(300);
  // 강태오
  p = await walkTo(page, 244, 150); p = await aim(page, 'npc:boss', 16000); console.log('대표 앞', JSON.stringify(p));
  await page.keyboard.press('Space'); await menu(page);
  await page.click('#dialog .ask-open'); await page.locator('#dialog .choices button', { hasText: '행적' }).first().click(); await sleep(400);
  for (let i = 0; i < 60 && !(await page.evaluate(() => !document.querySelector('#dialog .talk').classList.contains('hidden') && !document.getElementById('dialog').classList.contains('thinking'))); i++) { await page.keyboard.press('Space'); await sleep(120); }
  await menu(page); await page.click('#dialog .present'); await page.waitForSelector('#notebook:not(.hidden)'); await sleep(200); await shot(page, `${tag}_notebook`);
  await page.locator('#notebook .testimonies li.pick', { hasText: '집에서' }).first().click(); await page.locator('#notebook .clues li.pick', { hasText: '주차' }).first().click();
  await page.waitForSelector('#bang:not(.hidden)', { timeout: 9000 }); await sleep(620); await shot(page, `${tag}_bang`);
  console.log('끝', JSON.stringify(await peek(page)));
} catch (e) { console.log('실패', e.message); await shot(page, `${tag}_fail`); }
console.log(JSON.stringify({ errors, warns: warns.slice(0, 5) })); await browser.close();
