// 첫 화면에서 얼마나 멈추나 + 무엇을 받나
import { launch } from './drive.mjs';
for (const map of ['3d', '2d']) {
  const { browser, page, errors } = await launch(); const got = []; page.on('response', async (r) => { const u = new URL(r.url()).pathname; got.push(u); });
  await page.addInitScript(() => { window.__long = []; new PerformanceObserver((l) => l.getEntries().forEach((e) => window.__long.push([Math.round(e.startTime), Math.round(e.duration)]))).observe({ entryTypes: ['longtask'] }); });
  await page.goto(`http://127.0.0.1:8742/?map=${map}`); await page.waitForTimeout(3500);
  const long = await page.evaluate(() => window.__long); const three = got.filter((u) => /three|office3d/.test(u));
  console.log(map, '긴 작업 [시작ms, 길이ms]:', JSON.stringify(long), '합', long.reduce((a, b) => a + b[1], 0), '· 3D 관련 파일', three.length, '· 오류', errors.length); await browser.close();
}
