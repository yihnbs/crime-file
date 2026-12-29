import { launch, toOffice, fps } from './drive.mjs';
const [url, out] = process.argv.slice(2);
const { browser, page, errors } = await launch();
try {
  await page.goto('about:blank');
  const blank = await fps(page);
  const t0 = Date.now();
  await toOffice(page, url);
  const secs = (Date.now() - t0) / 1000;
  await page.waitForTimeout(1500);
  const game = await fps(page);
  await page.screenshot({ path: out });
  console.log(JSON.stringify({ secsToOffice: secs, fpsBlank: blank, fpsGame: game, errors }, null, 1));
} finally { await browser.close(); }
