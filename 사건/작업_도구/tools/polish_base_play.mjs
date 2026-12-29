// 작업 전 기준: 걷기 좌표, 프레임 시간, 화면
import { launch, toOffice, URL, SHOTS, sleep, pos, path, walkTo, menuUp, dialogClosed, text, frameCost, taskCost, fps } from './polish_lib.mjs';
const { browser, page, errors } = await launch();
const out = {};
try {
  await toOffice(page, URL);
  await sleep(1200);
  await page.screenshot({ path: `${SHOTS}/전_1_시작.png` });
  out.fps = await fps(page);
  out.idle = await frameCost(page, 2500);
  out.idleTask = await taskCost(page, 2500);
  // 걷기 가속 곡선: 오른쪽 0.6초
  const run = page.evaluate(() => new Promise((res) => {
    const p = window.game.scene.getScene('office').player; const a = []; const t0 = performance.now();
    (function f() { a.push([+(performance.now() - t0).toFixed(0), +p.x.toFixed(2)]); if (performance.now() - t0 < 1100) requestAnimationFrame(f); else res(a); })();
  }));
  await page.keyboard.down('ArrowRight'); await sleep(600); await page.keyboard.up('ArrowRight');
  out.curve = await run;
  const walking = frameCost(page, 2500); const wt = taskCost(page, 2500);
  for (let i = 0; i < 4; i++) { const k = i % 2 ? 'ArrowRight' : 'ArrowLeft'; await page.keyboard.down(k); await sleep(600); await page.keyboard.up(k); }
  out.walk = await walking; out.walkTask = await wt;
  await walkTo(page, 243, 150);
  await page.screenshot({ path: `${SHOTS}/전_1_대표옆.png` });
  out.near = await pos(page);
  await page.keyboard.press('Space');
  await menuUp(page); await sleep(200);
  await page.screenshot({ path: `${SHOTS}/전_3_대화.png` });
  await page.click('#dialog .ask-open'); await sleep(200);
  await page.click('#dialog .choices button:nth-child(1)');
  await menuUp(page); await sleep(300);
  out.reply = await text(page);
  await page.click('#dialog .bye'); await dialogClosed(page);
  await page.keyboard.press('l'); await sleep(300);
  await page.fill('#laptop .searchbar input', '주차'); await page.keyboard.press('Enter'); await sleep(600);
  out.results = await page.evaluate(() => [...document.querySelectorAll('#laptop .result .t')].map((e) => e.textContent));
  await page.locator('#laptop .result', { hasText: '주차 기록' }).first().click(); await sleep(500);
  await page.keyboard.press('Escape'); await sleep(200);
  await page.keyboard.press('Space'); await menuUp(page);
  await page.click('#dialog .present'); await sleep(200);
  await page.locator('#notebook .testimonies li.pick', { hasText: '집에서' }).click(); await sleep(150);
  await page.locator('#notebook .clues li.pick', { hasText: '주차' }).click();
  for (let i = 0; i < 6; i++) { await sleep(90); await page.screenshot({ path: `${SHOTS}/전_4_모순_${i}.png` }); }
  await menuUp(page); await sleep(300);
  await page.screenshot({ path: `${SHOTS}/전_4_모순_끝.png` });
} catch (e) { out.err = e.message; await page.screenshot({ path: `${SHOTS}/전_err.png` }); } finally { out.errors = errors; console.log(JSON.stringify(out)); await browser.close(); }
