import { chromium } from 'playwright';
const base = ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'];
const run = async (name, opt) => {
  const b = await chromium.launch({ channel: 'chrome', ...opt });
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  await p.goto('about:blank');
  const n = await p.evaluate(() => new Promise((r) => { let n = 0; const t0 = performance.now(); (function f() { n++; const d = performance.now() - t0; if (d > 1000) r(Math.round((n * 1000) / d)); else requestAnimationFrame(f); })(); }));
  await b.close();
  console.log(name, n, 'fps');
};
await run('headless + no frame limit', { headless: true, args: [...base, '--disable-frame-rate-limit', '--disable-gpu-vsync'] });
