// 사무실이 처음 열리는 순간의 끊김: 도착 대사 끝 ~ 눈 뜬 뒤 2초
import { launch, toOffice } from './drive.mjs';
for (const map of ['3d', '2d']) {
  const { browser, page, errors } = await launch();
  await page.addInitScript(() => { window.__g = []; let l = performance.now(); const f = (t) => { window.__g.push([t, t - l]); l = t; requestAnimationFrame(f); }; requestAnimationFrame(f);
    addEventListener('DOMContentLoaded', () => { const b = document.getElementById('black'); const h = document.getElementById('hud'); new MutationObserver(() => { if (!h.classList.contains('hidden') && !window.__hud) window.__hud = performance.now(); }).observe(h, { attributes: true }); }); });
  await toOffice(page, `http://127.0.0.1:8742/?map=${map}`); await page.waitForTimeout(1500);
  const r = await page.evaluate(() => { const t = window.__hud; const pick = (a, b) => window.__g.filter(([x]) => x > t + a && x < t + b).map((v) => v[1]); const pre = pick(-1500, 0); const post = pick(0, 2800); return { 눈감은동안최대: Math.round(Math.max(...pre)), 눈뜨는동안최대: Math.round(Math.max(...post)), 눈뜨는동안늦은프레임: post.filter((v) => v > 20).length }; });
  console.log(map, JSON.stringify(r), errors.length); await browser.close();
}
