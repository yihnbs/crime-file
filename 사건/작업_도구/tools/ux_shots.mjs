import { boot, goTo, put, sleep } from './ux_lib.mjs';
const [U, out, w, h] = process.argv.slice(2); const b = await boot(U, +w, +h); const { page, ev } = b; const shot = async (n) => page.screenshot({ path: `${out}/${w}_${n}.png` }); const K = (k) => page.keyboard.press(k);
const part = async (n, f) => { try { await f(); } catch (e) { console.log(w, n, '***', e.message.split('\n')[0]); await shot(`x_${n}`); } };
await part('home', async () => { await b.home(); await sleep(900); await shot('01home'); });
await part('wit', async () => {
  await b.wit({ place: 'ward', x: 101, y: 80, row: 'up', flip: false }, 1); await shot('02ward'); await put(page, 112, 104, 'side', true, 400); await shot('02ward_det'); await goTo(page, 'npc:sunja'); await sleep(200); await K('Space'); await b.menuUp(); await sleep(400); await shot('03w_dialog');
  await page.locator('#dialog .free input').click(); await page.keyboard.type('그날 밤 무슨 소리를 들으셨어요?'); await sleep(150); await shot('03w_typed'); await page.keyboard.press('Escape'); await page.click('#dialog .bye'); await sleep(500);
  await K('r'); await sleep(900); await shot('04recall'); await page.keyboard.type('바다'); await K('Enter'); await sleep(3500); await shot('04recall_miss'); await K('Escape'); await sleep(400); await K('n'); await sleep(700); await shot('05wbook'); await K('Escape');
});
await part('ipo', async () => {
  await b.ipo(); await shot('06office'); await goTo(page, 'npc:sua'); await sleep(200); await shot('06office_near'); await K('Space'); await b.menuUp(); await sleep(400); await shot('07dialog'); await page.click('#dialog .present'); await sleep(900); await shot('07present'); await K('Escape'); await sleep(300); await page.click('#dialog .bye'); await sleep(600);
  await K('n'); await sleep(1500); await shot('08board'); await K('z'); await sleep(300); await shot('08board_z'); await K('Escape'); await sleep(300); await K('l'); await sleep(500); await shot('09laptop'); await page.keyboard.type('주차'); await K('Enter'); await sleep(900); await shot('09laptop_res'); await K('Enter'); await sleep(600); await shot('09laptop_doc'); await page.click('#laptop .close'); await sleep(300); await K('p'); await sleep(500); await shot('10panel'); await K('p'); await K('Escape'); await sleep(500); await shot('11pause');
});
await part('cases', async () => { await page.reload(); await b.home(); await sleep(400); await ev(() => [...document.querySelectorAll('#home .start')].find((x) => x.textContent.includes('새로')).click()); await sleep(1500); await shot('12cases'); await K('ArrowRight'); await sleep(600); await K('ArrowRight'); await sleep(1300); await shot('12cases_v'); });
console.log(w, '끝', b.errors.slice(0, 5)); await b.browser.close();
