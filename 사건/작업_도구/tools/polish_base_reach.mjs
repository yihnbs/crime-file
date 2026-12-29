// 작업 전 코드에서 진짜 키로 시신·다이어리·휴대폰·화이트보드·벽시계까지 가 본다 (대표 순찰은 멈춰 둔다)
import { launch, toOffice, URL, SHOTS, sleep, pos, path, walkTo } from './polish_lib.mjs';
const { browser, page } = await launch();
try {
  await toOffice(page, URL); await sleep(500);
  await page.evaluate(() => { const s = window.game.scene.getScene('office'); s.patrol = null; });
  const log = {};
  await path(page, [[190, 150], [197, 130], [197, 99], [262, 99], [262, 80]], 1.5);
  log.문안쪽 = await pos(page);
  // 위로 끝까지 밀고, 왼쪽/오른쪽으로 2초씩 민다
  const hold = async (k, ms) => { await page.keyboard.down(k); await sleep(ms); await page.keyboard.up(k); await sleep(80); return pos(page); };
  log.위끝 = await hold('ArrowUp', 700);
  log.왼쪽끝 = await hold('ArrowLeft', 1500);
  log.오른쪽끝 = await hold('ArrowRight', 1500);
  await path(page, [[262, 82], [262, 99], [197, 99]], 1.5);
  log.화분옆위 = await hold('ArrowUp', 1200);
  for (const x of [183, 184, 185, 186]) { await walkTo(page, x, 100, 0.8); log[`x${x}위`] = await hold('ArrowUp', 900); await walkTo(page, x, 100, 2); }
  for (const [k, v] of Object.entries(log)) console.log(k, v.x.toFixed(1), v.y.toFixed(1), v.target);
  await page.screenshot({ path: `${SHOTS}/전_닿는지.png` });
} catch (e) { console.log('ERR', e.message); } finally { await browser.close(); }
