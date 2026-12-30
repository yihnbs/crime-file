import { chromium } from 'playwright';
const out = process.argv[2]; const b = await chromium.launch({ channel: 'chrome', headless: true });
await Promise.all([1, 2, 3, 4, 5].map(async (v) => {
  const p = await b.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 2 }); p.on('pageerror', (e) => console.log(v, e.message));
  await p.goto('http://127.0.0.1:8757/'); await p.evaluate((v) => document.documentElement.classList.add('v' + v), v);
  await p.evaluate(async () => { const m = await import('/js/ui/cases.js'); document.getElementById('title').classList.add('hidden'); document.getElementById('black')?.classList.add('hidden'); m.chooseCase(); });
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(1200); await p.screenshot({ path: `${out}/시안${v}.png` });
}));
await b.close();
