import { launch, toOffice } from './drive.mjs';
const S = process.env.S; const runs = process.argv.slice(2);
const { browser, page, errors } = await launch();
for (const q of runs) {
  await toOffice(page, `http://127.0.0.1:8743/?${q}`); await page.waitForTimeout(400);
  await page.evaluate(async () => { const w = (await import('/js/stage.js')).view().world; w.me.x = 222; w.me.y = 152; });
  await page.waitForTimeout(500); await page.screenshot({ path: `${S}/size/${q.replace(/[=&]/g, '_')}.png` });
}
console.log('에러', errors.length, errors.slice(0, 3)); await browser.close();
