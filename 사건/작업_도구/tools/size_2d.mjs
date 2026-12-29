import { launch, toOffice, fps } from './drive.mjs'; import { mkdirSync } from 'fs';
const [url, out] = process.argv.slice(2); mkdirSync(out, { recursive: true });
const { browser, page, errors } = await launch();
await toOffice(page, url);
for (const p of ['lobby', 'gukbap', 'lobby', 'office']) {
  await page.evaluate(async (p) => { const v = (await import('/js/stage.js')).view(); await v.travel(p); }, p); await page.waitForTimeout(900);
  if (p !== 'office') await page.screenshot({ path: `${out}/2d_${p}.png` });
  if (p === 'lobby') { const e = await page.evaluate(async () => { const v = (await import('/js/stage.js')).view(); const n = v.world.cast[0]; v.world.me.x = n.x + 24; v.world.me.y = n.y + 14; v.face(n.id); await v.focus(n.id, 'talk'); return n.id; }); await page.waitForTimeout(300); await page.screenshot({ path: `${out}/2d_${p}_${e}.png` }); await page.evaluate(async () => { (await import('/js/stage.js')).view().release(0); }); }
}
await page.waitForTimeout(500); await page.screenshot({ path: `${out}/돌아온사무실.png` });
await toOffice(page, url + '?map=2d'); await page.waitForTimeout(500); await page.screenshot({ path: `${out}/2d_office.png` });
console.log('문제', errors.length, errors.slice(0, 4)); await browser.close();
