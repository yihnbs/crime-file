import { launch, toOffice } from './drive.mjs';
import { goTo, sleep, peek, flush } from './proto_game.mjs';
const list = process.argv.slice(2); const { browser, page, errors } = await launch();
try { await toOffice(page, process.env.GAME); await sleep(500); console.log('시작', JSON.stringify(await peek(page)));
  for (const id of list) { const t = Date.now(); const r = await goTo(page, `spot:${id}`, { tries: 5 }); console.log(id, r.ok ? '닿음' : '*** 못 감', `${Date.now() - t}ms`, JSON.stringify({ x: r.x, y: r.y, target: r.target, boss: r.boss, goal: r.last?.goal, fail: r.last?.fail, path: r.last?.path?.length })); if (r.ok) { await page.keyboard.press('Space'); await sleep(1300); console.log('  스페이스 →', await page.evaluate(() => { const d = document.getElementById('dialog'); return d.classList.contains('hidden') ? '*** 안 뜸' : d.querySelector('.text').textContent.slice(0, 50); })); await flush(page); await sleep(500); } } } catch (e) { console.log('멈춤', e.message.split('\n')[0]); }
console.log(JSON.stringify(errors.slice(0, 3))); await browser.close();
