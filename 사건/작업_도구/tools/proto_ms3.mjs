// 실제 게임처럼 화면 주기에 맞춰 돌리면서(그래픽 칩이 느린 상태로 쉬는 것까지 포함) 프레임당 시간을 잰다
import { open } from './proto_lib.mjs';
for (const [w, h] of [[1280, 720], [1920, 1080]]) {
  const { browser, page, errors } = await open('ab'); await page.setViewportSize({ width: w, height: h });
  const r = await page.evaluate(() => new Promise((ok) => { const { stage: S, play } = window.proto; const R = S.pipe.renderer; const gl = R.getContext(); const p = new Uint8Array(4); const t = []; const gap = []; let last = 0; let i = 0; play.put(8, 130); let dir = 'ArrowRight'; play.held.add(dir);
    const f = (ms) => { if (last) gap.push(ms - last); last = ms; if (play.walker.speed === 0 && i > 5) { play.held.clear(); dir = dir === 'ArrowRight' ? 'ArrowLeft' : 'ArrowRight'; play.held.add(dir); } const a = performance.now(); play.step(1 / 60); S.render(); R.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); t.push(performance.now() - a); if (++i < 420) requestAnimationFrame(f); else { play.held.clear(); const q = (v, k) => { const s = [...v].sort((a, b) => a - b); return +s[Math.floor((s.length - 1) * k)].toFixed(1); }; const u = t.slice(20); ok({ 중앙값: q(u, 0.5), 상위5퍼센트: q(u, 0.95), 최대: q(u, 1), '16.7ms 넘은 프레임': u.filter((v) => v > 16.7).length, 프레임수: u.length, '화면 간격 중앙값': q(gap, 0.5) }); } }; requestAnimationFrame(f); }));
  console.log(`${w}x${h}`, JSON.stringify(r), '오류', errors.length); await browser.close();
}
