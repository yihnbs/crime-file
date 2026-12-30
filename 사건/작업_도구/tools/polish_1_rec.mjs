// 1 이동: 로비를 걸어 다니는 장면 녹화. 인자: old|new
import { boot, stamp, record, hold, go, goTo, peek, sleep, shot, OLD, NEW, SHOTS } from './polish_lib.mjs';
const which = process.argv[2] || 'new'; const url = which === 'old' ? OLD : NEW;
const { browser, page, errors } = await boot({ url });
await go(page, 'lobby'); await sleep(2600); await stamp(page, which === 'old' ? '전' : '후', true);
await page.screenshot({ path: `${SHOTS}/1_로비_${which}.png` });
await record(page, `1_로비_${which}`, async () => {
  await sleep(150); await page.keyboard.down('ArrowDown'); await sleep(260); await page.keyboard.down('ArrowRight'); await sleep(420); await page.keyboard.up('ArrowDown'); await sleep(1500); await page.keyboard.up('ArrowRight'); await sleep(350);
  await hold(page, 'ArrowDown', 420); await hold(page, 'ArrowLeft', 900); await sleep(300);
});
console.log(await peek(page), errors); await browser.close();
