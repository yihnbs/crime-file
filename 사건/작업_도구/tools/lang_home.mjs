import { open, scan, G } from './lang_lib.mjs';
for (const l of ['ko', 'en']) { const { browser, page, errors } = await open(l); await page.goto(G); await page.waitForTimeout(3500); await page.screenshot({ path: `${process.argv[2]}/home_${l}.png` }); console.log(l, await scan(page), errors, await page.evaluate(() => [document.documentElement.lang, document.title])); await browser.close(); }
