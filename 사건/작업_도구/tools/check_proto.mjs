import { launch } from './drive.mjs';
await Promise.all(['a', 'b', 'c'].map(async (v) => {
  const { browser, page, errors } = await launch();
  const warns = []; page.on('console', (m) => { if (m.type() === 'warning') warns.push(m.text()); });
  try {
    await page.goto(`http://127.0.0.1:8741/proto3d/index.html?v=${v}`);
    await page.waitForTimeout(2500);
    const c = await page.evaluate(() => { const k = document.querySelector('canvas'); return k && [k.width, k.height, getComputedStyle(k).imageRendering]; });
    console.log(v, 'errors', errors.length, errors.slice(0, 3), 'warnings', warns.length, 'canvas', JSON.stringify(c));
  } finally { await browser.close(); }
}));
