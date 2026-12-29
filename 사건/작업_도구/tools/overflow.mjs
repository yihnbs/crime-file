// 상장 전야의 화면마다 글자가 칸 밖으로 넘치거나 잘리는지 찾는다: node overflow.mjs <저장폴더>
import { launch, toOffice } from './drive.mjs';
import { goTo, sleep, flush } from './proto_game.mjs';
const out = process.argv[2]; const U = process.env.GAME; const { browser, page, errors } = await launch();
const scan = async (name) => { await page.screenshot({ path: `${out}/${name}.png` });
  const r = await page.evaluate(() => { const S = document.getElementById('stage').getBoundingClientRect(); const o = [];
    for (const e of document.querySelectorAll('#stage *')) { if (![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue; const b = e.getBoundingClientRect(); const c = getComputedStyle(e); if (!b.width || c.visibility === 'hidden' || !e.checkVisibility({ checkOpacity: true })) continue;
      const cut = c.overflow !== 'visible' && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2); const off = b.left < S.left - 1 || b.right > S.right + 1 || b.bottom > S.bottom + 1;
      if (cut || off) o.push(`${cut ? '잘림' : '화면 밖'} <${e.tagName.toLowerCase()}.${e.className}> ${e.textContent.trim().slice(0, 40)}`); }
    return { o: [...new Set(o)].slice(0, 12), font: document.fonts.check('15px Galmuri14') }; });
  console.log(name, r.font ? '' : '글씨체 안 불러옴', r.o.length ? '\n  ' + r.o.join('\n  ') : '깨끗함'); };
try { await toOffice(page, U); await sleep(500); await scan('1_사무실');
  const ids = await page.evaluate(async () => (await import('/js/stage.js')).view().world.place.spots.map((s) => s.id));
  for (const id of ids) { const r = await goTo(page, `spot:${id}`, { tries: 2 }); if (!r.ok) { console.log('못 감', id); continue; } await page.keyboard.press('Space'); await sleep(1500); await flush(page); await sleep(700); }
  await page.keyboard.press('n'); await sleep(1500); await scan('2_수첩'); await page.keyboard.press('Space'); await sleep(900); await scan('3_수첩_읽기'); await page.keyboard.press('Escape'); await sleep(500); await page.keyboard.press('Escape'); await sleep(900);
  await page.keyboard.press('l'); await sleep(1500); await scan('4_노트북'); await page.keyboard.type('윤재경'); await page.keyboard.press('Enter'); await sleep(2500); await scan('5_노트북_검색'); await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter'); await sleep(1800); await scan('6_노트북_글');
} catch (e) { console.log('*** 멈춤', e.message.split('\n')[0]); await page.screenshot({ path: `${out}/멈춤.png` }); }
console.log('에러', JSON.stringify(errors.slice(0, 4))); await browser.close();
