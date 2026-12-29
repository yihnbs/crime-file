// 인트로만 따로 돌려서 단계별로 찍는다. node intro_shots.mjs <저장폴더> [시각ms,...] (게임 서버 없이 정적 서버 8741 사용)
import { launch } from './drive.mjs';
const [out, times = '1500,4200,6100,6900,8000,10500,14500'] = process.argv.slice(2);
const { browser, page, errors } = await launch();
await page.route('**/api/**', (r) => r.fulfill({ json: { lines: [] } }));
await page.goto(process.env.URL || 'http://127.0.0.1:8741/');
await page.evaluate(async () => {
  document.getElementById('gate')?.remove();
  const m = await import('/js/ui/title.js');
  window.__t0 = performance.now(); m.titleScreen();
});
for (const t of times.split(',').map(Number)) {
  await page.evaluate((t) => new Promise((r) => setTimeout(r, Math.max(0, t - (performance.now() - window.__t0)))), t);
  await page.screenshot({ path: `${out}/${String(t).padStart(5, '0')}.png` });
}
console.log('에러', errors.length, errors.slice(0, 5));
await browser.close();
